"""Schema describer tool for PostgreSQL MCP Server.

This module implements the schema describer tool that retrieves schema
information for all tables in the database.
"""

import time
from typing import TYPE_CHECKING

from tools.models import (
    ColumnInfo,
    SchemaDescription,
    TableSchema,
)

if TYPE_CHECKING:
    from database.connection_manager import DatabaseConnectionManager
    from log_utils.logger import Logger


class SchemaDescriberTool:
    """Tool for retrieving schema information for all database tables.
    
    This tool queries PostgreSQL system catalogs (information_schema) to
    retrieve comprehensive schema information for all tables in the database.
    For each table, it retrieves column definitions, data types, constraints,
    and table metadata.
    
    Attributes:
        db_manager: Database connection manager for executing queries
        logger: Logger for recording schema retrieval operations
        
    """
    
    def __init__(
        self,
        db_manager: "DatabaseConnectionManager",
        logger: "Logger"
    ):
        """Initialize schema describer with database manager and logger.
        
        Args:
            db_manager: Database connection manager instance
            logger: Logger instance for operation logging
        """
        self.db_manager = db_manager
        self.logger = logger
    
    def _build_schema_query(self) -> str:
        """Build SQL query to retrieve schema information.
        
        Constructs a SQL query that joins information_schema.tables and
        information_schema.columns to retrieve comprehensive schema information
        for all tables. The query includes column metadata such as data types,
        nullability, defaults, and type-specific attributes.
        
        Returns:
            SQL query string for retrieving schema information
            
        """
        return """
            SELECT 
                t.table_schema,
                t.table_name,
                t.table_type,
                c.column_name,
                c.data_type,
                c.is_nullable,
                c.column_default,
                c.character_maximum_length,
                c.numeric_precision,
                c.numeric_scale,
                c.ordinal_position
            FROM information_schema.tables t
            LEFT JOIN information_schema.columns c 
                ON t.table_schema = c.table_schema 
                AND t.table_name = c.table_name
            WHERE t.table_schema NOT IN ('pg_catalog', 'information_schema')
            ORDER BY t.table_schema, t.table_name, c.ordinal_position
        """
    
    async def execute(self) -> SchemaDescription:
        """Retrieve schema information for all tables.
        
        Executes the schema query to retrieve information about all tables
        and their columns. Groups the results by table and constructs
        TableSchema objects with column information. Also retrieves constraint
        information for each table.
        
        Returns:
            SchemaDescription containing all table schemas and metadata
            
        """
        start_time = time.perf_counter()
        
        try:
            # Execute schema query
            schema_query = self._build_schema_query()
            rows = await self.db_manager.execute_query(schema_query)
            
            # Build constraint query
            constraint_query = """
                SELECT 
                    tc.table_schema,
                    tc.table_name,
                    tc.constraint_name,
                    tc.constraint_type
                FROM information_schema.table_constraints tc
                WHERE tc.table_schema NOT IN ('pg_catalog', 'information_schema')
                ORDER BY tc.table_schema, tc.table_name
            """
            constraint_rows = await self.db_manager.execute_query(constraint_query)
            
            # Group constraints by table
            constraints_by_table = {}
            for row in constraint_rows:
                table_key = (row['table_schema'], row['table_name'])
                if table_key not in constraints_by_table:
                    constraints_by_table[table_key] = []
                constraint_str = f"{row['constraint_type']}: {row['constraint_name']}"
                constraints_by_table[table_key].append(constraint_str)
            
            # Group rows by table
            tables_dict = {}
            for row in rows:
                table_key = (row['table_schema'], row['table_name'])
                
                if table_key not in tables_dict:
                    tables_dict[table_key] = {
                        'schema_name': row['table_schema'],
                        'table_name': row['table_name'],
                        'table_type': row['table_type'],
                        'columns': []
                    }
                
                # Add column info if column_name is present (tables have columns)
                if row['column_name']:
                    column_info = ColumnInfo(
                        column_name=row['column_name'],
                        data_type=row['data_type'],
                        is_nullable=(row['is_nullable'] == 'YES'),
                        column_default=row['column_default'],
                        character_maximum_length=row['character_maximum_length'],
                        numeric_precision=row['numeric_precision'],
                        numeric_scale=row['numeric_scale']
                    )
                    tables_dict[table_key]['columns'].append(column_info)
            
            # Build TableSchema objects
            tables = []
            for table_key, table_data in tables_dict.items():
                constraints = constraints_by_table.get(table_key, [])
                table_schema = TableSchema(
                    table_name=table_data['table_name'],
                    schema_name=table_data['schema_name'],
                    columns=table_data['columns'],
                    constraints=constraints,
                    table_type=table_data['table_type']
                )
                tables.append(table_schema)
            
            # Calculate execution time
            end_time = time.perf_counter()
            duration_ms = (end_time - start_time) * 1000
            
            # Create result
            result = SchemaDescription(
                tables=tables,
                table_count=len(tables)
            )
            
            # Log successful operation
            self.logger.log_operation(
                operation="schema_describe",
                duration_ms=duration_ms,
                success=True,
                table_count=result.table_count
            )
            
            return result
            
        except Exception as e:
            # Calculate execution time
            end_time = time.perf_counter()
            duration_ms = (end_time - start_time) * 1000
            
            # Log failure
            self.logger.error(
                "Schema retrieval failed",
                error=e,
                duration_ms=duration_ms
            )
            
            # Re-raise the exception to be handled by caller
            raise
