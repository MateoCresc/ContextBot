"""Debug query."""
from src.knowledge_graph.graph_builder import KnowledgeGraphBuilder
from src.knowledge_graph.graph_query import KnowledgeGraphQuery
from pathlib import Path

builder = KnowledgeGraphBuilder.load(Path('data/graphs/knowledge_graph.json'))
query = KnowledgeGraphQuery(builder.graph)

node = query._find_repository_node('recruiting_metrics_ui')
print(f'Found node: [{node}]')
if node is not None:
    print(f'Edges: {builder.graph.out_degree(node)}')
    
techs = query.get_technologies('recruiting_metrics_ui')
print(f'Technologies: {techs}')
