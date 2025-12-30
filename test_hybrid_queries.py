"""Test the hybrid query engine with various question types."""
import os
from dotenv import load_dotenv

from main import ContextBot
from src.utils.logger import setup_logger


load_dotenv()
logger = setup_logger(__name__)


def test_queries():
    """Test different types of queries."""
    
    print("=" * 70)
    print("KNOWLEDGE GRAPH + RAG HYBRID TESTING")
    print("=" * 70)
    
    # Initialize bot
    bot = ContextBot()
    bot.initialize(use_kg=True)
    
    # Test queries
    test_questions = [
        # Structured queries (should use KG)
        "What technologies does linkedin-searcher use?",
        "Which projects use Python?",
        "What are the dependencies of SoDAlert?",
        "List all repositories",
        
        # Semantic queries (should use RAG)
        "How does the linkedin searcher work?",
        "Explain the authentication process",
        
        # Hybrid queries
        "What technologies are used and how do they work together?",
    ]
    
    for i, question in enumerate(test_questions, 1):
        print(f"\n{'='*70}")
        print(f"QUESTION {i}: {question}")
        print(f"{'='*70}")
        
        try:
            response = bot.ask(question)
            
            source = response.get('source', 'unknown')
            print(f"\nQuery Type: {source.upper()}")
            print(f"\nAnswer:\n{response['answer']}")
            
            if 'data' in response and response['data']:
                print(f"\nStructured Data: {response['data']}")
            
            if 'sources' in response and response['sources']:
                print(f"\nRAG Sources: {', '.join(set(response['sources']))}")
                
        except Exception as e:
            logger.error(f"Error: {e}")
            print(f"Error: {e}")
    
    print(f"\n{'='*70}")
    print("TESTING COMPLETE")
    print(f"{'='*70}\n")


if __name__ == "__main__":
    test_queries()
