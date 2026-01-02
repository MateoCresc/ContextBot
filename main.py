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
from src.knowledge_graph.graph_extractor import GraphExtractor
from src.mcp_server.tools import DocumentationTools
from src.utils.config_loader import load_config
from src.utils.logger import setup_logger
from langchain_groq import ChatGroq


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
        self.mcp_tools = None
        self.graph_extractor = None
        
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
        
        # Initialize MCP documentation tools if enabled
        if self.config.get("mcp_server", {}).get("enabled", False):
            logger.info("Initializing MCP documentation tools...")
            
            # Initialize LLM for MCP tools
            llm = ChatGroq(
                model=self.config["llm"]["model"],
                temperature=self.config["llm"]["temperature"],
                max_tokens=self.config["llm"]["max_tokens"]
            )
            
            # Initialize graph extractor
            self.graph_extractor = GraphExtractor()
            
            # Initialize MCP tools
            self.mcp_tools = DocumentationTools(
                llm=llm,
                doc_processor=self.doc_processor,
                vectorstore_manager=self.vectorstore_manager,
                graph_extractor=self.graph_extractor,
                hybrid_engine=self.hybrid_engine
            )
            logger.info("MCP documentation tools initialized")
        
        logger.info("Chatbot ready!")
    
    def _detect_mcp_intention(self, question: str) -> dict:
        """Detect if the question requires MCP tool execution.
        
        Args:
            question: User's question
            
        Returns:
            Dictionary with intention type and parameters
        """
        question_lower = question.lower()
        
        # Generate README intention
        if any(phrase in question_lower for phrase in [
            "generate readme", "create readme", "make a readme",
            "generate documentation", "create documentation",
            "document this project", "write readme", "generate a readme"
        ]):
            # Try to extract project name
            project_name = "Unknown Project"
            for word in ["for", "of", "about"]:
                if word in question_lower:
                    parts = question.split(word, 1)
                    if len(parts) > 1:
                        project_name = parts[1].strip().strip('"\'')
                        break
            
            return {
                "type": "generate_readme",
                "params": {"project_name": project_name}
            }
        
        # Extract entities intention (must be very specific)
        if any(phrase in question_lower for phrase in [
            "extract entities from", "extract technologies from",
            "analyze file", "extract from file", "get tech stack from file"
        ]):
            # Try to extract file path
            file_path = None
            words = question.split()
            for i, word in enumerate(words):
                if word.lower() in ["from", "file", "in"] and i + 1 < len(words):
                    file_path = words[i + 1].strip('"\'')
                    break
            
            return {
                "type": "extract_entities",
                "params": {"file_path": file_path}
            }
        
        # Add document intention
        if any(phrase in question_lower for phrase in [
            "add document", "add this file", "index this file",
            "add to knowledge base", "include this document"
        ]):
            file_path = None
            words = question.split()
            for i, word in enumerate(words):
                if word.lower() in ["file", "document"] and i + 1 < len(words):
                    file_path = words[i + 1].strip('"\'')
                    break
            
            return {
                "type": "add_document",
                "params": {"file_path": file_path}
            }
        
        # List documents intention
        if any(phrase in question_lower for phrase in [
            "list documents", "show documents", "what documents",
            "available documents", "list files", "list all documents"
        ]):
            return {
                "type": "list_documents",
                "params": {}
            }
        
        # No MCP intention detected
        return {"type": "query", "params": {}}
    
    def ask(self, question: str) -> dict:
        """Ask the chatbot a question.
        
        Args:
            question: User's question
            
        Returns:
            Dictionary with answer and sources
        """
        if self.query_engine is None:
            raise RuntimeError("Chatbot not initialized. Call initialize() first.")
        
        # Detect if MCP tools should be used
        if self.mcp_tools is not None:
            intention = self._detect_mcp_intention(question)
            
            # Execute MCP tool if intention detected
            if intention["type"] != "query":
                logger.info(f"MCP intention detected: {intention['type']}")
                return self._execute_mcp_tool(intention)
        
        # Use hybrid engine if available, otherwise fall back to RAG
        if self.hybrid_engine is not None:
            return self.hybrid_engine.query(question)
        else:
            return self.query_engine.query(question)
    
    def _execute_mcp_tool(self, intention: dict) -> dict:
        """Execute MCP tool based on detected intention.
        
        Args:
            intention: Dictionary with type and params
            
        Returns:
            Dictionary with tool execution results
        """
        tool_type = intention["type"]
        params = intention["params"]
        
        try:
            if tool_type == "generate_readme":
                logger.info(f"Generating README for: {params['project_name']}")
                result = self.mcp_tools.generate_readme(
                    project_name=params["project_name"],
                    output_path=f"data/generated/{params['project_name']}_README.md"
                )
                
                if result["success"]:
                    answer = f"✅ README generated successfully for '{params['project_name']}'!\n\n"
                    answer += f"📁 Saved to: {result['output_path']}\n\n"
                    answer += f"📊 Sources used: {result['sources_used']}\n\n"
                    answer += "Preview:\n" + "="*60 + "\n"
                    answer += result['content'][:500] + "...\n"
                    answer += "="*60
                else:
                    answer = f"❌ Error generating README: {result.get('error', 'Unknown error')}"
                
                return {
                    "answer": answer,
                    "source": "mcp_tool",
                    "tool_used": "generate_readme",
                    "sources": []
                }
            
            elif tool_type == "extract_entities":
                if not params.get("file_path"):
                    return {
                        "answer": "❌ Please specify a file path to extract entities from.\n\nExample: 'Extract entities from data/docs/readmes/project.md'",
                        "source": "mcp_tool",
                        "tool_used": "extract_entities",
                        "sources": []
                    }
                
                logger.info(f"Extracting entities from: {params['file_path']}")
                result = self.mcp_tools.extract_documentation_entities(params["file_path"])
                
                if result["success"]:
                    import json
                    answer = f"✅ Entities extracted from '{result['file']}'\n\n"
                    answer += f"**Repository:** {result['repository']}\n"
                    answer += f"**Description:** {result['description']}\n\n"
                    answer += f"**Technologies:** {', '.join(result['technologies']) if result['technologies'] else 'None'}\n"
                    answer += f"**Services:** {', '.join(result['services']) if result['services'] else 'None'}\n"
                    answer += f"**Dependencies:** {', '.join(result['dependencies']) if result['dependencies'] else 'None'}\n\n"
                    answer += f"**Relationships:** {len(result['relationships'])} found"
                else:
                    answer = f"❌ Error extracting entities: {result.get('error', 'Unknown error')}"
                
                return {
                    "answer": answer,
                    "source": "mcp_tool",
                    "tool_used": "extract_entities",
                    "sources": [params.get("file_path", "")]
                }
            
            elif tool_type == "add_document":
                if not params.get("file_path"):
                    return {
                        "answer": "❌ Please specify a file path to add.\n\nExample: 'Add document data/docs/new_file.md'",
                        "source": "mcp_tool",
                        "tool_used": "add_document",
                        "sources": []
                    }
                
                logger.info(f"Adding document: {params['file_path']}")
                result = self.mcp_tools.add_document_to_knowledge_base(params["file_path"])
                
                if result["success"]:
                    answer = f"✅ {result['message']}\n\n"
                    answer += f"**File:** {result['file']}\n"
                    answer += f"**Chunks added:** {result['chunks_added']}"
                else:
                    answer = f"❌ Error adding document: {result.get('error', 'Unknown error')}"
                
                return {
                    "answer": answer,
                    "source": "mcp_tool",
                    "tool_used": "add_document",
                    "sources": [params.get("file_path", "")]
                }
            
            elif tool_type == "list_documents":
                logger.info("Listing available documents")
                result = self.mcp_tools.list_available_documents()
                
                if result["success"]:
                    answer = f"📚 Found {result['total_documents']} documents in the knowledge base:\n\n"
                    for doc in result["documents"]:
                        answer += f"  📄 **{doc['name']}** ({doc['size']} bytes, {doc['type']})\n"
                else:
                    answer = f"❌ Error listing documents: {result.get('error', 'Unknown error')}"
                
                return {
                    "answer": answer,
                    "source": "mcp_tool",
                    "tool_used": "list_documents",
                    "sources": []
                }
            
            else:
                return {
                    "answer": "❌ Unknown MCP tool type",
                    "source": "mcp_tool",
                    "sources": []
                }
        
        except Exception as e:
            logger.error(f"Error executing MCP tool: {e}")
            return {
                "answer": f"❌ Error executing MCP tool: {str(e)}",
                "source": "mcp_tool",
                "sources": []
            }
    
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
    print("Type 'quit' to exit, 'reset' to clear conversation history.")
    print("\n💡 TIP: Try natural language commands like:")
    print("   - 'Generate a README for ContextBot'")
    print("   - 'Extract entities from data/docs/readmes/project.md'")
    print("   - 'List all documents'")
    print("   - 'Add document data/docs/new_file.md'\n")
    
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
                'hybrid': '[HYBRID]',
                'mcp_tool': '[MCP]'
            }
            source_tag = source_indicators.get(source_type, '')
            
            # Show tool used for MCP responses
            if source_type == 'mcp_tool' and 'tool_used' in response:
                source_tag += f" {response['tool_used']}"
            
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
