"""Run the MCP Documentation Generator Server."""
import asyncio
import sys

from src.mcp_server.server import DocumentationMCPServer
from src.utils.logger import setup_logger


logger = setup_logger(__name__)


def main():
    """Main entry point for running the MCP server."""
    try:
        logger.info("="*70)
        logger.info("MCP Documentation Generator Server")
        logger.info("="*70)
        
        # Create and run server
        server = DocumentationMCPServer()
        asyncio.run(server.run())
        
    except KeyboardInterrupt:
        logger.info("\nServer shutdown requested")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
