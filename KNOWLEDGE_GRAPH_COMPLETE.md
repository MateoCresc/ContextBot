# Knowledge Graph Implementation - Complete

## Overview
Successfully implemented a **hybrid RAG + Knowledge Graph** system that intelligently routes queries between semantic search (RAG) and structured queries (Knowledge Graph).

## Architecture

### Components Created

1. **graph_extractor.py** - Extracts entities from READMEs using Groq Llama 3.3 70B
   - Parses markdown files for repositories, technologies, services, dependencies
   - Uses LLM prompting for structured JSON extraction
   - Handles batch processing of multiple files

2. **graph_builder.py** - Builds NetworkX directed graph
   - 4 node types: Repository, Technology, Service, Dependency
   - 6 edge types: USES_TECH, PROVIDES, DEPENDS_ON, BUILT_WITH, CONNECTS_TO, REQUIRES
   - JSON persistence for graph storage and loading

3. **graph_query.py** - Query methods for the knowledge graph
   - `get_technologies(repo)` - Get tech stack
   - `get_repos_using_tech(tech)` - Find repos using technology
   - `get_dependencies(repo)` - Get dependencies
   - `get_services(repo)` - Get services provided
   - `get_tech_stack_summary(repo)` - Complete stack overview

4. **hybrid_query.py** - Intelligent query router
   - Classifies queries as: KG (structured), RAG (semantic), or Hybrid
   - Routes based on keyword detection
   - Combines results when appropriate

## Current Knowledge Graph

**Extracted from 5 README files:**
- **Total Nodes:** 20 (5 repositories, 6 technologies, 5 services, 4 dependencies)
- **Total Edges:** 21 relationships
- **Graph Density:** 0.0553

### Discovered Entities

**Repositories:**
- linkedin-searcher
- recruiting_metrics_api (extraction failed)
- recruiting_metrics_functions (CraftLabs)
- recruiting_metrics_ui (extraction failed)
- SoDAlert

**Technologies:**
- Python
- Dynaconf
- Azure Functions
- .NET 6.0
- SQL Server
- Entity Framework Core

**Services:**
- Azure Function
- SharePoint API
- Azure Storage
- Authentication
- Database

**Dependencies:**
- coverage
- pytest
- unittest
- Entity Framework Tools

## Query Examples

### Structured Queries (Knowledge Graph)
```
Q: "What technologies does linkedin-searcher use?"
A: linkedin-searcher uses: Python
Source: KNOWLEDGE_GRAPH

Q: "Which projects use Python?"
A: Projects using Python: linkedin-searcher, CraftLabs
Source: KNOWLEDGE_GRAPH

Q: "What are the dependencies of SoDAlert?"
A: SoDAlert depends on: Entity Framework Tools
Source: KNOWLEDGE_GRAPH

Q: "List all repositories"
A: Repositories: linkedin-searcher, recruiting_metrics_api, CraftLabs, recruiting_metrics_ui, SoDAlert
Source: KNOWLEDGE_GRAPH
```

### Semantic Queries (RAG)
```
Q: "How does the linkedin searcher work?"
Source: RAG (retrieves from vector store)

Q: "Explain the authentication process"
Source: RAG (retrieves from vector store)
```

### Hybrid Queries
```
Q: "What technologies are used and how do they work together?"
Source: HYBRID (combines KG entity list + RAG explanations)
```

## Integration

The knowledge graph is now fully integrated with the main chatbot:

1. **main.py** - Loads KG automatically on initialization
2. **Automatic routing** - Classifies questions and routes appropriately
3. **Source indicators** - Shows [KG], [RAG], or [HYBRID] in responses
4. **Fallback handling** - Uses RAG if KG not available

## Files Created/Modified

### New Files:
- `src/knowledge_graph/__init__.py`
- `src/knowledge_graph/graph_extractor.py`
- `src/knowledge_graph/graph_builder.py`
- `src/knowledge_graph/graph_query.py`
- `src/knowledge_graph/hybrid_query.py`
- `test_kg_extraction.py`
- `test_hybrid_queries.py`
- `data/graphs/extractions.json`
- `data/graphs/knowledge_graph.json`

### Modified Files:
- `main.py` - Added KG initialization and hybrid query support

## Usage

### Extract and Build Graph
```bash
.\.venv\Scripts\python.exe test_kg_extraction.py
```

### Test Hybrid Queries
```bash
.\.venv\Scripts\python.exe test_hybrid_queries.py
```

### Run Interactive Chatbot
```bash
.\.venv\Scripts\python.exe main.py
```

## Next Steps (Optional Enhancements)

1. **Improve Extraction** - Fix the 2 failed README extractions by adjusting the LLM prompt
2. **Graph Visualization** - Add NetworkX visualization with matplotlib
3. **More Query Types** - Add "related projects", "tech comparison", "dependency tree"
4. **Graph Metrics** - Centrality analysis, community detection
5. **Dynamic Updates** - Re-extract when READMEs change

## Notes

- The system intelligently routes queries based on keyword detection
- Knowledge graph provides fast, accurate answers for structured queries
- RAG provides semantic understanding for "how" and "why" questions
- Hybrid mode combines both for comprehensive answers
- All extraction uses Groq Llama 3.3 70B (free tier, fast responses)
- Graph persists to JSON for quick loading
