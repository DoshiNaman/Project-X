#!/usr/bin/env python
"""
Main entry point for PostgreSQL MCP Server.

Usage:
    python main.py              # Run HTTP server on port 3000 (default)
    python main.py -p 8080      # Run HTTP server on custom port
    python main.py --port 3000 --host 0.0.0.0  # Full options
"""

import argparse
import asyncio
import sys
from typing import Optional

from config.manager import ConfigManager
from log_utils.logger import Logger
from server import PostgresMCPServer


async def initialize_server() -> tuple[PostgresMCPServer, Logger]:
    """Initialize the server and logger.
    
    Returns:
        Tuple of (server, logger)
    """
    # Load configuration from environment variables
    config = ConfigManager.load_from_env()
    ConfigManager.validate(config)
    
    # Initialize logger
    logger = Logger(config.log_file_path)
    logger.info("Starting PostgreSQL MCP Server")
    
    # Create and initialize server
    server = PostgresMCPServer(config, logger)
    await server.initialize()
    
    return server, logger


async def run_server_async(args) -> tuple:
    """Run the server asynchronously with proper lifecycle management."""
    server: Optional[PostgresMCPServer] = None
    logger: Optional[Logger] = None
    
    try:
        # Initialize server
        server, logger = await initialize_server()
        
        # Always use HTTP transport
        transport = "http"
        logger.info(f"Starting HTTP server on http://{args.host}:{args.port}")
        print(f"\n🚀 PostgreSQL MCP Server starting on http://{args.host}:{args.port}")
        print(f"📡 SSE endpoint: http://{args.host}:{args.port}/sse")
        print(f"🔗 Connect LibreChat to: http://localhost:{args.port}/sse\n")
        
        # Note: server.run() is a blocking call that manages its own event loop
        # We need to call it from the main thread, not from within an async context
        return (server, logger, transport)
        
    except Exception as e:
        error_msg = f"Failed to initialize PostgreSQL MCP Server: {e}"
        if logger:
            logger.error(error_msg, error=e)
        print(f"\n❌ {error_msg}", file=sys.stderr)
        raise


def main() -> None:
    """Main entry point for the PostgreSQL MCP Server."""
    # Parse command-line arguments
    parser = argparse.ArgumentParser(
        description="PostgreSQL MCP Server - Model Context Protocol server for PostgreSQL",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                    # Run HTTP server on port 3000
  python main.py -p 8080            # Run HTTP server on port 8080
  python main.py --host 0.0.0.0 --port 3000
        """
    )
    parser.add_argument(
        "--port",
        "-p",
        type=int,
        default=3000,
        help="Port to listen on for HTTP transport (default: 3000)",
    )
    parser.add_argument(
        "--host",
        default="0.0.0.0",
        help="Host to bind to for HTTP transport (default: 0.0.0.0)",
    )
    
    args = parser.parse_args()
    
    server: Optional[PostgresMCPServer] = None
    logger: Optional[Logger] = None
    
    try:
        # Initialize server asynchronously
        server, logger, transport = asyncio.run(run_server_async(args))
        
        # Run server with HTTP transport (blocking call)
        # FastMCP's run() method manages its own event loop
        server.run(transport=transport, host=args.host, port=args.port)
        
    except KeyboardInterrupt:
        # Handle Ctrl+C gracefully
        if logger:
            logger.info("Keyboard interrupt received, shutting down")
        print("\n\n👋 Server stopped")
    except Exception as e:
        if logger:
            logger.error("Server error", error=e)
        sys.exit(1)
    finally:
        # Ensure cleanup happens
        if server:
            try:
                asyncio.run(server.shutdown())
            except Exception as e:
                if logger:
                    logger.error("Error during cleanup", error=e)


if __name__ == "__main__":
    main()
