"""
Database Configuration and Connection Management

This module sets up the database connection using SQLAlchemy ORM and provides
the necessary components for database operations throughout the application.
It includes the database engine, session factory, and dependency injection
for FastAPI endpoints.

The module also ensures that Alembic migrations can properly detect all models
by importing them at the module level.
"""

# Load environment variables from .env file for database configuration
from dotenv import load_dotenv
load_dotenv()

import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# Get database connection string from environment variables
# This should be a PostgreSQL connection URL in the format:
# postgresql://username:password@host:port/database_name
DATABASE_URL = os.getenv("DATABASE_URL")

# Create the declarative base class for all SQLAlchemy models
# This base class provides the foundation for defining database tables as Python classes
Base = declarative_base()

# Create the database engine - this manages the connection pool and database connections
# The 'future=True' flag enables SQLAlchemy 2.0 style features and prepares for future upgrades
engine = create_engine(DATABASE_URL, future=True)

# Create a session factory - this is used to create individual database sessions
# autocommit=False: Changes are not automatically committed (we control when to commit)
# autoflush=False: Changes are not automatically flushed to the database
# bind=engine: Associates this session factory with our database engine
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Database dependency for FastAPI
# This function is used as a dependency in FastAPI endpoints to provide database sessions
# It follows the dependency injection pattern and ensures proper session cleanup
def get_db():
    """
    Database session dependency for FastAPI endpoints.
    
    This function creates a new database session for each request and ensures
    it's properly closed when the request completes, even if an error occurs.
    
    Yields:
        Session: A SQLAlchemy database session for the current request
        
    Note:
        This function is used as a dependency in FastAPI route decorators
        to automatically inject database sessions into endpoint functions.
    """
    # Create a new database session for this request
    db = SessionLocal()
    try:
        # Yield the session to the endpoint function
        yield db
    finally:
        # Always close the session when the request is complete
        # This ensures proper cleanup and prevents connection leaks
        db.close()

# Note: Models are imported in main.py to avoid circular imports
# Alembic will still detect models when the application starts