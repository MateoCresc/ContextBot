"""MCP Server for Documentation Generator."""
import os
import asyncio
from typing import Any, Dict
from pathlib import Path

from mcp.server import Server
from mcp.types import Tool, TextContent
from dotenv import load_dotenv

from src.mcp_server.tools import DocumentationTools
from src.document_loader import DocumentProcessor
from src.vectorstore import VectorStoreManager
from src.knowledge_graph.graph_extractor import GraphExtractor
from src.knowledge_graph.graph_builder import KnowledgeGraphBuilder
from src.knowledge_graph.graph_query import KnowledgeGraphQuery
from src.knowledge_graph.hybrid_query import HybridQueryEngine
from src.query_engine import QueryEngine
from src.utils.config_loader import load_config
from src.utils.logger import setup_logger
from langchain_groq import ChatGroq


# Load environment variables
load_dotenv()

# Setup logger
logger = setup_logger(__name__)


class DocumentationMCPServer:
    """MCP Server for documentation generation and management."""
    
    def __init__(self, config_path: str = "config/config.yaml"):
        """Initialize the MCP server.
        
        Args:
            config_path: Path to configuration file
        """
        self.config = load_config(config_path)
        self.server = Server("documentation-generator")
        self.tools_instance = None
        
        # Validate API key
        if not os.getenv("GROQ_API_KEY"):
            raise ValueError("GROQ_API_KEY not found in environment variables")
        
        logger.info("DocumentationMCPServer initialized")
    
    async def initialize_components(self):
        """Initialize all required components."""
        try:
            logger.info("Initializing server components...")
            
            # Initialize document processor
            doc_processor = DocumentProcessor(
                docs_path=self.config["data"]["docs_path"],
                chunk_size=self.config["embeddings"]["chunk_size"],
                chunk_overlap=self.config["embeddings"]["chunk_overlap"]
            )
            
            # Initialize vector store manager
            vectorstore_manager = VectorStoreManager(
                persist_directory=self.config["vectorstore"]["persist_directory"],
                collection_name=self.config["vectorstore"]["collection_name"],
                embedding_model=self.config["embeddings"]["model"]
            )
            
            # Load or create vector store
            try:
                vectorstore = vectorstore_manager.load_vectorstore()
            except FileNotFoundError:
                logger.info("No existing vector store found - creating new one")
                documents = doc_processor.load_documents()
                vectorstore = vectorstore_manager.create_vectorstore(documents)
            
            # Initialize LLM
            llm = ChatGroq(
                model=self.config["llm"]["model"],
                temperature=self.config["llm"]["temperature"],
                max_tokens=self.config["llm"]["max_tokens"]
            )
            
            # Initialize graph extractor
            graph_extractor = GraphExtractor()
            
            # Initialize query engine (for hybrid queries)
            query_engine = QueryEngine(
                vectorstore=vectorstore,
                model=self.config["llm"]["model"],
                temperature=self.config["llm"]["temperature"],
                max_tokens=self.config["llm"]["max_tokens"],
                k=self.config["retrieval"]["k"]
            )
            
            # Try to load knowledge graph
            hybrid_engine = None
            graph_path = Path("data/graphs/knowledge_graph.json")
            
            if graph_path.exists():
                logger.info("Loading knowledge graph...")
                builder = KnowledgeGraphBuilder.load(graph_path)
                kg_query = KnowledgeGraphQuery(builder.graph)
                
                hybrid_engine = HybridQueryEngine(
                    rag_chain=query_engine.chain,
                    kg_query=kg_query,
                    memory=query_engine.memory
                )
                logger.info("Knowledge graph loaded successfully")
            else:
                logger.warning("Knowledge graph not found. Some features will be limited.")
            
            # Initialize documentation tools
            self.tools_instance = DocumentationTools(
                llm=llm,
                doc_processor=doc_processor,
                vectorstore_manager=vectorstore_manager,
                graph_extractor=graph_extractor,
                hybrid_engine=hybrid_engine
            )
            
            logger.info("All components initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing components: {e}")
            raise
    
    def register_tools(self):
        """Register MCP tools with the server."""
        
        # Tool 1: Generate README
        @self.server.list_tools()
        async def list_tools() -> list[Tool]:
            return [
                Tool(
                    name="generate_readme",
                    description="Generate a comprehensive README.md file for a project based on available documentation",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "project_name": {
                                "type": "string",
                                "description": "Name of the project"
                            },
                            "context_sources": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Optional list of file paths to use as context"
                            },
                            "output_path": {
                                "type": "string",
                                "description": "Optional path to save the generated README"
                            }
                        },
                        "required": ["project_name"]
                    }
                ),
                Tool(
                    name="extract_documentation_entities",
                    description="Extract structured entities (technologies, services, dependencies) from a documentation file",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "file_path": {
                                "type": "string",
                                "description": "Path to the documentation file to analyze"
                            }
                        },
                        "required": ["file_path"]
                    }
                ),
                Tool(
                    name="query_documentation",
                    description="Query the documentation knowledge base using natural language",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "question": {
                                "type": "string",
                                "description": "Natural language question about the documentation"
                            },
                            "use_hybrid": {
                                "type": "boolean",
                                "description": "Whether to use hybrid RAG + Knowledge Graph query (default: true)"
                            }
                        },
                        "required": ["question"]
                    }
                ),
                Tool(
                    name="add_document_to_knowledge_base",
                    description="Add a new document to the vector store knowledge base",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "file_path": {
                                "type": "string",
                                "description": "Path to the document file to add"
                            },
                            "force_reload": {
                                "type": "boolean",
                                "description": "Whether to force reload the vector store (default: false)"
                            }
                        },
                        "required": ["file_path"]
                    }
                ),
                Tool(
                    name="list_available_documents",
                    description="List all documents currently available in the knowledge base",
                    inputSchema={
                        "type": "object",
                        "properties": {}
                    }
                )
            ]
        
        # Tool call handler
        @self.server.call_tool()
        async def call_tool(name: str, arguments: Dict[str, Any]) -> list[TextContent]:
            if not self.tools_instance:
                raise RuntimeError("Tools not initialized")
            
            try:
                logger.info(f"Calling tool: {name} with arguments: {arguments}")
                
                # Route to appropriate tool method
                if name == "generate_readme":
                    result = self.tools_instance.generate_readme(
                        project_name=arguments["project_name"],
                        context_sources=arguments.get("context_sources"),
                        output_path=arguments.get("output_path")
                    )
                
                elif name == "extract_documentation_entities":
                    result = self.tools_instance.extract_documentation_entities(
                        file_path=arguments["file_path"]
                    )
                
                elif name == "query_documentation":
                    result = self.tools_instance.query_documentation(
                        question=arguments["question"],
                        use_hybrid=arguments.get("use_hybrid", True)
                    )
                
                elif name == "add_document_to_knowledge_base":
                    result = self.tools_instance.add_document_to_knowledge_base(
                        file_path=arguments["file_path"],
                        force_reload=arguments.get("force_reload", False)
                    )
                
                elif name == "list_available_documents":
                    result = self.tools_instance.list_available_documents()
                
                else:
                    result = {
                        "success": False,
                        "error": f"Unknown tool: {name}"
                    }
                
                # Format response
                import json
                response_text = json.dumps(result, indent=2, ensure_ascii=False)
                
                return [TextContent(
                    type="text",
                    text=response_text
                )]
                
            except Exception as e:
                logger.error(f"Error calling tool {name}: {e}")
                error_response = {
                    "success": False,
                    "error": str(e),
                    "tool": name
                }
                return [TextContent(
                    type="text",
                    text=json.dumps(error_response, indent=2)
                )]
        
        logger.info("MCP tools registered successfully")
    
    async def run(self):
        """Run the MCP server."""
        try:
            logger.info("Starting MCP server...")
            
            # Initialize components
            await self.initialize_components()
            
            # Register tools
            self.register_tools()
            
            # Run server
            logger.info("MCP server is ready and running")
            logger.info(f"Server name: {self.config['mcp_server']['name']}")
            logger.info(f"Enabled tools: {', '.join(self.config['mcp_server']['tools'])}")
            
            # Start server (stdio mode for MCP)
            async with self.server:
                await self.server.run()
                
        except Exception as e:
            logger.error(f"Error running MCP server: {e}")
            raise


async def main():
    """Main entry point for the MCP server."""
    try:
        server = DocumentationMCPServer()
        await server.run()
    except KeyboardInterrupt:
        logger.info("Server shutting down...")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())
