"""
Tests for API routes.

This module tests the main API endpoints including authentication,
user management, project operations, and other core functionality.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
import json
import uuid
from datetime import datetime, timedelta

from app.main import app
from app.models import User, UserRole, Project, ProjectStatus, ProjectTeamRole
from app.schemas import UserCreate, ProjectCreate
from app.core.security import create_access_token


class TestAuthenticationRoutes:
    """Test authentication endpoints."""
    
    def test_register_success(self, client: TestClient, db_session: Session):
        """Test successful user registration."""
        user_data = {
            "email": "test@example.com",
            "name": "Test User",
            "password": "TestPass123"
        }
        
        response = client.post("/register", json=user_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == user_data["email"]
        assert data["name"] == user_data["name"]
        assert "password" not in data
    
    def test_register_duplicate_email(self, client: TestClient, db_session: Session):
        """Test registration with duplicate email."""
        # Create existing user
        existing_user = User(
            email="test@example.com",
            name="Existing User",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(existing_user)
        db_session.commit()
        
        # Try to register with same email
        user_data = {
            "email": "test@example.com",
            "name": "New User",
            "password": "TestPass123"
        }
        
        response = client.post("/register", json=user_data)
        
        assert response.status_code == 400
        assert "Email already registered" in response.json()["detail"]
    
    def test_login_success(self, client: TestClient, db_session: Session):
        """Test successful login."""
        # Create user with known password
        from app.core.security import get_password_hash
        user = User(
            email="test@example.com",
            name="Test User",
            hashed_password=get_password_hash("TestPass123"),
            role=UserRole.member
        )
        db_session.add(user)
        db_session.commit()
        
        # Login
        login_data = {
            "username": "test@example.com",
            "password": "TestPass123"
        }
        
        response = client.post("/login", data=login_data)
        
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "token_type" in data
        assert data["token_type"] == "bearer"
    
    def test_login_invalid_credentials(self, client: TestClient, db_session: Session):
        """Test login with invalid credentials."""
        login_data = {
            "username": "nonexistent@example.com",
            "password": "WrongPassword"
        }
        
        response = client.post("/login", data=login_data)
        
        assert response.status_code == 401
        assert "Incorrect email or password" in response.json()["detail"]


class TestUserRoutes:
    """Test user management endpoints."""
    
    def test_get_current_user(self, client: TestClient, db_session: Session, auth_headers):
        """Test getting current user information."""
        response = client.get("/users/me", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        assert "email" in data
        assert "name" in data
    
    def test_get_current_user_unauthorized(self, client: TestClient):
        """Test getting current user without authentication."""
        response = client.get("/users/me")
        
        assert response.status_code == 401
    
    def test_update_user(self, client: TestClient, db_session: Session, auth_headers):
        """Test updating user information."""
        update_data = {
            "name": "Updated Name",
            "bio": "Updated bio"
        }
        
        response = client.put("/users/me", json=update_data, headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == update_data["name"]
        assert data["bio"] == update_data["bio"]
    
    def test_get_user_by_id(self, client: TestClient, db_session: Session, auth_headers):
        """Test getting user by ID."""
        # Create another user
        other_user = User(
            email="other@example.com",
            name="Other User",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(other_user)
        db_session.commit()
        
        response = client.get(f"/users/{other_user.id}", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == str(other_user.id)
        assert data["email"] == other_user.email


class TestProjectRoutes:
    """Test project management endpoints."""
    
    def test_create_project(self, client: TestClient, db_session: Session, auth_headers):
        """Test creating a new project."""
        project_data = {
            "name": "Test Project",
            "description": "Test project description",
            "status": "active"
        }
        
        response = client.post("/projects", json=project_data, headers=auth_headers)
        
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == project_data["name"]
        assert data["description"] == project_data["description"]
        assert data["status"] == project_data["status"]
    
    def test_get_projects(self, client: TestClient, db_session: Session, auth_headers):
        """Test getting list of projects."""
        response = client.get("/projects", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    def test_get_project_by_id(self, client: TestClient, db_session: Session, auth_headers):
        """Test getting project by ID."""
        # Create a project
        project = Project(
            name="Test Project",
            description="Test description",
            status=ProjectStatus.active,
            owner_id=uuid.uuid4()
        )
        db_session.add(project)
        db_session.commit()
        
        response = client.get(f"/projects/{project.id}", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == str(project.id)
        assert data["name"] == project.name
    
    def test_update_project(self, client: TestClient, db_session: Session, auth_headers):
        """Test updating project."""
        # Create a project
        project = Project(
            name="Original Name",
            description="Original description",
            status=ProjectStatus.active,
            owner_id=uuid.uuid4()
        )
        db_session.add(project)
        db_session.commit()
        
        update_data = {
            "name": "Updated Name",
            "description": "Updated description"
        }
        
        response = client.put(f"/projects/{project.id}", json=update_data, headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == update_data["name"]
        assert data["description"] == update_data["description"]
    
    def test_delete_project(self, client: TestClient, db_session: Session, auth_headers):
        """Test deleting project."""
        # Create a project
        project = Project(
            name="Test Project",
            description="Test description",
            status=ProjectStatus.active,
            owner_id=uuid.uuid4()
        )
        db_session.add(project)
        db_session.commit()
        
        response = client.delete(f"/projects/{project.id}", headers=auth_headers)
        
        assert response.status_code == 204


class TestTaskRoutes:
    """Test task management endpoints."""
    
    def test_create_task(self, client: TestClient, db_session: Session, auth_headers):
        """Test creating a new task."""
        # Create a project first
        project = Project(
            name="Test Project",
            description="Test description",
            status=ProjectStatus.active,
            owner_id=uuid.uuid4()
        )
        db_session.add(project)
        db_session.commit()
        
        task_data = {
            "title": "Test Task",
            "description": "Test task description",
            "priority": "medium",
            "status": "todo"
        }
        
        response = client.post(f"/projects/{project.id}/tasks", json=task_data, headers=auth_headers)
        
        assert response.status_code == 201
        data = response.json()
        assert data["title"] == task_data["title"]
        assert data["description"] == task_data["description"]
    
    def test_get_project_tasks(self, client: TestClient, db_session: Session, auth_headers):
        """Test getting tasks for a project."""
        # Create a project
        project = Project(
            name="Test Project",
            description="Test description",
            status=ProjectStatus.active,
            owner_id=uuid.uuid4()
        )
        db_session.add(project)
        db_session.commit()
        
        response = client.get(f"/projects/{project.id}/tasks", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)


class TestTeamRoutes:
    """Test team management endpoints."""
    
    def test_add_user_to_project(self, client: TestClient, db_session: Session, auth_headers):
        """Test adding user to project team."""
        # Create project and user
        project = Project(
            name="Test Project",
            description="Test description",
            status=ProjectStatus.active,
            owner_id=uuid.uuid4()
        )
        db_session.add(project)
        
        team_member = User(
            email="member@example.com",
            name="Team Member",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(team_member)
        db_session.commit()
        
        add_data = {
            "user_id": str(team_member.id),
            "role": "member"
        }
        
        response = client.post(f"/projects/{project.id}/team", json=add_data, headers=auth_headers)
        
        assert response.status_code == 201
    
    def test_get_project_team(self, client: TestClient, db_session: Session, auth_headers):
        """Test getting project team members."""
        # Create a project
        project = Project(
            name="Test Project",
            description="Test description",
            status=ProjectStatus.active,
            owner_id=uuid.uuid4()
        )
        db_session.add(project)
        db_session.commit()
        
        response = client.get(f"/projects/{project.id}/team", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)


class TestTimeTrackingRoutes:
    """Test time tracking endpoints."""
    
    def test_create_time_entry(self, client: TestClient, db_session: Session, auth_headers):
        """Test creating a time entry."""
        # Create a project and task
        project = Project(
            name="Test Project",
            description="Test description",
            status=ProjectStatus.active,
            owner_id=uuid.uuid4()
        )
        db_session.add(project)
        db_session.commit()
        
        time_entry_data = {
            "description": "Work on feature",
            "duration_minutes": 120,
            "date": datetime.now().date().isoformat()
        }
        
        response = client.post(f"/projects/{project.id}/time-entries", json=time_entry_data, headers=auth_headers)
        
        assert response.status_code == 201
        data = response.json()
        assert data["description"] == time_entry_data["description"]
        assert data["duration_minutes"] == time_entry_data["duration_minutes"]
    
    def test_get_time_entries(self, client: TestClient, db_session: Session, auth_headers):
        """Test getting time entries."""
        # Create a project
        project = Project(
            name="Test Project",
            description="Test description",
            status=ProjectStatus.active,
            owner_id=uuid.uuid4()
        )
        db_session.add(project)
        db_session.commit()
        
        response = client.get(f"/projects/{project.id}/time-entries", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)


class TestFileRoutes:
    """Test file management endpoints."""
    
    @patch('app.services.file_service.file_service.upload_file')
    def test_upload_file(self, mock_upload, client: TestClient, db_session: Session, auth_headers):
        """Test file upload."""
        mock_upload.return_value = {"filename": "test.txt", "size": 1024}
        
        # Create a project
        project = Project(
            name="Test Project",
            description="Test description",
            status=ProjectStatus.active,
            owner_id=uuid.uuid4()
        )
        db_session.add(project)
        db_session.commit()
        
        # Mock file upload
        files = {"file": ("test.txt", b"test content", "text/plain")}
        
        response = client.post(
            f"/projects/{project.id}/files",
            files=files,
            headers=auth_headers
        )
        
        assert response.status_code == 201
        data = response.json()
        assert "filename" in data
    
    def test_get_project_files(self, client: TestClient, db_session: Session, auth_headers):
        """Test getting project files."""
        # Create a project
        project = Project(
            name="Test Project",
            description="Test description",
            status=ProjectStatus.active,
            owner_id=uuid.uuid4()
        )
        db_session.add(project)
        db_session.commit()
        
        response = client.get(f"/projects/{project.id}/files", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)


class TestNotificationRoutes:
    """Test notification endpoints."""
    
    def test_get_notifications(self, client: TestClient, db_session: Session, auth_headers):
        """Test getting user notifications."""
        response = client.get("/notifications", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    def test_mark_notification_read(self, client: TestClient, db_session: Session, auth_headers):
        """Test marking notification as read."""
        # Create a notification
        from app.models import Notification, NotificationType
        notification = Notification(
            user_id=uuid.uuid4(),
            type=NotificationType.task_assigned,
            title="Test notification",
            message="Test message"
        )
        db_session.add(notification)
        db_session.commit()
        
        response = client.put(f"/notifications/{notification.id}/read", headers=auth_headers)
        
        assert response.status_code == 200


class TestAnalyticsRoutes:
    """Test analytics endpoints."""
    
    def test_get_project_analytics(self, client: TestClient, db_session: Session, auth_headers):
        """Test getting project analytics."""
        # Create a project
        project = Project(
            name="Test Project",
            description="Test description",
            status=ProjectStatus.active,
            owner_id=uuid.uuid4()
        )
        db_session.add(project)
        db_session.commit()
        
        response = client.get(f"/projects/{project.id}/analytics", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, dict)
    
    def test_get_dashboard_metrics(self, client: TestClient, db_session: Session, auth_headers):
        """Test getting dashboard metrics."""
        response = client.get("/dashboard/metrics", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, dict)


class TestUtilityFunctions:
    """Test utility functions in routes."""
    
    def test_get_enum_role_valid(self):
        """Test get_enum_role with valid role."""
        from app.api.routes import get_enum_role
        
        assert get_enum_role("member") == ProjectTeamRole.member
        assert get_enum_role("project_manager") == ProjectTeamRole.project_manager
        assert get_enum_role("team_lead") == ProjectTeamRole.team_lead
    
    def test_get_enum_role_legacy(self):
        """Test get_enum_role with legacy role names."""
        from app.api.routes import get_enum_role
        
        assert get_enum_role("Product Manager") == ProjectTeamRole.project_manager
        assert get_enum_role("Team Member") == ProjectTeamRole.member
        assert get_enum_role("Team Lead") == ProjectTeamRole.team_lead
    
    def test_get_enum_role_invalid(self):
        """Test get_enum_role with invalid role."""
        from app.api.routes import get_enum_role
        
        # Should return team_lead as fallback
        assert get_enum_role("invalid_role") == ProjectTeamRole.team_lead
        assert get_enum_role("") == ProjectTeamRole.team_lead
        assert get_enum_role(None) == ProjectTeamRole.team_lead
    
    def test_create_access_token(self):
        """Test JWT token creation."""
        from app.api.routes import create_access_token
        
        data = {"sub": "test_user_id"}
        token = create_access_token(data)
        
        assert isinstance(token, str)
        assert len(token) > 0


# Fixtures
@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


@pytest.fixture
def auth_headers(db_session: Session):
    """Create authenticated user and return auth headers."""
    # Create test user
    user = User(
        email="test@example.com",
        name="Test User",
        hashed_password="hashed_password",
        role=UserRole.member
    )
    db_session.add(user)
    db_session.commit()
    
    # Create access token
    token = create_access_token(data={"sub": str(user.id)})
    
    return {"Authorization": f"Bearer {token}"}
