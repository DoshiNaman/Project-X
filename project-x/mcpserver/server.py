"""FastMCP server implementation for PostgreSQL MCP Server.

This module implements the main FastMCP server component that initializes
all tools, manages the database connection, and handles server lifecycle.
"""

from typing import TYPE_CHECKING

from fastmcp import FastMCP
from fastmcp.server.lifespan import lifespan

from database.connection_manager import DatabaseConnectionManager
from tools.health_checker import HealthCheckerTool
from tools.query_executor import QueryExecutorTool
from tools.schema_describer import SchemaDescriberTool
from tools.table_inspector import TableInspectorTool
from validation.validator import QueryValidator

if TYPE_CHECKING:
    from config.models import ServerConfig
    from log_utils.logger import Logger


class PostgresMCPServer:
    """Main FastMCP server component for PostgreSQL database access.
    
    This class orchestrates the initialization and lifecycle of the MCP server,
    including database connection management, tool registration, and graceful
    shutdown. It follows a dependency injection pattern where all components
    receive their dependencies through the constructor.
    
    The server creates and manages:
    - DatabaseConnectionManager for database operations
    - QueryValidator for enforcing read-only constraints
    - HealthCheckerTool for connection health checks
    - SchemaDescriberTool for retrieving all table schemas
    - TableInspectorTool for inspecting specific tables
    - QueryExecutorTool for executing validated queries
    
    All tools are registered with FastMCP during initialization and are
    available for client invocation through the MCP protocol.
    
    Attributes:
        config: Server configuration with database connection parameters
        logger: Logger for recording server operations and errors
        db_manager: Database connection manager instance
        validator: Query validator instance
        health_checker: Health checker tool instance
        schema_describer: Schema describer tool instance
        table_inspector: Table inspector tool instance
        query_executor: Query executor tool instance
        
    """
    
    def __init__(self, config: "ServerConfig", logger: "Logger"):
        """Initialize the MCP server with configuration and logger.
        
        Creates all server components using dependency injection. The database
        connection is not established at this point - call initialize() to
        establish the connection and register tools.
        
        Args:
            config: Server configuration with database connection parameters
            logger: Logger instance for operation logging
            
        """
        self.config = config
        self.logger = logger
        
        # Create database connection manager
        self.db_manager = DatabaseConnectionManager(config, logger)
        
        # Create query validator
        self.validator = QueryValidator(logger)
        
        # Create all tools with dependency injection
        self.health_checker = HealthCheckerTool(self.db_manager, logger)
        self.schema_describer = SchemaDescriberTool(self.db_manager, logger)
        self.table_inspector = TableInspectorTool(self.db_manager, logger)
        self.query_executor = QueryExecutorTool(
            self.db_manager,
            self.validator,
            logger
        )
        
        # Define lifespan handler for database connection
        @lifespan
        async def db_lifespan(server):
            """Initialize database connection in FastMCP's event loop."""
            try:
                self.logger.info("Initializing database connection in FastMCP event loop")
                await self.db_manager.connect()
                
                # Verify connection
                is_healthy = await self.db_manager.is_healthy()
                if not is_healthy:
                    raise RuntimeError("Database connection health check failed")
                
                conn_info = await self.db_manager.get_connection_info()
                self.logger.info(
                    "Database ready in FastMCP event loop",
                    database_name=conn_info.get("database_name")
                )
                
                yield {}  # Lifespan context (empty for now)
                
            finally:
                # Cleanup on shutdown
                self.logger.info("Closing database connection")
                await self.db_manager.close()
        
        # Create FastMCP instance with lifespan
        self.mcp = FastMCP("PostgreSQL MCP Server", lifespan=db_lifespan)
        
        self.logger.info(
            "PostgresMCPServer initialized",
            db_host=config.db_host,
            db_port=config.db_port,
            db_name=config.db_name
        )

    async def initialize(self) -> None:
        """Register tools with FastMCP.
        
        This method performs the following initialization steps:
        1. Registers all tools with the FastMCP tool registry
        2. Logs successful initialization
        
        Note: Database connection is now established in the lifespan handler
        within FastMCP's event loop to avoid event loop conflicts.
        
        Raises:
            Exception: If tool registration fails
            
        """
        try:
            # Register tools with FastMCP
            self._register_tools()
            
            self.logger.info(
                "Tools registered with FastMCP",
                tools=["health_check", "describe_schema", "inspect_table", "execute_query"]
            )
            
            # Log successful initialization
            self.logger.info("PostgresMCPServer initialization complete")
            
        except Exception as e:
            # Log initialization failure with full error details
            self.logger.error(
                "PostgresMCPServer initialization failed",
                error=e
            )
            # Re-raise the exception to terminate server startup
            raise
    
    async def shutdown(self) -> None:
        """Close log file and cleanup resources.
        
        This method performs graceful shutdown of the server.
        Note: Database connections are now closed in the lifespan handler.
        
        """
        try:
            self.logger.info("Shutting down PostgresMCPServer")
            
            # Close log file
            self.logger.info("PostgresMCPServer shutdown complete")
            self.logger.close()
            
        except Exception as e:
            # Log shutdown errors but don't raise - we're shutting down anyway
            self.logger.error("Error during PostgresMCPServer shutdown", error=e)
            # Still try to close the logger
            try:
                self.logger.close()
            except Exception:
                pass  # Ignore errors closing logger during shutdown

    def _register_tools(self) -> None:
        """Register all tools with FastMCP tool registry.
        
        This method registers wrapper functions for each tool with the FastMCP
        server. Each wrapper function calls the corresponding tool's execute()
        method and returns the result.
        
        The following tools are registered:
        - health_check: Check database connection health
        - describe_schema: Retrieve schema information for all tables
        - inspect_table: Retrieve detailed schema information for a specific table
        - execute_query: Execute a read-only SQL query
        
        """
        
        # Register health_check tool
        @self.mcp.tool
        async def health_check() -> dict:
            """Check database connection health and return status information.
            
            Returns connection status, database name, server version, and response time.
            This tool takes no parameters and can be used to verify the database
            is accessible before performing other operations.
            
            Returns:
                Dictionary with health check results including:
                - is_healthy: Boolean indicating if connection is active
                - database_name: Name of the connected database (if healthy)
                - server_version: PostgreSQL server version (if healthy)
                - response_time_ms: Response time in milliseconds
                - error_message: Error details (if unhealthy)
            """
            result = await self.health_checker.execute()
            return {
                "is_healthy": result.is_healthy,
                "database_name": result.database_name,
                "server_version": result.server_version,
                "response_time_ms": result.response_time_ms,
                "error_message": result.error_message,
                "timestamp": result.timestamp.isoformat()
            }
        
        # Register describe_schema tool
        @self.mcp.tool
        async def describe_schema() -> dict:
            """Retrieve schema information for all tables in the database.
            
            Returns comprehensive schema information including table names, columns,
            data types, and constraints for all tables in the database. This tool
            takes no parameters and provides a complete overview of the database structure.
            
            Returns:
                Dictionary with schema description including:
                - tables: List of table schemas with columns and constraints
                - table_count: Total number of tables
                - timestamp: When the schema was retrieved
                - error_message: Error details (if failed)
            """
            result = await self.schema_describer.execute()
            
            # Convert result to dictionary format
            tables_data = []
            for table in result.tables:
                columns_data = [
                    {
                        "column_name": col.column_name,
                        "data_type": col.data_type,
                        "is_nullable": col.is_nullable,
                        "column_default": col.column_default
                    }
                    for col in table.columns
                ]
                
                tables_data.append({
                    "table_name": table.table_name,
                    "schema_name": table.schema_name,
                    "columns": columns_data,
                    "constraints": table.constraints
                })
            
            return {
                "tables": tables_data,
                "table_count": result.table_count,
                "timestamp": result.timestamp.isoformat()
            }
        
        # Register inspect_table tool
        @self.mcp.tool
        async def inspect_table(table_name: str) -> dict:
            """Retrieve detailed schema information for a specific table.
            
            Returns comprehensive information about a single table including columns,
            data types, constraints, indexes, and foreign key relationships. The table
            name can be provided in qualified (schema.table) or unqualified format.
            
            Args:
                table_name: Name of the table to inspect (e.g., 'users' or 'public.users')
            
            Returns:
                Dictionary with table inspection results including:
                - table_name: Name of the table
                - schema_name: Schema containing the table
                - columns: List of column definitions with types and constraints
                - indexes: List of indexes on the table
                - foreign_keys: List of foreign key relationships
                - constraints: List of table constraints
                - exists: Boolean indicating if the table exists
                - error_message: Error details (if failed)
            """
            result = await self.table_inspector.execute(table_name)
            
            # Convert result to dictionary format
            if not result.exists or result.error_message:
                return {
                    "table_name": result.table_name,
                    "schema_name": result.schema_name,
                    "exists": result.exists,
                    "error_message": result.error_message,
                    "columns": [],
                    "indexes": [],
                    "foreign_keys": [],
                    "constraints": []
                }
            
            columns_data = [
                {
                    "column_name": col.column_name,
                    "data_type": col.data_type,
                    "is_nullable": col.is_nullable,
                    "column_default": col.column_default
                }
                for col in result.columns
            ]
            
            indexes_data = [
                {
                    "index_name": idx.index_name,
                    "columns": idx.columns,
                    "is_unique": idx.is_unique,
                    "is_primary": idx.is_primary
                }
                for idx in result.indexes
            ]
            
            foreign_keys_data = [
                {
                    "constraint_name": fk.constraint_name,
                    "column_name": fk.column_name,
                    "referenced_table": fk.referenced_table,
                    "referenced_column": fk.referenced_column
                }
                for fk in result.foreign_keys
            ]
            
            return {
                "table_name": result.table_name,
                "schema_name": result.schema_name,
                "exists": result.exists,
                "columns": columns_data,
                "indexes": indexes_data,
                "foreign_keys": foreign_keys_data,
                "constraints": result.constraints
            }
        
        # Register execute_query tool
        @self.mcp.tool
        async def execute_query(query: str) -> dict:
            """Execute a read-only SQL query against the database.
            
            Validates and executes a SELECT query, returning the result set with
            column names and row data. Only SELECT statements are permitted - any
            queries containing INSERT, UPDATE, DELETE, DROP, ALTER, CREATE, or
            TRUNCATE will be rejected.
            
            Args:
                query: SQL SELECT query to execute
            
            Returns:
                Dictionary with query execution results including:
                - success: Boolean indicating if query executed successfully
                - rows: List of result rows as dictionaries
                - column_names: List of column names in the result set
                - row_count: Number of rows returned
                - execution_time_ms: Query execution time in milliseconds
                - error_message: Error details (if failed)
                - query_hash: SHA-256 hash of the query for logging
            """
            result = await self.query_executor.execute(query)
            
            return {
                "success": result.success,
                "rows": result.rows,
                "column_names": result.column_names,
                "row_count": result.row_count,
                "execution_time_ms": result.execution_time_ms,
                "error_message": result.error_message,
                "query_hash": result.query_hash
            }
    
    def run(self, transport: str = "stdio", host: str = "0.0.0.0", port: int = 8000) -> None:
        """Run the FastMCP server with the specified transport.
        
        This method starts the FastMCP server using the specified transport
        mechanism. The database connection is initialized automatically via
        the lifespan handler.
        
        Args:
            transport: Transport mechanism to use ('stdio' or 'http')
                      Default is 'stdio' for local connections
            host: Host to bind to for HTTP transport (default: 0.0.0.0)
            port: Port to bind to for HTTP transport (default: 8000)
        
        """
        self.logger.info(f"Starting FastMCP server with {transport} transport on {host}:{port}")
        
        # For HTTP transport, pass host and port
        if transport == "http":
            self.mcp.run(transport=transport, host=host, port=port)
        else:
            self.mcp.run(transport=transport)
