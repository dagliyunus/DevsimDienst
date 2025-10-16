"""
Tests for API endpoints.

This module contains comprehensive tests for all API endpoints
to ensure they work correctly and handle various scenarios.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
import json

from app.main import app
from app.models import User, Project, Task, ProjectStatus, TaskStatus, Priority
from app.schemas import UserCreate, ProjectCreate, TaskCreate


class TestAuthEndpoints:
    """Tests for authentication endpoints."""
    
    def test_register_user_success(self, client: TestClient, db_session: Session):
        """Test successful user registration."""
        user_data = {
            "email": "test@example.com",
            "password": "testpassword123",
            "name": "Test User"
        }
        
        response = client.post("/register", json=user_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "test@example.com"
        assert data["name"] == "Test User"
        assert "password" not in data
    
    def test_register_user_duplicate_email(self, client: TestClient, db_session: Session):
        """Test user registration with duplicate email."""
        user_data = {
            "email": "test@example.com",
            "password": "testpassword123",
            "name": "Test User"
        }
        
        # Register first user
        response1 = client.post("/register", json=user_data)
        assert response1.status_code == 200
        
        # Try to register second user with same email
        response2 = client.post("/register", json=user_data)
        assert response2.status_code == 400
        assert "Email already registered" in response2.json()["detail"]
    
    def test_register_user_invalid_email(self, client: TestClient, db_session: Session):
        """Test user registration with invalid email."""
        user_data = {
            "email": "invalid-email",
            "password": "testpassword123",
            "name": "Test User"
        }
        
        response = client.post("/register", json=user_data)
        assert response.status_code == 422
    
    def test_login_success(self, client: TestClient, db_session: Session):
        """Test successful user login."""
        # First register a user
        user_data = {
            "email": "test@example.com",
            "password": "testpassword123",
            "name": "Test User"
        }
        client.post("/register", json=user_data)
        
        # Then login
        login_data = {
            "username": "test@example.com",
            "password": "testpassword123"
        }
        
        response = client.post("/login", data=login_data)
        
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
    
    def test_login_wrong_password(self, client: TestClient, db_session: Session):
        """Test login with wrong password."""
        # First register a user
        user_data = {
            "email": "test@example.com",
            "password": "testpassword123",
            "name": "Test User"
        }
        client.post("/register", json=user_data)
        
        # Then login with wrong password
        login_data = {
            "username": "test@example.com",
            "password": "wrongpassword"
        }
        
        response = client.post("/login", data=login_data)
        
        assert response.status_code == 401
        assert "Incorrect email or password" in response.json()["detail"]
    
    def test_login_user_not_found(self, client: TestClient, db_session: Session):
        """Test login with non-existent user."""
        login_data = {
            "username": "nonexistent@example.com",
            "password": "testpassword123"
        }
        
        response = client.post("/login", data=login_data)
        
        assert response.status_code == 401
        assert "Incorrect email or password" in response.json()["detail"]


class TestProjectEndpoints:
    """Tests for project endpoints."""
    
    def test_create_project_success(self, client: TestClient, db_session: Session):
        """Test successful project creation."""
        # First register and login a user
        user_data = {
            "email": "test@example.com",
            "password": "testpassword123",
            "name": "Test User"
        }
        register_response = client.post("/register", json=user_data)
        
        login_data = {
            "username": "test@example.com",
            "password": "testpassword123"
        }
        login_response = client.post("/login", data=login_data)
        token = login_response.json()["access_token"]
        
        # Create project
        project_data = {
            "name": "Test Project",
            "description": "A test project",
            "status": "active"
        }
        
        headers = {"Authorization": f"Bearer {token}"}
        response = client.post("/projects", json=project_data, headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Test Project"
        assert data["description"] == "A test project"
        assert data["status"] == "active"
    
    def test_create_project_unauthorized(self, client: TestClient, db_session: Session):
        """Test project creation without authentication."""
        project_data = {
            "name": "Test Project",
            "description": "A test project",
            "status": "active"
        }
        
        response = client.post("/projects", json=project_data)
        
        assert response.status_code == 401
    
    def test_get_projects_success(self, client: TestClient, db_session: Session):
        """Test getting user's projects."""
        # First register and login a user
        user_data = {
            "email": "test@example.com",
            "password": "testpassword123",
            "name": "Test User"
        }
        client.post("/register", json=user_data)
        
        login_data = {
            "username": "test@example.com",
            "password": "testpassword123"
        }
        login_response = client.post("/login", data=login_data)
        token = login_response.json()["access_token"]
        
        # Create a project
        project_data = {
            "name": "Test Project",
            "description": "A test project",
            "status": "active"
        }
        headers = {"Authorization": f"Bearer {token}"}
        client.post("/projects", json=project_data, headers=headers)
        
        # Get projects
        response = client.get("/projects", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["name"] == "Test Project"
    
    def test_get_project_success(self, client: TestClient, db_session: Session):
        """Test getting a specific project."""
        # First register and login a user
        user_data = {
            "email": "test@example.com",
            "password": "testpassword123",
            "name": "Test User"
        }
        client.post("/register", json=user_data)
        
        login_data = {
            "username": "test@example.com",
            "password": "testpassword123"
        }
        login_response = client.post("/login", data=login_data)
        token = login_response.json()["access_token"]
        
        # Create a project
        project_data = {
            "name": "Test Project",
            "description": "A test project",
            "status": "active"
        }
        headers = {"Authorization": f"Bearer {token}"}
        create_response = client.post("/projects", json=project_data, headers=headers)
        project_id = create_response.json()["id"]
        
        # Get the project
        response = client.get(f"/projects/{project_id}", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == project_id
        assert data["name"] == "Test Project"
    
    def test_get_project_not_found(self, client: TestClient, db_session: Session):
        """Test getting a non-existent project."""
        # First register and login a user
        user_data = {
            "email": "test@example.com",
            "password": "testpassword123",
            "name": "Test User"
        }
        client.post("/register", json=user_data)
        
        login_data = {
            "username": "test@example.com",
            "password": "testpassword123"
        }
        login_response = client.post("/login", data=login_data)
        token = login_response.json()["access_token"]
        
        headers = {"Authorization": f"Bearer {token}"}
        response = client.get("/projects/123e4567-e89b-12d3-a456-426614174000", headers=headers)
        
        assert response.status_code == 404
        assert "Project not found" in response.json()["detail"]


class TestTaskEndpoints:
    """Tests for task endpoints."""
    
    def test_create_task_success(self, client: TestClient, db_session: Session):
        """Test successful task creation."""
        # First register and login a user
        user_data = {
            "email": "test@example.com",
            "password": "testpassword123",
            "name": "Test User"
        }
        client.post("/register", json=user_data)
        
        login_data = {
            "username": "test@example.com",
            "password": "testpassword123"
        }
        login_response = client.post("/login", data=login_data)
        token = login_response.json()["access_token"]
        
        # Create a project
        project_data = {
            "name": "Test Project",
            "description": "A test project",
            "status": "active"
        }
        headers = {"Authorization": f"Bearer {token}"}
        create_project_response = client.post("/projects", json=project_data, headers=headers)
        project_id = create_project_response.json()["id"]
        
        # Create task
        task_data = {
            "title": "Test Task",
            "description": "A test task",
            "status": "todo",
            "priority": "medium",
            "project_id": project_id
        }
        
        response = client.post(f"/projects/{project_id}/tasks", json=task_data, headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "Test Task"
        assert data["description"] == "A test task"
        assert data["status"] == "todo"
        assert data["priority"] == "medium"
        assert data["projectId"] == project_id
    
    def test_create_task_unauthorized(self, client: TestClient, db_session: Session):
        """Test task creation without authentication."""
        task_data = {
            "title": "Test Task",
            "description": "A test task",
            "status": "todo",
            "priority": "medium",
            "project_id": "123e4567-e89b-12d3-a456-426614174000"
        }
        
        response = client.post("/projects/123e4567-e89b-12d3-a456-426614174000/tasks", json=task_data)
        
        assert response.status_code == 401
    
    def test_get_tasks_success(self, client: TestClient, db_session: Session):
        """Test getting tasks."""
        # First register and login a user
        user_data = {
            "email": "test@example.com",
            "password": "testpassword123",
            "name": "Test User"
        }
        client.post("/register", json=user_data)
        
        login_data = {
            "username": "test@example.com",
            "password": "testpassword123"
        }
        login_response = client.post("/login", data=login_data)
        token = login_response.json()["access_token"]
        
        # Create a project
        project_data = {
            "name": "Test Project",
            "description": "A test project",
            "status": "active"
        }
        headers = {"Authorization": f"Bearer {token}"}
        create_project_response = client.post("/projects", json=project_data, headers=headers)
        project_id = create_project_response.json()["id"]
        
        # Create a task
        task_data = {
            "title": "Test Task",
            "description": "A test task",
            "status": "todo",
            "priority": "medium",
            "project_id": project_id
        }
        client.post(f"/projects/{project_id}/tasks", json=task_data, headers=headers)
        
        # Get tasks
        response = client.get(f"/projects/{project_id}/tasks", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["title"] == "Test Task"
    
    def test_get_task_success(self, client: TestClient, db_session: Session):
        """Test getting a specific task."""
        # First register and login a user
        user_data = {
            "email": "test@example.com",
            "password": "testpassword123",
            "name": "Test User"
        }
        client.post("/register", json=user_data)
        
        login_data = {
            "username": "test@example.com",
            "password": "testpassword123"
        }
        login_response = client.post("/login", data=login_data)
        token = login_response.json()["access_token"]
        
        # Create a project
        project_data = {
            "name": "Test Project",
            "description": "A test project",
            "status": "active"
        }
        headers = {"Authorization": f"Bearer {token}"}
        create_project_response = client.post("/projects", json=project_data, headers=headers)
        project_id = create_project_response.json()["id"]
        
        # Create a task
        task_data = {
            "title": "Test Task",
            "description": "A test task",
            "status": "todo",
            "priority": "medium",
            "project_id": project_id
        }
        create_task_response = client.post(f"/projects/{project_id}/tasks", json=task_data, headers=headers)
        task_id = create_task_response.json()["id"]
        
        # Get the task
        response = client.get(f"/tasks/{task_id}", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == task_id
        assert data["title"] == "Test Task"
    
    def test_get_task_not_found(self, client: TestClient, db_session: Session):
        """Test getting a non-existent task."""
        # First register and login a user
        user_data = {
            "email": "test@example.com",
            "password": "testpassword123",
            "name": "Test User"
        }
        client.post("/register", json=user_data)
        
        login_data = {
            "username": "test@example.com",
            "password": "testpassword123"
        }
        login_response = client.post("/login", data=login_data)
        token = login_response.json()["access_token"]
        
        headers = {"Authorization": f"Bearer {token}"}
        response = client.get("/tasks/123e4567-e89b-12d3-a456-426614174000", headers=headers)
        
        assert response.status_code == 404
        assert "Task not found" in response.json()["detail"]


class TestUserEndpoints:
    """Tests for user endpoints."""
    
    def test_get_current_user_success(self, client: TestClient, db_session: Session):
        """Test getting current user information."""
        # First register and login a user
        user_data = {
            "email": "test@example.com",
            "password": "testpassword123",
            "name": "Test User"
        }
        client.post("/register", json=user_data)
        
        login_data = {
            "username": "test@example.com",
            "password": "testpassword123"
        }
        login_response = client.post("/login", data=login_data)
        token = login_response.json()["access_token"]
        
        headers = {"Authorization": f"Bearer {token}"}
        response = client.get("/users/me", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "test@example.com"
        assert data["name"] == "Test User"
    
    def test_get_current_user_unauthorized(self, client: TestClient, db_session: Session):
        """Test getting current user without authentication."""
        response = client.get("/users/me")
        
        assert response.status_code == 401
    

