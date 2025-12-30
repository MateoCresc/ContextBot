"""Test knowledge graph extraction from README files."""
import os
from pathlib import Path
import json

from dotenv import load_dotenv
from src.knowledge_graph.graph_extractor import GraphExtractor
from src.knowledge_graph.graph_builder import KnowledgeGraphBuilder
from src.knowledge_graph.graph_query import KnowledgeGraphQuery
from src.utils.logger import setup_logger


# Load environment variables
load_dotenv()

# Setup logger
logger = setup_logger(__name__)


def main():
    """Extract entities from READMEs and build knowledge graph."""
    
    # Validate API key
    if not os.getenv("GROQ_API_KEY"):
        logger.error("GROQ_API_KEY not found in environment variables")
        return
    
    # Initialize components
    logger.info("Initializing extraction process...")
    extractor = GraphExtractor()
    builder = KnowledgeGraphBuilder()
    
    # Define paths
    readme_dir = Path("data/docs/readmes")
    extractions_path = Path("data/graphs/extractions.json")
    graph_path = Path("data/graphs/knowledge_graph.json")
    
    # Ensure output directory exists
    extractions_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Extract entities from all README files
    logger.info(f"Extracting entities from {readme_dir}...")
    extractions = extractor.extract_from_directory(readme_dir)
    
    # Save extractions
    logger.info(f"Saving {len(extractions)} extractions to {extractions_path}")
    with open(extractions_path, 'w', encoding='utf-8') as f:
        json.dump(extractions, f, indent=2, ensure_ascii=False)
    
    # Build knowledge graph
    logger.info("Building knowledge graph...")
    builder.build_from_extractions(extractions)
    
    # Save graph
    logger.info(f"Saving graph to {graph_path}")
    builder.save(graph_path)
    
    # Display statistics
    stats = builder.get_graph_stats()
    logger.info("Knowledge Graph Statistics:")
    logger.info(f"  Total Nodes: {stats['total_nodes']}")
    logger.info(f"  Total Edges: {stats['total_edges']}")
    logger.info(f"  Repositories: {stats['node_types'].get('Repository', 0)}")
    logger.info(f"  Technologies: {stats['node_types'].get('Technology', 0)}")
    logger.info(f"  Services: {stats['node_types'].get('Service', 0)}")
    logger.info(f"  Dependencies: {stats['node_types'].get('Dependency', 0)}")
    logger.info(f"  Graph Density: {stats['density']:.4f}")
    
    # Test queries
    logger.info("\nTesting graph queries...")
    query_engine = KnowledgeGraphQuery(builder.graph)
    
    # Get all repositories
    repos = query_engine.get_all_repositories()
    logger.info(f"\nFound {len(repos)} repositories:")
    for repo in repos:
        logger.info(f"  - {repo}")
    
    # Show tech stack for each repository
    logger.info("\nTechnology stacks:")
    for repo in repos:
        stack = query_engine.get_tech_stack_summary(repo)
        logger.info(f"\n{repo}:")
        logger.info(f"  Technologies: {', '.join(stack['technologies']) if stack['technologies'] else 'None'}")
        logger.info(f"  Services: {', '.join(stack['services']) if stack['services'] else 'None'}")
        logger.info(f"  Dependencies: {', '.join(stack['dependencies']) if stack['dependencies'] else 'None'}")
    
    # Show which repos use specific technologies
    all_techs = query_engine.get_all_technologies()
    if all_techs:
        logger.info(f"\nTechnology usage across projects:")
        for tech in all_techs[:5]:  # Show first 5
            repos_using = query_engine.get_repos_using_tech(tech)
            logger.info(f"  {tech}: {', '.join(repos_using)}")
    
    logger.info(f"\n✓ Extraction complete! Files saved:")
    logger.info(f"  - Extractions: {extractions_path}")
    logger.info(f"  - Graph: {graph_path}")


if __name__ == "__main__":
    main()
