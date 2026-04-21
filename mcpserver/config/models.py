"""Configuration data models for PostgreSQL MCP Server.

This module defines the data models used for server configuration,
including database connection parameters and operational settings.
"""

from dataclasses import dataclass


@dataclass
class ServerConfig:
    """Server configuration loaded from environment variables.
    
    This dataclass holds all database connection parameters and server
    settings required to initialize and operate the PostgreSQL MCP server.
    
    Attributes:
        db_host: Database host address (e.g., 'localhost', '192.168.1.100')
        db_port: Database port number (typically 5432 for PostgreSQL)
        db_name: Name of the database to connect to
        db_user: Database username for authentication
        db_password: Database password for authentication (not logged)
        db_ssl_mode: SSL connection mode - one of: 'disable', 'allow', 'prefer', 'require'
        operation_timeout: Timeout for database operations in seconds
        log_file_path: Path to the log file for persistent logging
    
    """
    
    db_host: str
    db_port: int
    db_name: str
    db_user: str
    db_password: str
    db_ssl_mode: str = "prefer"
    operation_timeout: int = 30
    log_file_path: str = "postgres_mcp.log"
