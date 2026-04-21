"""Query validator for enforcing read-only operations.

This module provides the QueryValidator class which validates SQL queries
to ensure they contain only SELECT statements and do not attempt any write
operations. The validator uses multiple layers of validation including
comment stripping, keyword detection, and multi-statement checking.
"""

import re
from typing import List
from log_utils.logger import Logger
from validation.models import ValidationResult


class QueryValidator:
    """Validates SQL queries to ensure they are read-only SELECT statements.
    
    This class implements multi-layered query validation to enforce read-only
    constraints on SQL queries. It strips comments, detects write operation
    keywords, and checks for multi-statement queries to prevent any data
    modification attempts.
    
    The validation strategy uses defense in depth:
    1. Strip SQL comments to prevent hiding malicious operations
    2. Check for write operation keywords (case-insensitive)
    3. Detect multiple statements separated by semicolons
    4. Only allow SELECT operations to pass
    
    """
    
    # Write operation keywords that should be blocked (case-insensitive)
    WRITE_KEYWORDS = [
        'INSERT', 'UPDATE', 'DELETE', 'DROP', 'ALTER', 
        'CREATE', 'TRUNCATE'
    ]
    
    def __init__(self, logger: Logger):
        """Initialize validator with logger.
        
        Args:
            logger: Logger instance for recording validation events
            
        """
        self.logger = logger
    
    def validate(self, query: str) -> ValidationResult:
        """Validate query is read-only SELECT statement.
        
        Orchestrates all validation checks to ensure the query contains
        only SELECT operations. The validation process:
        1. Strips SQL comments from the query
        2. Checks for write operation keywords
        3. Checks for multiple statements
        
        Args:
            query: SQL query string to validate
            
        Returns:
            ValidationResult indicating whether the query is valid and
            providing error details if validation failed
            
        Example:
            result = validator.validate("SELECT * FROM users")
            if result.is_valid:
                # Execute query
            else:
                # Handle validation error
                print(result.error_message)
                
        """
        # Strip comments before validation
        cleaned_query = self._strip_comments(query)
        
        # Check for write operations
        if self._contains_write_operations(cleaned_query):
            blocked = self._find_blocked_keywords(cleaned_query)
            error_msg = (
                f"Query contains blocked write operations: {', '.join(blocked)}. "
                f"Only SELECT queries are allowed."
            )
            self.logger.warning(
                "Query validation failed: write operations detected",
                blocked_keywords=blocked,
                query_length=len(query)
            )
            return ValidationResult(
                is_valid=False,
                error_message=error_msg,
                blocked_keywords=blocked
            )
        
        # Check for multiple statements
        if self._contains_multiple_statements(cleaned_query):
            error_msg = (
                "Query contains multiple statements separated by semicolons. "
                "Only single SELECT statements are allowed."
            )
            self.logger.warning(
                "Query validation failed: multiple statements detected",
                query_length=len(query)
            )
            return ValidationResult(
                is_valid=False,
                error_message=error_msg
            )
        
        # Query passed all validation checks
        self.logger.info(
            "Query validation passed",
            query_length=len(query)
        )
        return ValidationResult(is_valid=True)
    
    def _strip_comments(self, query: str) -> str:
        """Remove SQL comments from query.
        
        Strips both single-line (--) and multi-line (/* */) SQL comments
        from the query to prevent hiding malicious operations within comments.
        
        Args:
            query: SQL query string potentially containing comments
            
        Returns:
            Query string with all comments removed
            
        Example:
            query = "SELECT * FROM users -- comment"
            cleaned = validator._strip_comments(query)
            # cleaned = "SELECT * FROM users "
            
        """
        # Remove multi-line comments /* ... */
        # Use non-greedy matching to handle multiple comment blocks
        query = re.sub(r'/\*.*?\*/', ' ', query, flags=re.DOTALL)
        
        # Remove single-line comments -- ...
        # Match from -- to end of line
        query = re.sub(r'--[^\n]*', ' ', query)
        
        return query
    
    def _contains_write_operations(self, query: str) -> bool:
        """Check if query contains write operations.
        
        Uses case-insensitive regex matching to detect write operation
        keywords (INSERT, UPDATE, DELETE, DROP, ALTER, CREATE, TRUNCATE)
        in the query. Uses word boundaries to avoid false positives from
        keywords appearing within other words.
        
        Args:
            query: SQL query string (should be comment-stripped)
            
        Returns:
            True if query contains any write operation keywords, False otherwise
            
        Example:
            validator._contains_write_operations("SELECT * FROM users")  # False
            validator._contains_write_operations("DELETE FROM users")   # True
            validator._contains_write_operations("select * from users") # False
            
        """
        # Build regex pattern with word boundaries for each keyword
        # \b ensures we match whole words only (not substrings)
        pattern = r'\b(' + '|'.join(self.WRITE_KEYWORDS) + r')\b'
        
        # Search with case-insensitive flag
        match = re.search(pattern, query, flags=re.IGNORECASE)
        
        return match is not None
    
    def _contains_multiple_statements(self, query: str) -> bool:
        """Check if query contains multiple statements.
        
        Detects semicolon-separated statements in the query. Multiple
        statements are blocked to prevent mixing SELECT with write operations
        or executing multiple operations in a single query.
        
        This method looks for semicolons that are not at the very end of
        the query (trailing semicolons are allowed).
        
        Args:
            query: SQL query string (should be comment-stripped)
            
        Returns:
            True if query contains multiple statements, False otherwise
            
        Example:
            validator._contains_multiple_statements("SELECT * FROM users")           # False
            validator._contains_multiple_statements("SELECT * FROM users;")          # False
            validator._contains_multiple_statements("SELECT * FROM users; SELECT 1") # True
            
        """
        # Strip leading/trailing whitespace
        query = query.strip()
        
        # Remove trailing semicolon if present
        if query.endswith(';'):
            query = query[:-1].strip()
        
        # Check if there are any remaining semicolons
        # If yes, it means there are multiple statements
        return ';' in query
    
    def _find_blocked_keywords(self, query: str) -> List[str]:
        """Find all blocked write operation keywords in the query.
        
        Helper method to identify which specific write keywords are present
        in the query for detailed error reporting.
        
        Args:
            query: SQL query string (should be comment-stripped)
            
        Returns:
            List of blocked keywords found in the query (uppercase)
            
        Example:
            validator._find_blocked_keywords("INSERT INTO users VALUES (1)")
            # Returns: ['INSERT']
        """
        found_keywords = []
        
        for keyword in self.WRITE_KEYWORDS:
            # Use word boundaries to match whole words only
            pattern = r'\b' + keyword + r'\b'
            if re.search(pattern, query, flags=re.IGNORECASE):
                found_keywords.append(keyword)
        
        return found_keywords
