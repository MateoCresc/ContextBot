"""Debug technologies."""
from src.knowledge_graph.graph_builder import KnowledgeGraphBuilder
from src.knowledge_graph.graph_query import KnowledgeGraphQuery
from pathlib import Path

builder = KnowledgeGraphBuilder.load(Path('data/graphs/knowledge_graph.json'))
query = KnowledgeGraphQuery(builder.graph)

node = query._find_repository_node('recruiting_metrics_ui')
print(f'Found node: [{node}]')
print(f'Edges: {builder.graph.out_degree(node)}')

print(f'\nSuccessors:')
for neighbor in builder.graph.successors(node):
    node_data = builder.graph.nodes[neighbor]
    edge_data = builder.graph.edges[node, neighbor]
    print(f'  {neighbor}: type={node_data.get("type")}, edge_type={edge_data.get("type")}')
    
techs = query.get_technologies('recruiting_metrics_ui')
print(f'\nTechnologies: {techs}')
