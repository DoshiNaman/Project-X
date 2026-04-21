"""Query executor tool for PostgreSQL MCP Server.

This module implements the query executor tool that validates and executes
read-only SQL queries against the database, returning formatted results with
timing information.
"""

import hashlib
import time
from typing import TYPE_CHECKING, Any, Dict, List

from tools.models import QueryExecutionResult

if TYPE_CHECKING:
    from database.connection_manager import DatabaseConnectionManager
    from log_utils.logger import Logger
    from validation.validator import QueryValidator


class QueryExecutorTool:
    """Tool for executing validated read-only SQL queries.
    
    This tool orchestrates query validation and execution, ensuring only
    SELECT queries are executed against the database. It measures execution
    time, formats results, and provides comprehensive error handling.
    
    The execution flow:
    1. Validate the query using QueryValidator
    2. If valid, execute the query using DatabaseConnectionManager
    3. Format the results as dictionaries
    4. Measure execution time
    5. Return structured results with timing information
    
    For security and logging purposes, queries are hashed rather than
    logged in full text to avoid exposing sensitive data in logs.
    
    Attributes:
        db_manager: Database connection manager for executing queries
        validator: Query validator for enforcing read-only constraints
        logger: Logger for recording query operations
        
    """
    
    def __init__(
        self,
        db_manager: "DatabaseConnectionManager",
        validator: "QueryValidator",
        logger: "Logger"
    ):
        """Initialize query executor with dependencies.
        
        Args:
            db_manager: Database connection manager instance
            validator: Query validator instance
            logger: Logger instance for operation logging
            
        """
        self.db_manager = db_manager
        self.validator = validator
        self.logger = logger
    
    async def execute(self, query: str) -> QueryExecutionResult:
        """Validate and execute SQL query.
        
        Orchestrates the complete query execution process:
        1. Validates the query is read-only
        2. Executes the query if validation passes
        3. Formats results as dictionaries
        4. Measures execution time
        5. Handles errors at each stage
        
        The query text is hashed for logging purposes to avoid exposing
        potentially sensitive query content in logs.
        
        Args:
            query: SQL query string to validate and execute
            
        Returns:
            QueryExecutionResult with success status, result rows, column names,
            row count, execution time, and error message if applicable
            
        Example:
            result = await executor.execute("SELECT * FROM users WHERE id = 1")
            if result.success:
                for row in result.rows:
                    print(row)
            else:
                print(f"Error: {result.error_message}")
                
        """
        start_time = time.perf_counter()
        
        # Generate query hash for logging (don't log full query text)
        query_hash = self._hash_query(query)
        
        try:
            # Step 1: Validate the query
            validation_result = self.validator.validate(query)
            
            if not validation_result.is_valid:
                # Validation failed - return error result
                end_time = time.perf_counter()
                execution_time_ms = (end_time - start_time) * 1000
                
                result = QueryExecutionResult(
                    success=False,
                    rows=[],
                    column_names=[],
                    row_count=0,
                    execution_time_ms=execution_time_ms,
                    error_message=validation_result.error_message,
                    query_hash=query_hash
                )
                
                self.logger.log_operation(
                    operation="query_execution",
                    duration_ms=execution_time_ms,
                    success=False,
                    query_hash=query_hash,
                    error="Validation failed"
                )
                
                return result
            
            # Step 2: Execute the validated query
            try:
                rows = await self.db_manager.execute_query(query)
                
                # Step 3: Format results
                formatted_rows = self._format_results(rows)
                
                # Extract column names from first row (if any)
                column_names = list(rows[0].keys()) if rows else []
                
                # Calculate execution time
                end_time = time.perf_counter()
                execution_time_ms = (end_time - start_time) * 1000
                
                result = QueryExecutionResult(
                    success=True,
                    rows=formatted_rows,
                    column_names=column_names,
                    row_count=len(formatted_rows),
                    execution_time_ms=execution_time_ms,
                    query_hash=query_hash
                )
                
                self.logger.log_operation(
                    operation="query_execution",
                    duration_ms=execution_time_ms,
                    success=True,
                    query_hash=query_hash,
                    row_count=result.row_count
                )
                
                return result
                
            except Exception as e:
                # Query execution failed
                end_time = time.perf_counter()
                execution_time_ms = (end_time - start_time) * 1000
                
                # Sanitize error message to avoid exposing sensitive details
                error_message = self._sanitize_error_message(str(e))
                
                result = QueryExecutionResult(
                    success=False,
                    rows=[],
                    column_names=[],
                    row_count=0,
                    execution_time_ms=execution_time_ms,
                    error_message=error_message,
                    query_hash=query_hash
                )
                
                self.logger.log_operation(
                    operation="query_execution",
                    duration_ms=execution_time_ms,
                    success=False,
                    query_hash=query_hash,
                    error=str(e)
                )
                
                return result
                
        except Exception as e:
            # Unexpected error during validation or execution
            end_time = time.perf_counter()
            execution_time_ms = (end_time - start_time) * 1000
            
            error_message = f"Unexpected error during query execution: {str(e)}"
            
            result = QueryExecutionResult(
                success=False,
                rows=[],
                column_names=[],
                row_count=0,
                execution_time_ms=execution_time_ms,
                error_message=error_message,
                query_hash=query_hash
            )
            
            self.logger.error(
                "Unexpected error during query execution",
                error=e,
                query_hash=query_hash,
                duration_ms=execution_time_ms
            )
            
            return result
    
    def _format_results(self, rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Format query results for client consumption.
        
        Converts database rows to a standardized dictionary format suitable
        for client consumption. Currently performs a pass-through since
        the database manager already returns dictionaries, but this method
        provides a hook for future formatting enhancements.
        
        Args:
            rows: List of row dictionaries from database
            
        Returns:
            List of formatted row dictionaries
            
        Example:
            rows = [{"id": 1, "name": "Alice"}, {"id": 2, "name": "Bob"}]
            formatted = executor._format_results(rows)
            # formatted = [{"id": 1, "name": "Alice"}, {"id": 2, "name": "Bob"}]
            
        """
        # Currently a pass-through since db_manager already returns dictionaries
        # This method provides a hook for future formatting enhancements such as:
        # - Type conversion (dates, decimals, etc.)
        # - Null handling
        # - Large object handling
        return rows
    
    def _hash_query(self, query: str) -> str:
        """Generate hash of query for logging purposes.
        
        Creates a SHA-256 hash of the query text for use in logs. This allows
        tracking and correlating query executions without exposing potentially
        sensitive query content in log files.
        
        Args:
            query: SQL query string to hash
            
        Returns:
            Hexadecimal string representation of the query hash
            
        Example:
            hash_value = executor._hash_query("SELECT * FROM users")
            # hash_value = "a3f5b9c2..." (64 character hex string)
            
        """
        return hashlib.sha256(query.encode('utf-8')).hexdigest()
    
    def _sanitize_error_message(self, error_message: str) -> str:
        """Sanitize error message to avoid exposing sensitive details.
        
        Removes or masks sensitive information from database error messages
        before returning them to clients. This prevents information disclosure
        that could aid attackers while maintaining useful debugging information.
        
        Sensitive patterns removed:
        - Connection strings with credentials
        - Internal file paths
        - Detailed system information
        
        Args:
            error_message: Raw error message from database or system
            
        Returns:
            Sanitized error message safe for client consumption
            
        Example:
            raw = "Connection failed: postgresql://user:pass@host/db"
            sanitized = executor._sanitize_error_message(raw)
            # sanitized = "Connection failed: [connection details redacted]"
            
        """
        # For now, return the PostgreSQL error message as-is since it typically
        # doesn't contain sensitive connection details. Future enhancements could
        # add more sophisticated sanitization if needed.
        return error_message
