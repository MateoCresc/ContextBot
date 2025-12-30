"""Main chatbot application."""
import os
from dotenv import load_dotenv
from pathlib import Path

from src.document_loader import DocumentProcessor
from src.vectorstore import VectorStoreManager
from src.query_engine import QueryEngine
from src.knowledge_graph.graph_builder import KnowledgeGraphBuilder
from src.knowledge_graph.graph_query import KnowledgeGraphQuery
from src.knowledge_graph.hybrid_query import HybridQueryEngine
from src.utils.config_loader import load_config
from src.utils.logger import setup_logger


# Load environment variables
load_dotenv()

# Setup logger
logger = setup_logger("main")


class ContextBot:
    """Main chatbot class for project onboarding assistance."""
    
    def __init__(self, config_path: str = "config/config.yaml"):
        """Initialize the chatbot.
        
        Args:
            config_path: Path to configuration file
        """
        # Load configuration
        self.config = load_config(config_path)
        
        # Validate API key
        if not os.getenv("GROQ_API_KEY"):
            raise ValueError("GROQ_API_KEY not found in environment variables")
        
        # Initialize components
        self.doc_processor = DocumentProcessor(
            docs_path=self.config["data"]["docs_path"],
            chunk_size=self.config["embeddings"]["chunk_size"],
            chunk_overlap=self.config["embeddings"]["chunk_overlap"]
        )
        
        self.vectorstore_manager = VectorStoreManager(
            persist_directory=self.config["vectorstore"]["persist_directory"],
            collection_name=self.config["vectorstore"]["collection_name"],
            embedding_model=self.config["embeddings"]["model"]
        )
        
        self.query_engine = None
        self.kg_query = None
        self.hybrid_engine = None
        
        logger.info("ContextBot initialized")
    
    def initialize(self, force_reload: bool = False, use_kg: bool = True):
        """Initialize the chatbot by loading or creating vector store.
        
        Args:
            force_reload: Force reload of documents even if vector store exists
            use_kg: Enable knowledge graph integration
        """
        logger.info("Initializing chatbot...")
        
        if force_reload:
            logger.info("Force reload enabled - processing documents")
            documents = self.doc_processor.load_documents()
            vectorstore = self.vectorstore_manager.create_vectorstore(documents)
        else:
            # Try to load existing, create if doesn't exist
            try:
                vectorstore = self.vectorstore_manager.load_vectorstore()
            except FileNotFoundError:
                logger.info("No existing vector store found - creating new one")
                documents = self.doc_processor.load_documents()
                vectorstore = self.vectorstore_manager.create_vectorstore(documents)
        
        # Initialize query engine
        self.query_engine = QueryEngine(
            vectorstore=vectorstore,
            model=self.config["llm"]["model"],
            temperature=self.config["llm"]["temperature"],
            max_tokens=self.config["llm"]["max_tokens"],
            k=self.config["retrieval"]["k"]
        )
        
        # Initialize knowledge graph if enabled
        if use_kg:
            logger.info("Loading knowledge graph...")
            graph_path = Path("data/graphs/knowledge_graph.json")
            
            if graph_path.exists():
                builder = KnowledgeGraphBuilder.load(graph_path)
                self.kg_query = KnowledgeGraphQuery(builder.graph)
                
                # Initialize hybrid engine
                self.hybrid_engine = HybridQueryEngine(
                    rag_chain=self.query_engine.chain,
                    kg_query=self.kg_query,
                    memory=self.query_engine.memory
                )
                logger.info("Knowledge graph loaded successfully")
            else:
                logger.warning(f"Knowledge graph not found at {graph_path}. Run test_kg_extraction.py first.")
                logger.info("Continuing with RAG-only mode")
        
        logger.info("Chatbot ready!")
    
    def ask(self, question: str) -> dict:
        """Ask the chatbot a question.
        
        Args:
            question: User's question
            
        Returns:
            Dictionary with answer and sources
        """
        if self.query_engine is None:
            raise RuntimeError("Chatbot not initialized. Call initialize() first.")
        
        # Use hybrid engine if available, otherwise fall back to RAG
        if self.hybrid_engine is not None:
            return self.hybrid_engine.query(question)
        else:
            return self.query_engine.query(question)
    
    def reset(self):
        """Reset the conversation."""
        if self.query_engine:
            self.query_engine.reset_conversation()


def interactive_mode():
    """Run the chatbot in interactive mode."""
    print("=" * 60)
    print("ContextBot - Project Onboarding Assistant")
    print("=" * 60)
    print("\nInitializing chatbot...")
    
    bot = ContextBot()
    bot.initialize()
    
    print("\nChatbot is ready! Ask questions about your projects.")
    print("Type 'quit' to exit, 'reset' to clear conversation history.\n")
    
    while True:
        try:
            question = input("You: ").strip()
            
            if not question:
                continue
            
            if question.lower() == 'quit':
                print("\nGoodbye!")
                break
            
            if question.lower() == 'reset':
                bot.reset()
                print("\nConversation reset.\n")
                continue
            
            # Get response
            response = bot.ask(question)
            
            # Display source indicator
            source_type = response.get('source', 'rag')
            source_indicators = {
                'knowledge_graph': '[KG]',
                'rag': '[RAG]',
                'hybrid': '[HYBRID]'
            }
            source_tag = source_indicators.get(source_type, '')
            
            print(f"\nBot {source_tag}: {response['answer']}")
            
            # Show sources for RAG queries
            if 'sources' in response and response['sources']:
                print(f"\nSources: {', '.join(set(response['sources']))}")
            
            # Show structured data for KG queries
            if 'data' in response and response['data']:
                print(f"\nStructured Data: {response['data']}")
            
            print()
            
        except KeyboardInterrupt:
            print("\n\nGoodbye!")
            break
        except Exception as e:
            logger.error(f"Error: {e}")
            print(f"\nError: {e}\n")


if __name__ == "__main__":
    interactive_mode()
