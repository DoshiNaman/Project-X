"""Database connection manager for PostgreSQL MCP Server.

This module provides the DatabaseConnectionManager class which handles
PostgreSQL database connections using asyncpg with connection pooling,
automatic reconnection, and timeout enforcement.
"""

import asyncio
from typing import Any, Dict, List, Optional

import asyncpg

from config.models import ServerConfig
from log_utils.logger import Logger


class DatabaseConnectionManager:
    """Manages PostgreSQL connections with connection pooling and resilience.
    
    This class provides a robust interface for database operations with:
    - Connection pooling for efficient resource usage
    - Automatic reconnection on connection loss
    - Timeout enforcement for all operations
    - Comprehensive error handling and logging
    
    The connection pool is configured with:
    - min_size=2: Minimum number of connections maintained
    - max_size=10: Maximum number of concurrent connections
    - timeout=30: Connection acquisition timeout in seconds
    
    """
    
    def __init__(self, config: ServerConfig, logger: Logger):
        """Initialize connection manager with configuration.
        
        Args:
            config: Server configuration containing database connection parameters
            logger: Logger instance for operation logging
            
        """
        self.config = config
        self.logger = logger
        self.pool: Optional[asyncpg.Pool] = None
        self._health_check_lock: Optional[asyncio.Lock] = None
    
    async def connect(self) -> None:
        """Establish connection to PostgreSQL database.
        
        Creates an asyncpg connection pool with the configured parameters.
        The pool maintains a minimum of 2 connections and allows up to 10
        concurrent connections with a 30-second acquisition timeout.
        
        Raises:
            Exception: If connection fails, with descriptive error message
            
        """
        try:
            # Initialize the lock in the event loop context
            if self._health_check_lock is None:
                self._health_check_lock = asyncio.Lock()
            
            self.logger.info(
                "Establishing database connection",
                host=self.config.db_host,
                port=self.config.db_port,
                database=self.config.db_name,
                user=self.config.db_user
            )
            
            self.pool = await asyncpg.create_pool(
                host=self.config.db_host,
                port=self.config.db_port,
                database=self.config.db_name,
                user=self.config.db_user,
                password=self.config.db_password,
                min_size=1,
                max_size=5,
                timeout=30,
                command_timeout=self.config.operation_timeout,
                max_queries=50000,
                max_inactive_connection_lifetime=300,
                # Disable connection reset to avoid "operation in progress" errors
                setup=None,
                init=None
            )
            
            self.logger.info(
                "Database connection established successfully",
                database=self.config.db_name
            )
            
        except Exception as e:
            self.logger.error(
                "Failed to establish database connection",
                error=e,
                host=self.config.db_host,
                database=self.config.db_name
            )
            raise

    async def execute_query(
        self, 
        query: str, 
        params: tuple = ()
    ) -> List[Dict[str, Any]]:
        """Execute a query and return results.
        
        Executes a parameterized SQL query with timeout enforcement and
        automatic reconnection on connection loss. The query is executed
        within the configured operation_timeout using asyncio.wait_for.
        
        If the connection is lost, this method attempts to reconnect
        automatically before retrying the query once.
        
        Args:
            query: SQL query string to execute
            params: Tuple of query parameters for parameterized queries
            
        Returns:
            List of dictionaries representing query results, where each
            dictionary maps column names to values
            
        Raises:
            asyncio.TimeoutError: If query exceeds operation_timeout
            Exception: For other database errors
            
        """
        if not self.pool:
            raise RuntimeError("Database connection not established. Call connect() first.")
        
        try:
            # Execute query with timeout enforcement
            async with asyncio.timeout(self.config.operation_timeout):
                async with self.pool.acquire() as connection:
                    rows = await connection.fetch(query, *params)
                    
                    # Convert asyncpg.Record objects to dictionaries
                    results = [dict(row) for row in rows]
                    
                    self.logger.info(
                        "Query executed successfully",
                        row_count=len(results)
                    )
                    
                    return results
                    
        except asyncio.TimeoutError:
            self.logger.error(
                "Query execution timed out",
                timeout=self.config.operation_timeout
            )
            raise
            
        except (asyncpg.PostgresConnectionError, asyncpg.InterfaceError) as e:
            # Connection lost - attempt reconnection
            self.logger.warning(
                "Connection lost, attempting to reconnect",
                error=e
            )
            
            try:
                # Close existing pool and reconnect
                await self.close()
                await self.connect()
                
                # Retry query once after reconnection
                async with asyncio.timeout(self.config.operation_timeout):
                    async with self.pool.acquire() as connection:
                        rows = await connection.fetch(query, *params)
                        results = [dict(row) for row in rows]
                        
                        self.logger.info(
                            "Query executed successfully after reconnection",
                            row_count=len(results)
                        )
                        
                        return results
                        
            except Exception as reconnect_error:
                self.logger.error(
                    "Failed to reconnect and execute query",
                    error=reconnect_error
                )
                raise
                
        except Exception as e:
            self.logger.error(
                "Query execution failed",
                error=e
            )
            raise

    async def get_connection_info(self) -> Dict[str, str]:
        """Get database name and server version.
        
        Retrieves connection information including the database name and
        PostgreSQL server version. This is used by the health checker tool
        to provide diagnostic information.
        
        Returns:
            Dictionary containing:
                - database_name: Name of the connected database
                - server_version: PostgreSQL server version string
                
        Raises:
            RuntimeError: If connection is not established
            Exception: For database errors
            
        """
        if not self.pool:
            raise RuntimeError("Database connection not established. Call connect() first.")
        
        try:
            async with self.pool.acquire() as connection:
                # Get database name
                db_name = await connection.fetchval("SELECT current_database()")
                
                # Get server version
                version = await connection.fetchval("SELECT version()")
                
                return {
                    "database_name": db_name,
                    "server_version": version
                }
                
        except Exception as e:
            self.logger.error(
                "Failed to retrieve connection info",
                error=e
            )
            raise
    
    async def is_healthy(self) -> bool:
        """Check if connection is active.
        
        Tests the database connection by executing a simple query.
        Returns True if the connection is active and responsive,
        False otherwise. Uses a dedicated connection to avoid conflicts.
        
        Returns:
            True if connection is healthy, False otherwise
            
        """
        if not self.pool:
            self.logger.warning("Health check failed: connection not established")
            return False
        
        # Initialize lock if not already done (shouldn't happen, but safety check)
        if self._health_check_lock is None:
            self._health_check_lock = asyncio.Lock()
        
        # Use lock to prevent concurrent health checks
        async with self._health_check_lock:
            conn = None
            try:
                # Acquire connection with timeout
                conn = await asyncio.wait_for(self.pool.acquire(), timeout=5.0)
                
                # Execute simple query with timeout
                await asyncio.wait_for(conn.execute("SELECT 1"), timeout=5.0)
                
                return True
                        
            except asyncio.TimeoutError:
                self.logger.warning(
                    "Health check failed",
                    error="Timeout during health check"
                )
                return False
            except Exception as e:
                self.logger.warning(
                    "Health check failed",
                    error=str(e)
                )
                return False
            finally:
                # Always release connection if acquired
                if conn is not None:
                    try:
                        await self.pool.release(conn, timeout=1.0)
                    except Exception:
                        # Ignore errors during release
                        pass

    async def close(self) -> None:
        """Close database connections.
        
        Gracefully closes the connection pool and releases all database
        connections. This should be called during server shutdown to
        ensure proper cleanup of resources.
        
        """
        if self.pool:
            try:
                self.logger.info("Closing database connection pool")
                # Give a grace period for ongoing operations
                await asyncio.sleep(0.5)
                await self.pool.close()
                self.pool = None
                self._health_check_lock = None
                self.logger.info("Database connection pool closed successfully")
                
            except Exception as e:
                self.logger.error(
                    "Error closing database connection pool",
                    error=e
                )
                raise
