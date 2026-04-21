"""Data models for query validation.

This module defines the data structures used by the query validation system
to represent validation results and related information.
"""

from dataclasses import dataclass, field
from typing import Optional, List


@dataclass
class ValidationResult:
    """Result of query validation.
    
    This dataclass encapsulates the outcome of validating a SQL query
    for read-only operations. It indicates whether the query passed
    validation and provides detailed error information if validation failed.
    
    Attributes:
        is_valid: True if the query passed all validation checks, False otherwise
        error_message: Human-readable description of why validation failed (None if valid)
        blocked_keywords: List of write operation keywords found in the query
        
    """
    is_valid: bool
    error_message: Optional[str] = None
    blocked_keywords: List[str] = field(default_factory=list)
