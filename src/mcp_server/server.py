"""MCP Server for ContextBot Documentation Generator.

This MCP server provides tools to interact with the chatbot and generate
documentation based on user context or existing documentation.
"""
import asyncio
import json
from pathlib import Path
from typing import Optional, Any
from datetime import datetime

from mcp.server import Server
from mcp.types import (
    Tool,
    TextContent,
    ImageContent,
    EmbeddedResource,
    LoggingLevel
)
import mcp.server.stdio

from ..document_loader import DocumentProcessor
from ..vectorstore import VectorStoreManager
from ..query_engine import QueryEngine
from ..knowledge_graph.graph_builder import KnowledgeGraphBuilder
from ..knowledge_graph.graph_query import KnowledgeGraphQuery
from ..knowledge_graph.hybrid_query import HybridQueryEngine
from ..utils.config_loader import load_config
from ..utils.logger import setup_logger
from .doc_generator import DocumentationGenerator


logger = setup_logger("mcp_server")


class ContextBotMCPServer:
    """MCP Server for ContextBot."""
    
    def __init__(self, config_path: str = "config/config.yaml"):
        """Initialize the MCP server.
        
        Args:
            config_path: Path to configuration file
        """
        self.config = load_config(config_path)
        self.server = Server("contextbot-mcp")
        self.bot = None
        self.doc_generator = None
        
        # Register handlers
        self._register_handlers()
        
        logger.info("MCP Server initialized")
    
    def _register_handlers(self):
        """Register all MCP handlers."""
        
        @self.server.list_tools()
        async def list_tools() -> list[Tool]:
            """List available tools."""
            return [
                Tool(
                    name="query_chatbot",
                    description=(
                        "Query the ContextBot chatbot with a question about the documented projects. "
                        "Returns an answer based on the knowledge base and source documents."
                    ),
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "question": {
                                "type": "string",
                                "description": "The question to ask the chatbot"
                            },
                            "use_kg": {
                                "type": "boolean",
                                "description": "Use knowledge graph for enhanced results",
                                "default": True
                            }
                        },
                        "required": ["question"]
                    }
                ),
                Tool(
                    name="generate_documentation",
                    description=(
                        "Generate markdown documentation based on user-provided context. "
                        "Creates a new .md file with structured content."
                    ),
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "topic": {
                                "type": "string",
                                "description": "The main topic or title for the documentation"
                            },
                            "context": {
                                "type": "string",
                                "description": "The context or information to include in the documentation"
                            },
                            "output_path": {
                                "type": "string",
                                "description": "Path where to save the generated .md file (relative to data/generated/)",
                                "default": None
                            },
                            "include_examples": {
                                "type": "boolean",
                                "description": "Include code examples if detected in context",
                                "default": True
                            }
                        },
                        "required": ["topic", "context"]
                    }
                ),
                Tool(
                    name="generate_from_existing",
                    description=(
                        "Generate new documentation based on existing documentation in the knowledge base. "
                        "Analyzes similar documents and creates a new .md file with related content."
                    ),
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "topic": {
                                "type": "string",
                                "description": "The topic for the new documentation"
                            },
                            "reference_topics": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Topics or keywords to search in existing documentation",
                            },
                            "output_path": {
                                "type": "string",
                                "description": "Path where to save the generated .md file (relative to data/generated/)",
                                "default": None
                            },
                            "style": {
                                "type": "string",
                                "enum": ["technical", "tutorial", "reference", "overview"],
                                "description": "Style of documentation to generate",
                                "default": "technical"
                            }
                        },
                        "required": ["topic", "reference_topics"]
                    }
                ),
                Tool(
                    name="list_documents",
                    description="List all available documents in the knowledge base.",
                    inputSchema={
                        "type": "object",
                        "properties": {}
                    }
                ),
                Tool(
                    name="reset_conversation",
                    description="Reset the chatbot's conversation history.",
                    inputSchema={
                        "type": "object",
                        "properties": {}
                    }
                )
            ]
        
        @self.server.call_tool()
        async def call_tool(name: str, arguments: Any) -> list[TextContent]:
            """Handle tool calls."""
            try:
                # Initialize bot if not already done
                if self.bot is None:
                    await self._initialize_bot()
                
                if name == "query_chatbot":
                    return await self._query_chatbot(arguments)
                
                elif name == "generate_documentation":
                    return await self._generate_documentation(arguments)
                
                elif name == "generate_from_existing":
                    return await self._generate_from_existing(arguments)
                
                elif name == "list_documents":
                    return await self._list_documents()
                
                elif name == "reset_conversation":
                    return await self._reset_conversation()
                
                else:
                    raise ValueError(f"Unknown tool: {name}")
                    
            except Exception as e:
                logger.error(f"Error calling tool {name}: {e}")
                return [TextContent(
                    type="text",
                    text=f"Error: {str(e)}"
                )]
    
    async def _initialize_bot(self):
        """Initialize the chatbot asynchronously."""
        logger.info("Initializing ContextBot...")
        
        # Import here to avoid circular imports
        import os
        from dotenv import load_dotenv
        load_dotenv()
        
        # Validate API key
        if not os.getenv("GROQ_API_KEY"):
            raise ValueError("GROQ_API_KEY not found in environment variables")
        
        # Initialize document processor
        doc_processor = DocumentProcessor(
            docs_path=self.config["data"]["docs_path"],
            chunk_size=self.config["embeddings"]["chunk_size"],
            chunk_overlap=self.config["embeddings"]["chunk_overlap"]
        )
        
        # Initialize vector store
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
        
        # Initialize query engine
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
            builder = KnowledgeGraphBuilder.load(graph_path)
            kg_query = KnowledgeGraphQuery(builder.graph)
            hybrid_engine = HybridQueryEngine(
                rag_chain=query_engine.chain,
                kg_query=kg_query,
                memory=query_engine.memory
            )
            logger.info("Knowledge graph loaded successfully")
        
        # Store components
        self.bot = {
            'query_engine': query_engine,
            'hybrid_engine': hybrid_engine,
            'vectorstore': vectorstore,
            'doc_processor': doc_processor
        }
        
        # Initialize documentation generator
        self.doc_generator = DocumentationGenerator(
            query_engine=query_engine,
            config=self.config
        )
        
        logger.info("ContextBot ready!")
    
    async def _query_chatbot(self, arguments: dict) -> list[TextContent]:
        """Query the chatbot."""
        question = arguments["question"]
        use_kg = arguments.get("use_kg", True)
        
        logger.info(f"Query: {question}")
        
        # Use hybrid engine if available and requested
        if use_kg and self.bot['hybrid_engine'] is not None:
            response = self.bot['hybrid_engine'].query(question)
        else:
            response = self.bot['query_engine'].query(question)
        
        # Format response
        result = f"**Answer:**\n{response['answer']}\n\n"
        
        if 'sources' in response and response['sources']:
            sources = ', '.join(set(response['sources']))
            result += f"**Sources:** {sources}\n\n"
        
        if 'source' in response:
            result += f"**Query Type:** {response['source']}\n\n"
        
        if 'data' in response and response['data']:
            result += f"**Structured Data:**\n```json\n{json.dumps(response['data'], indent=2)}\n```\n"
        
        return [TextContent(type="text", text=result)]
    
    async def _generate_documentation(self, arguments: dict) -> list[TextContent]:
        """Generate documentation from user context."""
        topic = arguments["topic"]
        context = arguments["context"]
        output_path = arguments.get("output_path")
        include_examples = arguments.get("include_examples", True)
        
        logger.info(f"Generating documentation for: {topic}")
        
        # Generate documentation
        doc_content = await self.doc_generator.generate_from_context(
            topic=topic,
            context=context,
            include_examples=include_examples
        )
        
        # Save to file
        if output_path is None:
            # Generate filename from topic
            filename = topic.lower().replace(" ", "_").replace("/", "_") + ".md"
            output_path = filename
        
        output_file = Path("data/generated") / output_path
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(doc_content)
        
        logger.info(f"Documentation saved to: {output_file}")
        
        result = f"**Documentation Generated Successfully!**\n\n"
        result += f"**Topic:** {topic}\n"
        result += f"**Output File:** {output_file}\n\n"
        result += f"**Preview:**\n```markdown\n{doc_content[:500]}...\n```\n"
        
        return [TextContent(type="text", text=result)]
    
    async def _generate_from_existing(self, arguments: dict) -> list[TextContent]:
        """Generate documentation based on existing docs."""
        topic = arguments["topic"]
        reference_topics = arguments["reference_topics"]
        output_path = arguments.get("output_path")
        style = arguments.get("style", "technical")
        
        logger.info(f"Generating documentation from existing docs: {topic}")
        
        # Generate documentation
        doc_content = await self.doc_generator.generate_from_existing(
            topic=topic,
            reference_topics=reference_topics,
            style=style
        )
        
        # Save to file
        if output_path is None:
            filename = topic.lower().replace(" ", "_").replace("/", "_") + ".md"
            output_path = filename
        
        output_file = Path("data/generated") / output_path
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(doc_content)
        
        logger.info(f"Documentation saved to: {output_file}")
        
        result = f"**Documentation Generated from Existing Docs!**\n\n"
        result += f"**Topic:** {topic}\n"
        result += f"**Style:** {style}\n"
        result += f"**Reference Topics:** {', '.join(reference_topics)}\n"
        result += f"**Output File:** {output_file}\n\n"
        result += f"**Preview:**\n```markdown\n{doc_content[:500]}...\n```\n"
        
        return [TextContent(type="text", text=result)]
    
    async def _list_documents(self) -> list[TextContent]:
        """List all documents in the knowledge base."""
        docs_path = Path(self.config["data"]["docs_path"])
        
        if not docs_path.exists():
            return [TextContent(
                type="text",
                text="No documents directory found."
            )]
        
        # Find all markdown files
        md_files = list(docs_path.rglob("*.md"))
        
        if not md_files:
            return [TextContent(
                type="text",
                text="No documents found in the knowledge base."
            )]
        
        result = f"**Available Documents ({len(md_files)}):**\n\n"
        for doc in sorted(md_files):
            relative_path = doc.relative_to(docs_path)
            result += f"- {relative_path}\n"
        
        return [TextContent(type="text", text=result)]
    
    async def _reset_conversation(self) -> list[TextContent]:
        """Reset the conversation."""
        if self.bot and self.bot['query_engine']:
            self.bot['query_engine'].reset_conversation()
        
        return [TextContent(
            type="text",
            text="Conversation history has been reset."
        )]
    
    async def run(self):
        """Run the MCP server."""
        async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                self.server.create_initialization_options()
            )


async def main():
    """Main entry point."""
    server = ContextBotMCPServer()
    await server.run()


if __name__ == "__main__":
    asyncio.run(main())
