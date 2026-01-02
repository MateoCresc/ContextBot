"""Query the knowledge graph for structured information."""
from typing import List, Dict, Any, Optional
import networkx as nx

from src.utils.logger import setup_logger


logger = setup_logger(__name__)


class KnowledgeGraphQuery:
    """Execute queries on the knowledge graph."""
    
    def __init__(self, graph: nx.DiGraph):
        """Initialize the query engine.
        
        Args:
            graph: NetworkX directed graph
        """
        self.graph = graph
        logger.info(f"KnowledgeGraphQuery initialized with {graph.number_of_nodes()} nodes")
    
    def _find_repository_node(self, query: str) -> Optional[str]:
        """Find repository node by name, source file, or fuzzy matching.
        
        Args:
            query: Query string (repository name, filename, etc)
            
        Returns:
            Node ID if found, None otherwise
        """
        query_lower = query.lower().replace('-', '_').replace(' ', '_')
        
        # Collect candidates
        candidates = []
        
        # Try normalized match and source_file search
        for node_id in self.graph.nodes():
            node_data = self.graph.nodes[node_id]
            if node_data.get('type') == 'Repository':
                score = 0
                
                # Prefer nodes with outgoing edges (actual data) - HIGH PRIORITY
                num_edges = self.graph.out_degree(node_id)
                if num_edges > 0:
                    score += num_edges * 20  # Give high weight to nodes with data
                
                # Check node ID
                if node_id and node_id.lower().replace('-', '_') == query_lower:
                    score += 100
                
                # Check source_file
                source_file = node_data.get('source_file', '')
                if source_file and query_lower in source_file.lower().replace('-', '_'):
                    score += 50
                
                # Check if query contains node ID
                if node_id and query_lower in node_id.lower():
                    score += 25
                
                if score > 0:
                    candidates.append((node_id, score))
        
        # Return the best match
        if candidates:
            candidates.sort(key=lambda x: x[1], reverse=True)
            return candidates[0][0]
        
        return None
    
    def get_node_info(self, node_id: str) -> Optional[Dict[str, Any]]:
        """Get information about a specific node.
        
        Args:
            node_id: Node identifier
            
        Returns:
            Node attributes or None if not found
        """
        if self.graph.has_node(node_id):
            return dict(self.graph.nodes[node_id])
        return None
    
    def get_technologies(self, repo_name: str) -> List[str]:
        """Get technologies used by a repository.
        
        Args:
            repo_name: Repository name
            
        Returns:
            List of technology names
        """
        # Try to find the repository node
        node_id = self._find_repository_node(repo_name)
        if node_id is None:
            return []
        
        technologies = []
        for neighbor in self.graph.successors(node_id):
            node_data = self.graph.nodes[neighbor]
            edge_data = self.graph.edges[node_id, neighbor]
            
            if (node_data.get('type') == 'Technology' or 
                edge_data.get('type') == 'USES_TECH'):
                technologies.append(neighbor)
        
        return technologies
    
    def get_dependencies(self, repo_name: str) -> List[str]:
        """Get dependencies of a repository.
        
        Args:
            repo_name: Repository name
            
        Returns:
            List of dependency names
        """
        # Try to find the repository node
        node_id = self._find_repository_node(repo_name)
        if node_id is None:
            return []
        
        dependencies = []
        for neighbor in self.graph.successors(node_id):
            node_data = self.graph.nodes[neighbor]
            edge_data = self.graph.edges[node_id, neighbor]
            
            if (node_data.get('type') == 'Dependency' or 
                edge_data.get('type') == 'DEPENDS_ON'):
                dependencies.append(neighbor)
        
        return dependencies
    
    def get_services(self, repo_name: str) -> List[str]:
        """Get services provided by a repository.
        
        Args:
            repo_name: Repository name
            
        Returns:
            List of service names
        """
        # Try to find the repository node
        node_id = self._find_repository_node(repo_name)
        if node_id is None:
            return []
        
        services = []
        for neighbor in self.graph.successors(node_id):
            node_data = self.graph.nodes[neighbor]
            edge_data = self.graph.edges[node_id, neighbor]
            
            if (node_data.get('type') == 'Service' or 
                edge_data.get('type') == 'PROVIDES'):
                services.append(neighbor)
        
        return services
    
    def get_repos_using_tech(self, tech_name: str) -> List[str]:
        """Get repositories that use a specific technology.
        
        Args:
            tech_name: Technology name
            
        Returns:
            List of repository names
        """
        if not self.graph.has_node(tech_name):
            return []
        
        repos = []
        for predecessor in self.graph.predecessors(tech_name):
            node_data = self.graph.nodes[predecessor]
            if node_data.get('type') == 'Repository':
                repos.append(predecessor)
        
        return repos
    
    def get_repos_with_dependency(self, dep_name: str) -> List[str]:
        """Get repositories that depend on a specific package.
        
        Args:
            dep_name: Dependency name
            
        Returns:
            List of repository names
        """
        if not self.graph.has_node(dep_name):
            return []
        
        repos = []
        for predecessor in self.graph.predecessors(dep_name):
            node_data = self.graph.nodes[predecessor]
            if node_data.get('type') == 'Repository':
                repos.append(predecessor)
        
        return repos
    
    def get_all_repositories(self) -> List[str]:
        """Get all repository nodes.
        
        Returns:
            List of repository names
        """
        return [node for node, data in self.graph.nodes(data=True)
                if data.get('type') == 'Repository']
    
    def get_all_technologies(self) -> List[str]:
        """Get all technology nodes.
        
        Returns:
            List of technology names
        """
        return [node for node, data in self.graph.nodes(data=True)
                if data.get('type') == 'Technology']
    
    def get_all_dependencies(self) -> List[str]:
        """Get all dependency nodes.
        
        Returns:
            List of dependency names
        """
        return [node for node, data in self.graph.nodes(data=True)
                if data.get('type') == 'Dependency']
    
    def get_related_projects(self, repo_name: str, max_distance: int = 2) -> List[str]:
        """Get projects related through shared technologies or dependencies.
        
        Args:
            repo_name: Repository name
            max_distance: Maximum graph distance to search
            
        Returns:
            List of related repository names
        """
        if not self.graph.has_node(repo_name):
            return []
        
        related = set()
        
        # BFS to find related repositories
        for node in nx.single_source_shortest_path_length(
            self.graph.to_undirected(), repo_name, cutoff=max_distance
        ):
            node_data = self.graph.nodes.get(node, {})
            if node_data.get('type') == 'Repository' and node != repo_name:
                related.add(node)
        
        return list(related)
    
    def get_tech_stack_summary(self, repo_name: str) -> Dict[str, List[str]]:
        """Get complete technology stack summary for a repository.
        
        Args:
            repo_name: Repository name
            
        Returns:
            Dictionary with technologies, services, and dependencies
        """
        return {
            'repository': repo_name,
            'technologies': self.get_technologies(repo_name),
            'services': self.get_services(repo_name),
            'dependencies': self.get_dependencies(repo_name),
            'description': self.graph.nodes.get(repo_name, {}).get('description', '')
        }
    
    def search_nodes(self, query: str, node_type: Optional[str] = None) -> List[str]:
        """Search for nodes by name (case-insensitive partial match).
        
        Args:
            query: Search query
            node_type: Optional node type filter
            
        Returns:
            List of matching node names
        """
        query_lower = query.lower()
        matches = []
        
        for node, data in self.graph.nodes(data=True):
            if node_type and data.get('type') != node_type:
                continue
            
            if query_lower in node.lower():
                matches.append(node)
        
        return matches
