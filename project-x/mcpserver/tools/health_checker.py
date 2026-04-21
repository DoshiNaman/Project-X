"""Health checker tool for PostgreSQL MCP Server.

This module implements the health checker tool that verifies database
connection health and returns diagnostic information.
"""

import time
from typing import TYPE_CHECKING

from tools.models import HealthCheckResult

if TYPE_CHECKING:
    from database.connection_manager import DatabaseConnectionManager
    from log_utils.logger import Logger


class HealthCheckerTool:
    """Tool for checking database connection health.
    
    This tool tests the database connection and retrieves connection
    information including database name and server version. It measures
    response time and handles connection failures gracefully.
    
    Attributes:
        db_manager: Database connection manager for executing health checks
        logger: Logger for recording health check operations
        
    """
    
    def __init__(
        self,
        db_manager: "DatabaseConnectionManager",
        logger: "Logger"
    ):
        """Initialize health checker with database manager and logger.
        
        Args:
            db_manager: Database connection manager instance
            logger: Logger instance for operation logging
        """
        self.db_manager = db_manager
        self.logger = logger
    
    async def execute(self) -> HealthCheckResult:
        """Execute health check and return status.
        
        Tests the database connection by calling db_manager.is_healthy().
        If the connection is healthy, retrieves connection information
        including database name and server version. Measures the total
        response time in milliseconds.
        
        Returns:
            HealthCheckResult with connection status, database info, and timing
            
        """
        start_time = time.perf_counter()
        
        try:
            # Test connection health
            is_healthy = await self.db_manager.is_healthy()
            
            if is_healthy:
                # Connection is healthy, retrieve connection info
                try:
                    conn_info = await self.db_manager.get_connection_info()
                    
                    # Calculate response time
                    end_time = time.perf_counter()
                    response_time_ms = (end_time - start_time) * 1000
                    
                    result = HealthCheckResult(
                        is_healthy=True,
                        database_name=conn_info.get("database_name"),
                        server_version=conn_info.get("server_version"),
                        response_time_ms=response_time_ms
                    )
                    
                    self.logger.log_operation(
                        operation="health_check",
                        duration_ms=response_time_ms,
                        success=True,
                        database_name=result.database_name
                    )
                    
                    return result
                    
                except Exception as e:
                    # Failed to get connection info even though connection is healthy
                    end_time = time.perf_counter()
                    response_time_ms = (end_time - start_time) * 1000
                    
                    error_msg = f"Connection healthy but failed to retrieve info: {str(e)}"
                    
                    result = HealthCheckResult(
                        is_healthy=False,
                        error_message=error_msg,
                        response_time_ms=response_time_ms
                    )
                    
                    self.logger.log_operation(
                        operation="health_check",
                        duration_ms=response_time_ms,
                        success=False,
                        error=str(e)
                    )
                    
                    return result
            else:
                # Connection is not healthy
                end_time = time.perf_counter()
                response_time_ms = (end_time - start_time) * 1000
                
                result = HealthCheckResult(
                    is_healthy=False,
                    error_message="Database connection is not healthy",
                    response_time_ms=response_time_ms
                )
                
                self.logger.log_operation(
                    operation="health_check",
                    duration_ms=response_time_ms,
                    success=False
                )
                
                return result
                
        except Exception as e:
            # Unexpected error during health check
            end_time = time.perf_counter()
            response_time_ms = (end_time - start_time) * 1000
            
            error_msg = f"Health check failed with error: {str(e)}"
            
            result = HealthCheckResult(
                is_healthy=False,
                error_message=error_msg,
                response_time_ms=response_time_ms
            )
            
            self.logger.error(
                "Health check failed with unexpected error",
                error=e,
                duration_ms=response_time_ms
            )
            
            return result
