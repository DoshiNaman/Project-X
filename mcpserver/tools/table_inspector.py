"""Table inspector tool for PostgreSQL MCP Server.

This module implements the table inspector tool that retrieves detailed
schema information for a specific table, including columns, indexes,
foreign keys, and constraints.
"""

import time
from typing import TYPE_CHECKING

from tools.models import (
    ColumnInfo,
    ForeignKeyInfo,
    IndexInfo,
    TableInspectionResult,
)

if TYPE_CHECKING:
    from database.connection_manager import DatabaseConnectionManager
    from log_utils.logger import Logger


class TableInspectorTool:
    """Tool for retrieving detailed schema information for a specific table.
    
    This tool queries PostgreSQL system catalogs to retrieve comprehensive
    information about a single table, including column definitions, indexes,
    foreign key relationships, and constraints. It supports both qualified
    (schema.table) and unqualified table name formats.
    
    Attributes:
        db_manager: Database connection manager for executing queries
        logger: Logger for recording table inspection operations
        
    """
    
    def __init__(
        self,
        db_manager: "DatabaseConnectionManager",
        logger: "Logger"
    ):
        """Initialize table inspector with database manager and logger.
        
        Args:
            db_manager: Database connection manager instance
            logger: Logger instance for operation logging
        """
        self.db_manager = db_manager
        self.logger = logger
    
    def _parse_table_name(self, table_name: str) -> tuple[str, str]:
        """Parse qualified table name into schema and table components.
        
        Handles both qualified (schema.table) and unqualified (table) formats.
        For unqualified names, defaults to 'public' schema.
        
        Args:
            table_name: Table name in qualified or unqualified format
            
        Returns:
            Tuple of (schema_name, table_name)
            
        """
        if '.' in table_name:
            parts = table_name.split('.', 1)
            return parts[0], parts[1]
        else:
            return 'public', table_name
    
    def _build_inspection_queries(self, schema: str, table: str) -> dict[str, str]:
        """Build SQL queries for table inspection.
        
        Constructs queries to retrieve columns, indexes, and foreign keys
        for the specified table from PostgreSQL system catalogs.
        
        Args:
            schema: Schema name
            table: Table name
            
        Returns:
            Dictionary mapping query names to SQL query strings
            
        """
        queries = {
            'columns': """
                SELECT 
                    column_name,
                    data_type,
                    is_nullable,
                    column_default,
                    character_maximum_length,
                    numeric_precision,
                    numeric_scale,
                    ordinal_position
                FROM information_schema.columns
                WHERE table_schema = $1 AND table_name = $2
                ORDER BY ordinal_position
            """,
            'indexes': """
                SELECT
                    i.indexname AS index_name,
                    i.indexdef AS index_definition,
                    ix.indisunique AS is_unique,
                    ix.indisprimary AS is_primary,
                    am.amname AS index_type,
                    ARRAY(
                        SELECT a.attname
                        FROM pg_attribute a
                        WHERE a.attrelid = ix.indrelid
                        AND a.attnum = ANY(ix.indkey)
                        ORDER BY a.attnum
                    ) AS columns
                FROM pg_indexes i
                JOIN pg_class c ON c.relname = i.tablename
                JOIN pg_namespace n ON n.nspname = i.schemaname AND n.oid = c.relnamespace
                JOIN pg_index ix ON ix.indexrelid = (
                    SELECT oid FROM pg_class WHERE relname = i.indexname 
                    AND relnamespace = n.oid
                )
                JOIN pg_am am ON am.oid = (
                    SELECT relam FROM pg_class WHERE oid = ix.indexrelid
                )
                WHERE i.schemaname = $1 AND i.tablename = $2
            """,
            'foreign_keys': """
                SELECT
                    tc.constraint_name,
                    kcu.column_name,
                    ccu.table_name AS referenced_table,
                    ccu.column_name AS referenced_column,
                    ccu.table_schema AS referenced_schema
                FROM information_schema.table_constraints tc
                JOIN information_schema.key_column_usage kcu
                    ON tc.constraint_name = kcu.constraint_name
                    AND tc.table_schema = kcu.table_schema
                JOIN information_schema.constraint_column_usage ccu
                    ON ccu.constraint_name = tc.constraint_name
                    AND ccu.table_schema = tc.table_schema
                WHERE tc.constraint_type = 'FOREIGN KEY'
                    AND tc.table_schema = $1
                    AND tc.table_name = $2
            """,
            'constraints': """
                SELECT
                    constraint_name,
                    constraint_type
                FROM information_schema.table_constraints
                WHERE table_schema = $1 AND table_name = $2
            """,
            'table_exists': """
                SELECT EXISTS (
                    SELECT 1
                    FROM information_schema.tables
                    WHERE table_schema = $1 AND table_name = $2
                )
            """
        }
        return queries
    
    async def execute(self, table_name: str) -> TableInspectionResult:
        """Retrieve detailed schema information for specified table.
        
        Parses the table name, checks if the table exists, and retrieves
        comprehensive schema information including columns, indexes, foreign
        keys, and constraints. Handles non-existent tables gracefully.
        
        Args:
            table_name: Table name in qualified (schema.table) or unqualified format
            
        Returns:
            TableInspectionResult with detailed table information or error details
            
        """
        start_time = time.perf_counter()
        
        try:
            # Parse table name
            schema, table = self._parse_table_name(table_name)
            
            # Build queries
            queries = self._build_inspection_queries(schema, table)
            
            # Check if table exists
            exists_result = await self.db_manager.execute_query(
                queries['table_exists'],
                (schema, table)
            )
            table_exists = exists_result[0]['exists'] if exists_result else False
            
            if not table_exists:
                # Table doesn't exist
                end_time = time.perf_counter()
                duration_ms = (end_time - start_time) * 1000
                
                error_msg = f"Table '{schema}.{table}' does not exist"
                
                result = TableInspectionResult(
                    table_name=table,
                    schema_name=schema,
                    columns=[],
                    indexes=[],
                    foreign_keys=[],
                    constraints=[],
                    exists=False,
                    error_message=error_msg
                )
                
                self.logger.log_operation(
                    operation="table_inspect",
                    duration_ms=duration_ms,
                    success=False,
                    table_name=table_name,
                    error=error_msg
                )
                
                return result
            
            # Retrieve columns
            column_rows = await self.db_manager.execute_query(
                queries['columns'],
                (schema, table)
            )
            columns = [
                ColumnInfo(
                    column_name=row['column_name'],
                    data_type=row['data_type'],
                    is_nullable=(row['is_nullable'] == 'YES'),
                    column_default=row['column_default'],
                    character_maximum_length=row['character_maximum_length'],
                    numeric_precision=row['numeric_precision'],
                    numeric_scale=row['numeric_scale']
                )
                for row in column_rows
            ]
            
            # Retrieve indexes
            index_rows = await self.db_manager.execute_query(
                queries['indexes'],
                (schema, table)
            )
            indexes = [
                IndexInfo(
                    index_name=row['index_name'],
                    columns=row['columns'],
                    is_unique=row['is_unique'],
                    is_primary=row['is_primary'],
                    index_type=row['index_type']
                )
                for row in index_rows
            ]
            
            # Retrieve foreign keys
            fk_rows = await self.db_manager.execute_query(
                queries['foreign_keys'],
                (schema, table)
            )
            foreign_keys = [
                ForeignKeyInfo(
                    constraint_name=row['constraint_name'],
                    column_name=row['column_name'],
                    referenced_table=row['referenced_table'],
                    referenced_column=row['referenced_column'],
                    referenced_schema=row['referenced_schema']
                )
                for row in fk_rows
            ]
            
            # Retrieve constraints
            constraint_rows = await self.db_manager.execute_query(
                queries['constraints'],
                (schema, table)
            )
            constraints = [
                f"{row['constraint_type']}: {row['constraint_name']}"
                for row in constraint_rows
            ]
            
            # Calculate execution time
            end_time = time.perf_counter()
            duration_ms = (end_time - start_time) * 1000
            
            # Create result
            result = TableInspectionResult(
                table_name=table,
                schema_name=schema,
                columns=columns,
                indexes=indexes,
                foreign_keys=foreign_keys,
                constraints=constraints,
                exists=True
            )
            
            # Log successful operation
            self.logger.log_operation(
                operation="table_inspect",
                duration_ms=duration_ms,
                success=True,
                table_name=table_name,
                column_count=len(columns),
                index_count=len(indexes),
                foreign_key_count=len(foreign_keys)
            )
            
            return result
            
        except Exception as e:
            # Calculate execution time
            end_time = time.perf_counter()
            duration_ms = (end_time - start_time) * 1000
            
            # Log failure
            self.logger.error(
                "Table inspection failed",
                error=e,
                duration_ms=duration_ms,
                table_name=table_name
            )
            
            # Return error result
            schema, table = self._parse_table_name(table_name)
            return TableInspectionResult(
                table_name=table,
                schema_name=schema,
                columns=[],
                indexes=[],
                foreign_keys=[],
                constraints=[],
                exists=False,
                error_message=f"Table inspection failed: {str(e)}"
            )
