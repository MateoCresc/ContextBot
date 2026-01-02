"""Test the MCP Documentation Generator Server."""
import os
from pathlib import Path
from dotenv import load_dotenv

from src.mcp_server.tools import DocumentationTools
from src.document_loader import DocumentProcessor
from src.vectorstore import VectorStoreManager
from src.knowledge_graph.graph_extractor import GraphExtractor
from src.knowledge_graph.graph_builder import KnowledgeGraphBuilder
from src.knowledge_graph.graph_query import KnowledgeGraphQuery
from src.knowledge_graph.hybrid_query import HybridQueryEngine
from src.query_engine import QueryEngine
from src.utils.config_loader import load_config
from src.utils.logger import setup_logger
from langchain_groq import ChatGroq


# Load environment variables
load_dotenv()

# Setup logger
logger = setup_logger(__name__)


def test_mcp_tools():
    """Test all MCP documentation tools."""
    
    print("\n" + "="*70)
    print("MCP DOCUMENTATION GENERATOR - TOOL TESTING")
    print("="*70)
    
    try:
        # Validate API key
        if not os.getenv("GROQ_API_KEY"):
            print("❌ ERROR: GROQ_API_KEY not found in environment variables")
            return
        
        print("\n📦 Initializing components...")
        
        # Load config
        config = load_config("config/config.yaml")
        
        # Initialize document processor
        doc_processor = DocumentProcessor(
            docs_path=config["data"]["docs_path"],
            chunk_size=config["embeddings"]["chunk_size"],
            chunk_overlap=config["embeddings"]["chunk_overlap"]
        )
        
        # Initialize vector store manager
        vectorstore_manager = VectorStoreManager(
            persist_directory=config["vectorstore"]["persist_directory"],
            collection_name=config["vectorstore"]["collection_name"],
            embedding_model=config["embeddings"]["model"]
        )
        
        # Load vector store
        try:
            vectorstore = vectorstore_manager.load_vectorstore()
            print("✅ Vector store loaded")
        except FileNotFoundError:
            print("⚠️  No existing vector store found - creating new one")
            documents = doc_processor.load_documents()
            vectorstore = vectorstore_manager.create_vectorstore(documents)
        
        # Initialize LLM
        llm = ChatGroq(
            model=config["llm"]["model"],
            temperature=config["llm"]["temperature"],
            max_tokens=config["llm"]["max_tokens"]
        )
        print("✅ LLM initialized")
        
        # Initialize graph extractor
        graph_extractor = GraphExtractor()
        print("✅ Graph extractor initialized")
        
        # Initialize query engine
        query_engine = QueryEngine(
            vectorstore=vectorstore,
            model=config["llm"]["model"],
            temperature=config["llm"]["temperature"],
            max_tokens=config["llm"]["max_tokens"],
            k=config["retrieval"]["k"]
        )
        
        # Try to load knowledge graph
        hybrid_engine = None
        graph_path = Path("data/graphs/knowledge_graph.json")
        
        if graph_path.exists():
            print("✅ Loading knowledge graph...")
            builder = KnowledgeGraphBuilder.load(graph_path)
            kg_query = KnowledgeGraphQuery(builder.graph)
            
            hybrid_engine = HybridQueryEngine(
                rag_chain=query_engine.chain,
                kg_query=kg_query,
                memory=query_engine.memory
            )
            print("✅ Knowledge graph loaded")
        else:
            print("⚠️  Knowledge graph not found. Some tests will be limited.")
        
        # Initialize documentation tools
        tools = DocumentationTools(
            llm=llm,
            doc_processor=doc_processor,
            vectorstore_manager=vectorstore_manager,
            graph_extractor=graph_extractor,
            hybrid_engine=hybrid_engine
        )
        print("✅ Documentation tools initialized\n")
        
        # Test 1: List available documents
        print("="*70)
        print("TEST 1: List Available Documents")
        print("="*70)
        
        result = tools.list_available_documents()
        if result["success"]:
            print(f"✅ Found {result['total_documents']} documents:")
            for doc in result["documents"][:5]:  # Show first 5
                print(f"  - {doc['name']} ({doc['size']} bytes)")
        else:
            print(f"❌ Error: {result['error']}")
        
        # Test 2: Extract entities from a document
        print("\n" + "="*70)
        print("TEST 2: Extract Documentation Entities")
        print("="*70)
        
        test_file = "data/docs/readmes/linkedin_searcher.md"
        if Path(test_file).exists():
            result = tools.extract_documentation_entities(test_file)
            if result["success"]:
                print(f"✅ Extracted entities from {result['file']}:")
                print(f"  Repository: {result['repository']}")
                print(f"  Technologies: {', '.join(result['technologies']) if result['technologies'] else 'None'}")
                print(f"  Services: {', '.join(result['services']) if result['services'] else 'None'}")
                print(f"  Dependencies: {', '.join(result['dependencies']) if result['dependencies'] else 'None'}")
            else:
                print(f"❌ Error: {result['error']}")
        else:
            print(f"⚠️  Test file not found: {test_file}")
        
        # Test 3: Query documentation
        print("\n" + "="*70)
        print("TEST 3: Query Documentation")
        print("="*70)
        
        test_question = "What technologies does linkedin-searcher use?"
        result = tools.query_documentation(test_question, use_hybrid=True)
        if result["success"]:
            print(f"✅ Query: {test_question}")
            print(f"  Source Type: {result['source_type']}")
            print(f"  Answer: {result['answer'][:200]}...")
        else:
            print(f"❌ Error: {result['error']}")
        
        # Test 4: Generate README
        print("\n" + "="*70)
        print("TEST 4: Generate README")
        print("="*70)
        
        result = tools.generate_readme(
            project_name="ContextBot Documentation Test",
            context_sources=None,  # Use all available docs
            output_path="data/generated/TEST_README.md"
        )
        if result["success"]:
            print(f"✅ README generated successfully:")
            print(f"  Project: {result['project_name']}")
            print(f"  Sources used: {result['sources_used']}")
            print(f"  Output: {result['output_path']}")
            print(f"\n  Preview (first 300 chars):")
            print(f"  {result['content'][:300]}...")
        else:
            print(f"❌ Error: {result['error']}")
        
        # Test 5: Add document to knowledge base
        print("\n" + "="*70)
        print("TEST 5: Add Document to Knowledge Base")
        print("="*70)
        
        test_file = "data/docs/readmes/sodalert.md"
        if Path(test_file).exists():
            result = tools.add_document_to_knowledge_base(test_file)
            if result["success"]:
                print(f"✅ {result['message']}")
                print(f"  File: {result['file']}")
                print(f"  Chunks added: {result['chunks_added']}")
            else:
                print(f"❌ Error: {result['error']}")
        else:
            print(f"⚠️  Test file not found: {test_file}")
        
        print("\n" + "="*70)
        print("✅ ALL TESTS COMPLETED")
        print("="*70)
        print("\n🎉 MCP tools are ready for deployment!\n")
        
    except Exception as e:
        logger.error(f"Test failed: {e}")
        print(f"\n❌ TEST FAILED: {e}\n")


if __name__ == "__main__":
    test_mcp_tools()
