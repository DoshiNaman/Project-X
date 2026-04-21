"""Logger implementation for PostgreSQL MCP Server.

This module provides the Logger class which implements structured logging
with dual output (console and file) using structlog. The logger supports
multiple severity levels and includes timing capabilities for operations.
"""

import re
import sys
import traceback
from datetime import datetime
from typing import Any, Dict, Optional
import sys
import traceback
from datetime import datetime
from typing import Any, Dict, Optional
import structlog
from structlog.processors import JSONRenderer


def filter_sensitive_data(logger: Any, method_name: str, event_dict: Dict[str, Any]) -> Dict[str, Any]:
    """Structlog processor to filter sensitive data from log entries.
    
    This processor removes or masks sensitive information such as passwords
    and connection strings from log entries before they are written to
    console or file. It processes all string values in the event dictionary
    and replaces sensitive patterns with masked values.
    
    Sensitive patterns filtered:
    - password=<value> -> password=***REDACTED***
    - PASSWORD=<value> -> PASSWORD=***REDACTED***
    - Connection strings with embedded credentials
    - Any field named 'password', 'db_password', 'passwd'
    
    Args:
        logger: The logger instance (unused but required by structlog)
        method_name: The name of the log method (unused but required by structlog)
        event_dict: The log event dictionary to process
        
    Returns:
        Modified event dictionary with sensitive data filtered
        
    """
    # List of sensitive field names to redact
    sensitive_fields = ['password', 'db_password', 'passwd', 'secret', 'token']
    
    # Redact sensitive fields
    for field in sensitive_fields:
        if field in event_dict:
            event_dict[field] = "***REDACTED***"
    
    # Process all string values to remove sensitive patterns
    for key, value in event_dict.items():
        if isinstance(value, str):
            # Redact password patterns in strings (case-insensitive)
            value = re.sub(
                r'password\s*=\s*[^\s;]+',
                'password=***REDACTED***',
                value,
                flags=re.IGNORECASE
            )
            
            # Redact connection strings with embedded credentials
            # Pattern: postgresql://user:password@host/db
            value = re.sub(
                r'postgresql://([^:]+):([^@]+)@',
                r'postgresql://\1:***REDACTED***@',
                value,
                flags=re.IGNORECASE
            )
            
            # Pattern: postgres://user:password@host/db
            value = re.sub(
                r'postgres://([^:]+):([^@]+)@',
                r'postgres://\1:***REDACTED***@',
                value,
                flags=re.IGNORECASE
            )
            
            event_dict[key] = value
    
    return event_dict


