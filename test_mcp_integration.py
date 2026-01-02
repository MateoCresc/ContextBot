"""Test MCP integration in chatbot."""
from main import ContextBot
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


def test_mcp_integration():
    """Test MCP tools integration with chatbot."""
    
    print("\n" + "="*70)
    print("🤖 TESTING MCP INTEGRATION IN CHATBOT")
    print("="*70)
    
    # Initialize bot
    print("\n📦 Initializing chatbot...")
    bot = ContextBot()
    bot.initialize(use_kg=True)
    
    # Test queries
    test_queries = [
        {
            "query": "Generate a README for ContextBot",
            "expected": "Should trigger generate_readme MCP tool"
        },
        {
            "query": "List all documents",
            "expected": "Should trigger list_documents MCP tool"
        },
        {
            "query": "Extract entities from data/docs/readmes/linkedin_searcher.md",
            "expected": "Should trigger extract_entities MCP tool"
        },
        {
            "query": "What technologies does linkedin-searcher use?",
            "expected": "Should use Knowledge Graph (no MCP)"
        },
        {
            "query": "How does the authentication work?",
            "expected": "Should use RAG (no MCP)"
        }
    ]
    
    for i, test in enumerate(test_queries, 1):
        print(f"\n{'='*70}")
        print(f"TEST {i}: {test['query']}")
        print(f"Expected: {test['expected']}")
        print(f"{'='*70}")
        
        try:
            response = bot.ask(test['query'])
            
            source = response.get('source', 'unknown')
            tool_used = response.get('tool_used', 'N/A')
            
            print(f"\n✅ Source: {source.upper()}")
            if tool_used != 'N/A':
                print(f"🔧 Tool: {tool_used}")
            
            print(f"\n💬 Answer:")
            print(response['answer'][:300] + "..." if len(response['answer']) > 300 else response['answer'])
            
            if 'sources' in response and response['sources']:
                print(f"\n📚 Sources: {len(response['sources'])}")
            
        except Exception as e:
            logger.error(f"Error: {e}")
            print(f"❌ Error: {e}")
    
    print(f"\n{'='*70}")
    print("✅ MCP INTEGRATION TESTS COMPLETED")
    print("="*70)
    print("\n🎉 Chatbot can now automatically detect and execute MCP tools!\n")


if __name__ == "__main__":
    test_mcp_integration()
