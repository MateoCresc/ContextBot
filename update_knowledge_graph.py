"""Update knowledge graph with new entities from recruiting_metrics_ui."""
import os
from pathlib import Path
from dotenv import load_dotenv
from src.knowledge_graph.graph_builder import KnowledgeGraphBuilder
from src.knowledge_graph.graph_extractor import GraphExtractor
from src.utils.logger import setup_logger

# Load environment variables
load_dotenv()

logger = setup_logger(__name__)


def update_graph_with_file(file_path: str):
    """Update knowledge graph with entities from a specific file.
    
    Args:
        file_path: Path to the file to extract entities from
    """
    print(f"\n{'='*70}")
    print(f"📊 UPDATING KNOWLEDGE GRAPH")
    print(f"{'='*70}\n")
    
    # Load existing graph
    graph_path = Path("data/graphs/knowledge_graph.json")
    
    if not graph_path.exists():
        logger.error(f"Knowledge graph not found at {graph_path}")
        print("❌ Knowledge graph not found. Run test_kg_extraction.py first.")
        return
    
    print(f"📂 Loading existing graph from {graph_path}")
    builder = KnowledgeGraphBuilder.load(str(graph_path))
    
    old_nodes = builder.graph.number_of_nodes()
    old_edges = builder.graph.number_of_edges()
    print(f"📊 Current graph: {old_nodes} nodes, {old_edges} edges")
    
    # Extract entities from file
    print(f"\n🔍 Extracting entities from {file_path}")
    extractor = GraphExtractor()
    file_path_obj = Path(file_path)
    
    if not file_path_obj.exists():
        logger.error(f"File not found: {file_path}")
        print(f"❌ File not found: {file_path}")
        return
    
    extraction = extractor.extract_from_file(file_path_obj)
    extraction['source_file'] = str(file_path_obj)
    extraction['source_name'] = file_path_obj.stem
    
    print(f"\n✅ Extracted:")
    print(f"   Technologies: {', '.join(extraction.get('technologies', [])) or 'None'}")
    print(f"   Services: {', '.join(extraction.get('services', [])) or 'None'}")
    print(f"   Dependencies: {', '.join(extraction.get('dependencies', [])) or 'None'}")
    print(f"   Relationships: {len(extraction.get('relationships', []))}")
    
    # Add to graph
    print(f"\n➕ Adding entities to graph...")
    builder._add_extraction_to_graph(extraction)
    
    new_nodes = builder.graph.number_of_nodes()
    new_edges = builder.graph.number_of_edges()
    
    print(f"\n📊 Updated graph: {new_nodes} nodes (+{new_nodes - old_nodes}), "
          f"{new_edges} edges (+{new_edges - old_edges})")
    
    # Save updated graph
    print(f"\n💾 Saving updated graph to {graph_path}")
    builder.save(graph_path)
    
    print(f"\n{'='*70}")
    print("✅ KNOWLEDGE GRAPH UPDATED SUCCESSFULLY")
    print(f"{'='*70}\n")


if __name__ == "__main__":
    # Update with recruiting_metrics_ui
    update_graph_with_file("data/docs/readmes/recruiting_metrics_ui.md")
