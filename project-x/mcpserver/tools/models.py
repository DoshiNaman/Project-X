"""Data models for health checker tool.

This module defines the data structures used by the health checker tool
to represent health check results and related information.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional


@dataclass
class HealthCheckResult:
    """Result of database health check.
    
    This dataclass encapsulates the outcome of checking database connection
    health. It includes connection status, database information, timing metrics,
    and error details if the health check failed.
    
    Attributes:
        is_healthy: True if the database connection is active and responsive
        database_name: Name of the connected database (None if connection failed)
        server_version: PostgreSQL server version string (None if connection failed)
        connection_count: Number of active connections in the pool (None if not available)
        error_message: Human-readable description of health check failure (None if healthy)
        timestamp: When the health check was performed
        response_time_ms: Time taken to complete the health check in milliseconds
        
    """
    is_healthy: bool
    database_name: Optional[str] = None
    server_version: Optional[str] = None
    connection_count: Optional[int] = None
    error_message: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.now)
    response_time_ms: float = 0.0


@dataclass
class ColumnInfo:
    """Information about a database column.
    
    This dataclass represents detailed metadata about a single column in a
    database table, including its name, data type, nullability constraints,
    default values, and type-specific attributes like length and precision.
    
    Attributes:
        column_name: Name of the column
        data_type: PostgreSQL data type (e.g., 'integer', 'varchar', 'timestamp')
        is_nullable: True if the column accepts NULL values
        column_default: Default value expression for the column (None if no default)
        character_maximum_length: Maximum length for character types (None for non-character types)
        numeric_precision: Precision for numeric types (None for non-numeric types)
        numeric_scale: Scale for numeric types (None for non-numeric types)
        
    """
    column_name: str
    data_type: str
    is_nullable: bool
    column_default: Optional[str] = None
    character_maximum_length: Optional[int] = None
    numeric_precision: Optional[int] = None
    numeric_scale: Optional[int] = None


@dataclass
class TableSchema:
    """Schema information for a database table.
    
    This dataclass represents the complete schema definition of a single table,
    including its columns, constraints, and table type. It provides a structured
    view of the table's structure suitable for introspection and documentation.
    
    Attributes:
        table_name: Name of the table
        schema_name: Name of the schema containing the table (e.g., 'public')
        columns: List of column definitions for the table
        constraints: List of constraint definitions (e.g., primary keys, foreign keys)
        table_type: Type of table ('BASE TABLE', 'VIEW', etc.)
        
    """
    table_name: str
    schema_name: str
    columns: list['ColumnInfo']
    constraints: list[str]
    table_type: str


@dataclass
class SchemaDescription:
    """Complete schema description for all tables in the database.
    
    This dataclass encapsulates the schema information for all tables retrieved
    from the database. It includes the full list of table schemas, a count of
    tables, and a timestamp indicating when the schema was retrieved.
    
    Attributes:
        tables: List of table schema definitions
        table_count: Total number of tables in the schema
        timestamp: When the schema information was retrieved
        
    """
    tables: list[TableSchema]
    table_count: int
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class IndexInfo:
    """Information about a table index.
    
    This dataclass represents metadata about a database index, including
    the index name, columns it covers, uniqueness constraints, and whether
    it serves as the primary key.
    
    Attributes:
        index_name: Name of the index
        columns: List of column names included in the index
        is_unique: True if the index enforces uniqueness
        is_primary: True if this is the primary key index
        index_type: Type of index (e.g., 'btree', 'hash', 'gin', 'gist')
        
    """
    index_name: str
    columns: list[str]
    is_unique: bool
    is_primary: bool
    index_type: str


@dataclass
class ForeignKeyInfo:
    """Information about a foreign key relationship.
    
    This dataclass represents a foreign key constraint, including the
    constraint name, the column in the current table, and the referenced
    table and column in the target schema.
    
    Attributes:
        constraint_name: Name of the foreign key constraint
        column_name: Name of the column in the current table
        referenced_table: Name of the referenced table
        referenced_column: Name of the referenced column
        referenced_schema: Schema containing the referenced table
        
    """
    constraint_name: str
    column_name: str
    referenced_table: str
    referenced_column: str
    referenced_schema: str


@dataclass
class TableInspectionResult:
    """Detailed schema information for a specific table.
    
    This dataclass encapsulates comprehensive inspection results for a single
    table, including columns, indexes, foreign keys, constraints, and existence
    status. If the table doesn't exist or an error occurs, the error_message
    field provides diagnostic information.
    
    Attributes:
        table_name: Name of the inspected table
        schema_name: Schema containing the table
        columns: List of column definitions
        indexes: List of index definitions
        foreign_keys: List of foreign key relationships
        constraints: List of constraint definitions
        exists: True if the table exists in the database
        error_message: Error description if inspection failed (None if successful)
        
    """
    table_name: str
    schema_name: str
    columns: list[ColumnInfo]
    indexes: list[IndexInfo]
    foreign_keys: list[ForeignKeyInfo]
    constraints: list[str]
    exists: bool
    error_message: Optional[str] = None


@dataclass
class QueryExecutionResult:
    """Result of query execution.
    
    This dataclass encapsulates the outcome of executing a SQL query,
    including the result set, timing information, and error details if
    the execution failed. It provides a structured format for returning
    query results to clients.
    
    Attributes:
        success: True if the query executed successfully, False if it failed
        rows: List of result rows as dictionaries mapping column names to values
        column_names: List of column names in the result set
        row_count: Number of rows returned by the query
        execution_time_ms: Time taken to execute the query in milliseconds
        error_message: Human-readable description of execution failure (None if successful)
        query_hash: Hash of the query for logging purposes (not full query text)
        
    """
    success: bool
    rows: list[dict[str, Any]]
    column_names: list[str]
    row_count: int
    execution_time_ms: float
    error_message: Optional[str] = None
    query_hash: str = ""
