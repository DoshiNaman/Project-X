"""Configuration manager for loading and validating server configuration.

This module provides the ConfigManager class which handles loading configuration
from environment variables and .env files, and validating that all required
parameters are present.
"""

import os
from typing import Optional
from dotenv import load_dotenv
from .models import ServerConfig


class ConfigManager:
    """Manages loading and validation of server configuration.
    
    This class provides static methods to load configuration from environment
    variables (with .env file support) and validate that all required parameters
    are present before server initialization.
    
    """
    
    @staticmethod
    def load_from_env() -> ServerConfig:
        """Load configuration from environment variables.
        
        This method loads environment variables from a .env file (if present)
        and then reads the database connection parameters and server settings
        from the environment.
        
        The method looks for .env files in the following order:
        1. Current directory
        2. Parent directory
        
        Environment variables expected:
            - POSTGRES_HOST: Database host address
            - POSTGRES_PORT: Database port (default: 5432)
            - POSTGRES_DB: Database name
            - POSTGRES_USER: Database username
            - POSTGRES_PASSWORD: Database password (can be empty)
            - POSTGRES_SSL_MODE: SSL mode (default: 'prefer')
            - OPERATION_TIMEOUT: Operation timeout in seconds (default: 30)
            - LOG_FILE_PATH: Log file path (default: 'postgres_mcp.log')
        
        Returns:
            ServerConfig: Configuration object populated from environment variables
            
        Raises:
            ValueError: If required environment variables are missing (via validate())
            
        """
        # Load .env file if present (searches current and parent directories)
        load_dotenv()
        
        # Read configuration from environment variables with defaults where applicable
        # Use None as default for password to distinguish between unset and empty
        password = os.getenv("POSTGRES_PASSWORD")
        if password is None:
            password = ""
        
        config = ServerConfig(
            db_host=os.getenv("POSTGRES_HOST", ""),
            db_port=int(os.getenv("POSTGRES_PORT", "5432")),
            db_name=os.getenv("POSTGRES_DB", ""),
            db_user=os.getenv("POSTGRES_USER", ""),
            db_password=password,
            db_ssl_mode=os.getenv("POSTGRES_SSL_MODE", "prefer"),
            operation_timeout=int(os.getenv("OPERATION_TIMEOUT", "30")),
            log_file_path=os.getenv("LOG_FILE_PATH", "postgres_mcp.log")
        )
        
        return config
    
    @staticmethod
    def validate(config: ServerConfig) -> None:
        """Validate that required configuration parameters are present.
        
        This method checks that all required configuration parameters have
        non-empty values. If any required parameter is missing, it raises
        a ValueError with a descriptive message indicating which parameters
        are missing.
        
        Required parameters:
            - db_host: Database host address
            - db_name: Database name
            - db_user: Database username
            - db_password: Database password (can be empty string, but must be set)
        
        Args:
            config: ServerConfig object to validate
            
        Raises:
            ValueError: If any required parameter is missing or empty,
                       with a message listing all missing parameters
                       
        """
        missing_params = []
        
        # Check each required parameter (password can be empty but must be set)
        if not config.db_host:
            missing_params.append("POSTGRES_HOST")
        if not config.db_name:
            missing_params.append("POSTGRES_DB")
        if not config.db_user:
            missing_params.append("POSTGRES_USER")
        if config.db_password is None:
            missing_params.append("POSTGRES_PASSWORD")
        
        # If any parameters are missing, raise ValueError with descriptive message
        if missing_params:
            missing_list = ", ".join(missing_params)
            raise ValueError(
                f"Missing required configuration parameters: {missing_list}. "
                f"Please set these environment variables or add them to your .env file."
            )
