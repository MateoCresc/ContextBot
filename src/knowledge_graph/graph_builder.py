"""Build and manage the knowledge graph using NetworkX."""
import json
import networkx as nx
from typing import Dict, List, Any, Optional
from pathlib import Path

from src.utils.logger import setup_logger


logger = setup_logger(__name__)


class KnowledgeGraphBuilder:
    """Build and persist knowledge graph from extracted entities."""
    
    # Node types
    NODE_TYPES = {
        'REPOSITORY': 'Repository',
        'TECHNOLOGY': 'Technology',
        'SERVICE': 'Service',
        'DEPENDENCY': 'Dependency'
    }
    
    # Edge types
    EDGE_TYPES = {
        'USES_TECH': 'uses_technology',
        'PROVIDES': 'provides_service',
        'DEPENDS_ON': 'depends_on',
        'BUILT_WITH': 'built_with',
        'CONNECTS_TO': 'connects_to',
        'REQUIRES': 'requires'
    }
    
    def __init__(self):
        """Initialize the knowledge graph builder."""
        self.graph = nx.DiGraph()
        logger.info("KnowledgeGraphBuilder initialized")
    
    def build_from_extractions(self, extractions: List[Dict[str, Any]]) -> nx.DiGraph:
        """Build graph from list of extraction results.
        
        Args:
            extractions: List of extracted entities and relationships
            
        Returns:
            NetworkX directed graph
        """
        logger.info(f"Building graph from {len(extractions)} extractions")
        
        for extraction in extractions:
            self._add_extraction_to_graph(extraction)
        
        logger.info(f"Graph built: {self.graph.number_of_nodes()} nodes, "
                   f"{self.graph.number_of_edges()} edges")
        
        return self.graph
    
    def _add_extraction_to_graph(self, extraction: Dict[str, Any]):
        """Add a single extraction to the graph.
        
        Args:
            extraction: Extraction result dictionary
        """
        repo_name = extraction.get('repository', 'unknown')
        description = extraction.get('description', '')
        
        # Add repository node
        self.add_node(
            repo_name,
            self.NODE_TYPES['REPOSITORY'],
            description=description,
            source_file=extraction.get('source_file', '')
        )
        
        # Add technology nodes and relationships
        for tech in extraction.get('technologies', []):
            self.add_node(tech, self.NODE_TYPES['TECHNOLOGY'])
            self.add_relationship(repo_name, tech, 'USES_TECH')
        
        # Add service nodes and relationships
        for service in extraction.get('services', []):
            self.add_node(service, self.NODE_TYPES['SERVICE'])
            self.add_relationship(repo_name, service, 'PROVIDES')
        
        # Add dependency nodes and relationships
        for dep in extraction.get('dependencies', []):
            self.add_node(dep, self.NODE_TYPES['DEPENDENCY'])
            self.add_relationship(repo_name, dep, 'DEPENDS_ON')
        
        # Add custom relationships
        for rel in extraction.get('relationships', []):
            source = rel.get('source')
            target = rel.get('target')
            rel_type = rel.get('type')
            
            if source and target and rel_type:
                # Ensure both nodes exist
                if not self.graph.has_node(source):
                    self.add_node(source, 'Unknown')
                if not self.graph.has_node(target):
                    self.add_node(target, 'Unknown')
                
                self.add_relationship(source, target, rel_type)
    
    def add_node(self, node_id: str, node_type: str, **attributes):
        """Add or update a node in the graph.
        
        Args:
            node_id: Unique identifier for the node
            node_type: Type of the node (Repository, Technology, etc.)
            **attributes: Additional node attributes
        """
        if self.graph.has_node(node_id):
            # Update existing node attributes
            self.graph.nodes[node_id].update(attributes)
        else:
            # Add new node
            self.graph.add_node(node_id, type=node_type, **attributes)
            logger.debug(f"Added node: {node_id} ({node_type})")
    
    def add_relationship(self, source: str, target: str, rel_type: str, **attributes):
        """Add a relationship (edge) between two nodes.
        
        Args:
            source: Source node ID
            target: Target node ID
            rel_type: Type of relationship
            **attributes: Additional edge attributes
        """
        if not self.graph.has_edge(source, target):
            self.graph.add_edge(source, target, type=rel_type, **attributes)
            logger.debug(f"Added edge: {source} --[{rel_type}]--> {target}")
    
    def get_graph_stats(self) -> Dict[str, Any]:
        """Get statistics about the graph.
        
        Returns:
            Dictionary with graph statistics
        """
        node_types = {}
        for node, data in self.graph.nodes(data=True):
            node_type = data.get('type', 'Unknown')
            node_types[node_type] = node_types.get(node_type, 0) + 1
        
        edge_types = {}
        for _, _, data in self.graph.edges(data=True):
            edge_type = data.get('type', 'Unknown')
            edge_types[edge_type] = edge_types.get(edge_type, 0) + 1
        
        return {
            'total_nodes': self.graph.number_of_nodes(),
            'total_edges': self.graph.number_of_edges(),
            'node_types': node_types,
            'edge_types': edge_types,
            'density': nx.density(self.graph),
            'is_connected': nx.is_weakly_connected(self.graph)
        }
    
    def save(self, filepath: Path):
        """Save graph to JSON file.
        
        Args:
            filepath: Path to save the graph
        """
        try:
            filepath.parent.mkdir(parents=True, exist_ok=True)
            
            # Convert to node-link format (serializable)
            data = nx.node_link_data(self.graph)
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Graph saved to {filepath}")
            
        except Exception as e:
            logger.error(f"Error saving graph: {e}")
    
    @classmethod
    def load(cls, filepath: Path) -> 'KnowledgeGraphBuilder':
        """Load graph from JSON file.
        
        Args:
            filepath: Path to the graph file
            
        Returns:
            KnowledgeGraphBuilder instance with loaded graph
        """
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            builder = cls()
            builder.graph = nx.node_link_graph(data)
            
            logger.info(f"Graph loaded from {filepath}: {builder.graph.number_of_nodes()} nodes, "
                       f"{builder.graph.number_of_edges()} edges")
            
            return builder
            
        except Exception as e:
            logger.error(f"Error loading graph: {e}")
            return cls()
