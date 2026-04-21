"""Query validation module.

This module provides query validation functionality to enforce read-only
operations on SQL queries. It exports the QueryValidator class for validating
queries and the ValidationResult dataclass for representing validation outcomes.
"""

from validation.models import ValidationResult
from validation.validator import QueryValidator

__all__ = ['QueryValidator', 'ValidationResult']