class Logger:
    """Structured logger with dual output to console and file.
    
    This class provides structured logging capabilities using structlog with
    JSON formatting. Logs are written to both console (stdout) and a persistent
    log file. The logger supports INFO, WARNING, and ERROR severity levels,
    and includes special handling for operation timing.
    
    The logger uses a chain of processors to:
    1. Add timestamps to all log entries
    2. Add log level information
    3. Filter sensitive data (passwords, connection strings)
    4. Format logs as JSON
    5. Write to both console and file
    
    """
    
    def __init__(self, log_file_path: str):
        """Initialize logger with file output path.
        
        Sets up structlog with dual output processors for console and file
        logging. Configures JSON formatting and timestamp addition.
        
        Args:
            log_file_path: Path to the log file for persistent logging
            
        """
        self.log_file_path = log_file_path
        
        # Open log file in append mode
        self.log_file = open(log_file_path, 'a', encoding='utf-8')
        
        # Configure structlog with processors
        structlog.configure(
            processors=[
                structlog.processors.TimeStamper(fmt="iso"),
                structlog.stdlib.add_log_level,
                filter_sensitive_data,  # Filter sensitive data before rendering
                structlog.processors.StackInfoRenderer(),
                structlog.processors.format_exc_info,
                JSONRenderer()
            ],
            wrapper_class=structlog.stdlib.BoundLogger,
            context_class=dict,
            logger_factory=structlog.PrintLoggerFactory(file=sys.stdout),
            cache_logger_on_first_use=True,
        )
        
        # Create the base logger
        self._logger = structlog.get_logger()
    
    def info(self, message: str, **context: Any) -> None:
        """Log informational message with context.
        
        Logs an INFO-level message with optional contextual information.
        The message and context are formatted as structured JSON and written
        to both console and file.
        
        Args:
            message: Human-readable log message
            **context: Additional contextual information as keyword arguments
            
        Example:
            logger.info("Server started", port=5432, host="localhost")
            
        """
        self._log("INFO", message, **context)
    
    def warning(self, message: str, **context: Any) -> None:
        """Log warning message with context.
        
        Logs a WARNING-level message with optional contextual information.
        Used for non-critical issues that should be noted but don't prevent
        operation.
        
        Args:
            message: Human-readable log message
            **context: Additional contextual information as keyword arguments
            
        Example:
            logger.warning("Connection pool near capacity", 
                          active_connections=8, max_connections=10)
            
        """
        self._log("WARNING", message, **context)
    
    def error(
        self, 
        message: str, 
        error: Optional[Exception] = None, 
        **context: Any
    ) -> None:
        """Log error message with optional exception and context.
        
        Logs an ERROR-level message with optional exception information.
        If an exception is provided, the error type and stack trace are
        automatically included in the log entry.
        
        Args:
            message: Human-readable log message
            error: Optional exception object to log
            **context: Additional contextual information as keyword arguments
            
        Example:
            try:
                # some operation
            except Exception as e:
                logger.error("Operation failed", error=e, operation="query_execution")
                
        """
        # Add error information if exception provided
        if error:
            context["error_type"] = type(error).__name__
            context["error_message"] = str(error)
            context["stack_trace"] = traceback.format_exc()
        
        self._log("ERROR", message, **context)
    
    def log_operation(
        self,
        operation: str,
        duration_ms: float,
        success: bool,
        **context: Any
    ) -> None:
        """Log operation with timing and status.
        
        Logs an operation with execution duration and success status.
        This is used for tracking tool invocations and database operations
        with timing information.
        
        Args:
            operation: Name of the operation (e.g., 'query_execution', 'health_check')
            duration_ms: Execution duration in milliseconds
            success: Whether the operation succeeded
            **context: Additional contextual information as keyword arguments
            
        Example:
            logger.log_operation("query_execution", 
                               duration_ms=45.2, 
                               success=True,
                               row_count=150)
                               
        """
        level = "INFO" if success else "ERROR"
        message = f"Operation '{operation}' {'succeeded' if success else 'failed'}"
        
        context["operation"] = operation
        context["duration_ms"] = duration_ms
        context["success"] = success
        
        self._log(level, message, **context)
    
    def _log(self, level: str, message: str, **context: Any) -> None:
        """Internal method to write log entry to both console and file.
        
        This method handles the actual logging to both output targets.
        It formats the log entry as JSON and writes to console via structlog
        and directly to the log file.
        
        Args:
            level: Log level (INFO, WARNING, ERROR)
            message: Log message
            **context: Contextual information
            
        """
        import json
        
        # Convert exception objects to strings for JSON serialization
        serializable_context = {}
        for key, value in context.items():
            if isinstance(value, Exception):
                serializable_context[key] = str(value)
            else:
                try:
                    # Test if value is JSON serializable
                    json.dumps(value)
                    serializable_context[key] = value
                except (TypeError, ValueError):
                    # If not serializable, convert to string
                    serializable_context[key] = str(value)
        
        # Add timestamp and level to context
        log_data = {
            "timestamp": datetime.now().isoformat(),
            "level": level,
            "message": message,
            **serializable_context
        }
        
        # Log to console via structlog
        if level == "INFO":
            self._logger.info(message, **context)
        elif level == "WARNING":
            self._logger.warning(message, **context)
        elif level == "ERROR":
            self._logger.error(message, **context)
        
        # Log to file
        self.log_file.write(json.dumps(log_data) + "\n")
        self.log_file.flush()
    
    def close(self) -> None:
        """Close the log file.
        
        Should be called during server shutdown to ensure all logs are
        flushed and the file is properly closed.
        """
        if self.log_file:
            self.log_file.close()
