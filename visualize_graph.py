"""Visualize the knowledge graph structure."""
from pathlib import Path
import matplotlib.pyplot as plt
import networkx as nx

from src.knowledge_graph.graph_builder import KnowledgeGraphBuilder
from src.utils.logger import setup_logger


logger = setup_logger(__name__)


def visualize_graph():
    """Load and visualize the knowledge graph."""
    
    graph_path = Path("data/graphs/knowledge_graph.json")
    
    if not graph_path.exists():
        logger.error(f"Graph not found at {graph_path}. Run test_kg_extraction.py first.")
        return
    
    # Load graph
    logger.info("Loading knowledge graph...")
    builder = KnowledgeGraphBuilder.load(graph_path)
    G = builder.graph
    
    # Create color map based on node types
    color_map = {
        'Repository': '#FF6B6B',  # Red
        'Technology': '#4ECDC4',  # Teal
        'Service': '#45B7D1',     # Blue
        'Dependency': '#FFA07A'   # Orange
    }
    
    node_colors = [color_map.get(G.nodes[node].get('type', 'Unknown'), '#CCCCCC') 
                   for node in G.nodes()]
    
    # Create layout
    logger.info("Generating layout...")
    pos = nx.spring_layout(G, k=2, iterations=50, seed=42)
    
    # Create figure
    plt.figure(figsize=(16, 12))
    
    # Draw nodes
    nx.draw_networkx_nodes(G, pos, 
                          node_color=node_colors,
                          node_size=2000,
                          alpha=0.9)
    
    # Draw edges
    nx.draw_networkx_edges(G, pos,
                          edge_color='gray',
                          arrows=True,
                          arrowsize=20,
                          width=2,
                          alpha=0.6,
                          connectionstyle='arc3,rad=0.1')
    
    # Draw labels
    nx.draw_networkx_labels(G, pos,
                           font_size=9,
                           font_weight='bold',
                           font_family='sans-serif')
    
    # Add legend
    legend_elements = [
        plt.Line2D([0], [0], marker='o', color='w', 
                  markerfacecolor=color, markersize=10, label=node_type)
        for node_type, color in color_map.items()
    ]
    plt.legend(handles=legend_elements, loc='upper left', fontsize=10)
    
    # Set title
    stats = builder.get_graph_stats()
    plt.title(f"Knowledge Graph\n{stats['total_nodes']} nodes, {stats['total_edges']} edges",
             fontsize=16, fontweight='bold')
    
    plt.axis('off')
    plt.tight_layout()
    
    # Save
    output_path = Path("data/graphs/knowledge_graph_visualization.png")
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    logger.info(f"Visualization saved to {output_path}")
    
    # Show
    plt.show()
    
    logger.info("Visualization complete!")


if __name__ == "__main__":
    visualize_graph()
