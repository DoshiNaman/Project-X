"""Logging data models for PostgreSQL MCP Server.

This module defines the data models used for structured logging,
including log entries with all required fields for comprehensive
operation tracking and debugging.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, Optional


@dataclass
class LogEntry:
    """Structured log entry for operation tracking.
    
    This dataclass represents a single log entry with all fields required
    for comprehensive logging including timing, status, context, and error
    information. Log entries are used by the Logger class to create
    structured logs in JSON format.
    
    Attributes:
        timestamp: When the log entry was created
        level: Severity level - one of: 'INFO', 'WARNING', 'ERROR'
        operation: Name of the operation being logged (e.g., 'query_execution', 'health_check')
        message: Human-readable log message
        duration_ms: Optional execution duration in milliseconds for timed operations
        success: Optional boolean indicating operation success/failure
        context: Additional contextual information as key-value pairs
        error_type: Optional error type/class name for error logs
        stack_trace: Optional stack trace for error logs
    
    """
    
    timestamp: datetime
    level: str
    operation: str
    message: str
    duration_ms: Optional[float] = None
    success: Optional[bool] = None
    context: Dict[str, Any] = field(default_factory=dict)
    error_type: Optional[str] = None
    stack_trace: Optional[str] = None
