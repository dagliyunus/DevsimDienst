"""
Pytest configuration and fixtures for DevSimDienst backend tests.

This module provides test fixtures, database setup, and configuration
for running comprehensive tests across all backend components.
"""

import pytest
import os
import tempfile
from typing import Generator, Dict, Any

# Load environment variables from .env file before importing the app
from dotenv import load_dotenv
load_dotenv()

# Override DATABASE_URL for testing
os.environ["DATABASE_URL"] = "postgresql://postgres:Sql2394!@localhost:5432/devsimdienst_test"

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool

# Import the FastAPI app and database components
from app.main import app
from app.core.database import Base, get_db
from app.models import *  # Import all models

# Test database configuration
TEST_DATABASE_URL = "postgresql://postgres:Sql2394!@localhost:5432/devsimdienst_test"

@pytest.fixture(scope="session")
def test_engine():
    """Create a test database engine."""
    engine = create_engine(
        TEST_DATABASE_URL,
        poolclass=StaticPool
    )
    return engine

@pytest.fixture(scope="session")
def test_session_factory(test_engine):
    """Create a test session factory."""
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    return TestingSessionLocal

@pytest.fixture(scope="function")
def db_session(test_engine, test_session_factory) -> Generator[Session, None, None]:
    """Create a fresh database session for each test."""
    # Create all tables
    Base.metadata.create_all(bind=test_engine)
    
    # Create a new session
    session = test_session_factory()
    
    try:
        yield session
    finally:
        session.close()
        # Drop all tables after test
        Base.metadata.drop_all(bind=test_engine)

@pytest.fixture(scope="function")
def client(db_session) -> Generator[TestClient, None, None]:
    """Create a test client with database dependency override."""
    
    def override_get_db():
        try:
            yield db_session
        finally:
            pass
    
    # Override the database dependency
    app.dependency_overrides[get_db] = override_get_db
    
    with TestClient(app) as test_client:
        yield test_client
    
    # Clear the override
    app.dependency_overrides.clear()

@pytest.fixture
def sample_user_data() -> Dict[str, Any]:
    """Sample user data for testing."""
    return {
        "email": "test@example.com",
        "password": "testpassword123",
        "first_name": "Test",
        "last_name": "User",
        "is_active": True
    }

@pytest.fixture
def sample_project_data() -> Dict[str, Any]:
    """Sample project data for testing."""
    return {
        "name": "Test Project",
        "description": "A test project for testing purposes",
        "status": "active"
    }

@pytest.fixture
def sample_task_data() -> Dict[str, Any]:
    """Sample task data for testing."""
    return {
        "title": "Test Task",
        "description": "A test task for testing purposes",
        "status": "pending",
        "priority": "medium"
    }

@pytest.fixture
def auth_headers() -> Dict[str, str]:
    """Authentication headers for protected endpoints."""
    return {
        "Authorization": "Bearer test_token"
    }
