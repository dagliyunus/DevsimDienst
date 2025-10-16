"""
Configuration Management Module

This module handles all application configuration settings including database connections,
security parameters, external service API keys, and server settings. It provides a centralized
way to manage environment-specific configurations and validates required settings.

The Config class uses environment variables with sensible defaults for development,
but requires proper environment variable setup for production deployment.
"""

import os
from typing import List

class Config:
    """
    Application Configuration Class
    
    Centralizes all configuration settings for the DevSimDienst application.
    Uses environment variables for flexibility across different deployment environments.
    Provides validation to ensure required settings are properly configured.
    """
    
    # Database Configuration
    # PostgreSQL connection string - format: postgresql://user:password@host:port/database
    # Falls back to a default local development database if not specified
    DATABASE_URL: str = os.getenv("DATABASE_URL", "postgresql://username:password@localhost:5432/devsimdienst")
    
    # Security Configuration
    # JWT token settings for user authentication and session management
    SECRET_KEY: str = os.getenv("SECRET_KEY", "your-secret-key-here")  # Used for JWT token signing
    ALGORITHM: str = os.getenv("ALGORITHM", "HS256")  # JWT signing algorithm (HMAC with SHA-256)
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))  # Token lifetime in minutes
    
    # External AI Services Configuration
    # API key for Together AI service - used for AI-powered features like code generation
    TOGETHER_API_KEY: str = os.getenv("TOGETHER_API_KEY", "")
    
    # Email Service Configuration
    # Resend API key for sending transactional emails (notifications, password resets, etc.)
    RESEND_API_KEY: str = os.getenv("RESEND_API_KEY", "")
    
    # Server Configuration
    # Network interface and port settings for the FastAPI application
    HOST: str = os.getenv("HOST", "0.0.0.0")  # Bind to all available network interfaces
    PORT: int = int(os.getenv("PORT", "8000"))  # Default port for the application
    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"  # Enable debug mode for development
    
    # CORS (Cross-Origin Resource Sharing) Configuration
    # List of allowed origins for frontend applications to communicate with the API
    # Comma-separated list of URLs that can access the backend
    ALLOWED_ORIGINS: List[str] = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,http://localhost:5173,http://localhost:8080").split(",")
    
    # File Upload Configuration
    # Maximum file size limit in bytes (10MB default) to prevent abuse
    MAX_FILE_SIZE: int = int(os.getenv("MAX_FILE_SIZE", "10485760"))  # 10MB in bytes
    UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", "./uploads")  # Directory for storing uploaded files
    
    # WebSocket Configuration
    # WebSocket URL for real-time communication features like chat and notifications
    WS_URL: str = os.getenv("WS_URL", "ws://localhost:8000")
    
    @classmethod
    def validate(cls) -> None:
        """
        Validates that all required configuration variables are properly set.
        
        This method checks for critical configuration values that must be present
        for the application to function correctly. It raises descriptive errors
        if any required settings are missing or improperly configured.
        
        Raises:
            ValueError: If required environment variables are missing or SECRET_KEY is default
        """
        # List of environment variables that are absolutely required for the application
        required_vars = ["DATABASE_URL", "SECRET_KEY"]
        
        # Check which required variables are missing or empty
        missing_vars = [var for var in required_vars if not getattr(cls, var)]
        
        # Raise error if any required variables are missing
        if missing_vars:
            raise ValueError(f"Missing required environment variables: {', '.join(missing_vars)}")
        
        # Additional security check - ensure SECRET_KEY is not the default placeholder
        if cls.SECRET_KEY == "your-secret-key-here":
            raise ValueError("SECRET_KEY must be set to a secure value")

# Global configuration instance
# This instance is imported throughout the application to access configuration settings
config = Config()
