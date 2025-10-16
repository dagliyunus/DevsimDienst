"""
Tests for security functions.

This module tests the security utilities including password hashing,
JWT token creation and verification, and other security-related functions.
"""

import pytest
from unittest.mock import patch, Mock
from datetime import datetime, timedelta
import jwt
from passlib.context import CryptContext

from app.core.security import (
    get_password_hash,
    verify_password,
    create_access_token,
    verify_token,
    get_db,
    get_user_project_role,
    require_membership,
    require_lead_role,
    is_lead_role,
    is_lead_user,
    require_time_tracking_permission,
    can_modify_time_entry,
    validate_time_entry_duration,
    log_time_tracking_audit
)
from app.models import User, UserRole, Project, ProjectStatus, ProjectTeamRole, TimeEntry
from sqlalchemy.orm import Session
import uuid


class TestPasswordHashing:
    """Test password hashing functions."""
    
    def test_get_password_hash(self):
        """Test password hashing."""
        password = "test_password"
        hashed = get_password_hash(password)
        
        assert hashed != password
        assert isinstance(hashed, str)
        assert len(hashed) > len(password)
    
    def test_verify_password_valid(self):
        """Test password verification with valid password."""
        password = "test_password"
        hashed = get_password_hash(password)
        
        result = verify_password(password, hashed)
        assert result is True
    
    def test_verify_password_invalid(self):
        """Test password verification with invalid password."""
        password = "test_password"
        wrong_password = "wrong_password"
        hashed = get_password_hash(password)
        
        result = verify_password(wrong_password, hashed)
        assert result is False
    
    def test_password_hashing_empty_string(self):
        """Test password hashing with empty string."""
        password = ""
        hashed = get_password_hash(password)
        
        assert hashed != password
        assert isinstance(hashed, str)
    
    def test_password_hashing_unicode(self):
        """Test password hashing with unicode characters."""
        password = "test_密码_пароль"
        hashed = get_password_hash(password)
        
        assert hashed != password
        assert isinstance(hashed, str)


class TestJWTTokenFunctions:
    """Test JWT token functions."""
    
    def test_create_access_token(self):
        """Test access token creation."""
        data = {"sub": "test_user_id"}
        token = create_access_token(data)
        
        assert isinstance(token, str)
        assert len(token) > 0
    
    def test_create_access_token_with_expiry(self):
        """Test access token creation with custom expiry."""
        data = {"sub": "test_user_id"}
        expires_delta = timedelta(minutes=30)
        token = create_access_token(data, expires_delta)
        
        assert isinstance(token, str)
        assert len(token) > 0
    
    def test_verify_token_valid(self):
        """Test token verification with valid token."""
        data = {"sub": "test_user_id"}
        token = create_access_token(data)
        
        result = verify_token(token)
        
        assert result is not None
        assert result.get("sub") == "test_user_id"
    
    def test_verify_token_invalid(self):
        """Test token verification with invalid token."""
        invalid_token = "invalid_token"
        
        result = verify_token(invalid_token)
        
        assert result is None
    
    def test_verify_token_expired(self):
        """Test token verification with expired token."""
        data = {"sub": "test_user_id"}
        expires_delta = timedelta(seconds=-1)  # Expired 1 second ago
        token = create_access_token(data, expires_delta)
        
        result = verify_token(token)
        
        assert result is None
    
    def test_token_with_empty_data(self):
        """Test token creation with empty data."""
        data = {}
        token = create_access_token(data)
        
        assert isinstance(token, str)
        assert len(token) > 0
    
    def test_token_with_nested_data(self):
        """Test token creation with nested data."""
        data = {
            "sub": "test_user_id",
            "user": {
                "id": "123",
                "name": "Test User"
            }
        }
        token = create_access_token(data)
        
        result = verify_token(token)
        assert result is not None
        assert result.get("sub") == "test_user_id"
        assert result.get("user", {}).get("name") == "Test User"
    
    def test_token_with_special_characters(self):
        """Test token creation with special characters in data."""
        data = {"sub": "test_user_id", "message": "Hello, World! @#$%^&*()"}
        token = create_access_token(data)
        
        result = verify_token(token)
        assert result is not None
        assert result.get("message") == "Hello, World! @#$%^&*()"
    
    def test_multiple_tokens_same_user(self):
        """Test creating multiple tokens for the same user."""
        data = {"sub": "test_user_id"}
        token1 = create_access_token(data)
        token2 = create_access_token(data)
        
        assert token1 != token2  # Should be different due to different timestamps
        
        result1 = verify_token(token1)
        result2 = verify_token(token2)
        
        assert result1 is not None
        assert result2 is not None
        assert result1.get("sub") == result2.get("sub")
    
    def test_token_with_long_data(self):
        """Test token creation with long data."""
        long_string = "x" * 1000
        data = {"sub": "test_user_id", "long_data": long_string}
        token = create_access_token(data)
        
        result = verify_token(token)
        assert result is not None
        assert result.get("long_data") == long_string


class TestDatabaseFunctions:
    """Test database functions."""
    
    def test_get_db(self):
        """Test database session dependency."""
        db_gen = get_db()
        db = next(db_gen)
        
        assert db is not None
        
        # Clean up
        try:
            next(db_gen)
        except StopIteration:
            pass


class TestProjectRoleFunctions:
    """Test project role functions."""
    
    def test_get_user_project_role_member(self, db_session: Session):
        """Test getting user project role as member."""
        # Create user and project
        user = User(
            email="test@example.com",
            name="Test User",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(user)
        
        project = Project(
            name="Test Project",
            description="Test description",
            status=ProjectStatus.active,
            owner_id=uuid.uuid4()
        )
        db_session.add(project)
        db_session.commit()
        
        # Add user to project team
        from app.models import project_team
        db_session.execute(
            project_team.insert().values(
                project_id=project.id,
                user_id=user.id,
                role=ProjectTeamRole.member
            )
        )
        db_session.commit()
        
        result = get_user_project_role(db_session, project.id, user.id)
        
        assert result == "member"
    
    def test_get_user_project_role_not_member(self, db_session: Session):
        """Test getting user project role when not a member."""
        # Create user and project
        user = User(
            email="test@example.com",
            name="Test User",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(user)
        
        project = Project(
            name="Test Project",
            description="Test description",
            status=ProjectStatus.active,
            owner_id=uuid.uuid4()
        )
        db_session.add(project)
        db_session.commit()
        
        result = get_user_project_role(db_session, project.id, user.id)
        
        assert result is None
    
    def test_require_membership_owner(self, db_session: Session):
        """Test require_membership for project owner."""
        # Create user and project
        user = User(
            email="test@example.com",
            name="Test User",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(user)
        
        project = Project(
            name="Test Project",
            description="Test description",
            status=ProjectStatus.active,
            owner_id=user.id
        )
        db_session.add(project)
        db_session.commit()
        
        result = require_membership(db_session, project.id, user)
        
        assert result == "owner"
    
    def test_require_membership_team_member(self, db_session: Session):
        """Test require_membership for team member."""
        # Create user and project
        user = User(
            email="test@example.com",
            name="Test User",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(user)
        
        project = Project(
            name="Test Project",
            description="Test description",
            status=ProjectStatus.active,
            owner_id=uuid.uuid4()
        )
        db_session.add(project)
        db_session.commit()
        
        # Add user to project team
        from app.models import project_team
        db_session.execute(
            project_team.insert().values(
                project_id=project.id,
                user_id=user.id,
                role=ProjectTeamRole.member
            )
        )
        db_session.commit()
        
        result = require_membership(db_session, project.id, user)
        
        assert result == "member"
    
    def test_require_membership_not_member(self, db_session: Session):
        """Test require_membership when user is not a member."""
        # Create user and project
        user = User(
            email="test@example.com",
            name="Test User",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(user)
        
        project = Project(
            name="Test Project",
            description="Test description",
            status=ProjectStatus.active,
            owner_id=uuid.uuid4()
        )
        db_session.add(project)
        db_session.commit()
        
        with pytest.raises(HTTPException) as exc_info:
            require_membership(db_session, project.id, user)
        
        assert exc_info.value.status_code == 403
        assert "Not a member of this project" in exc_info.value.detail
    
    def test_require_membership_project_not_found(self, db_session: Session):
        """Test require_membership when project doesn't exist."""
        user = User(
            email="test@example.com",
            name="Test User",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(user)
        db_session.commit()
        
        non_existent_project_id = uuid.uuid4()
        
        with pytest.raises(HTTPException) as exc_info:
            require_membership(db_session, non_existent_project_id, user)
        
        assert exc_info.value.status_code == 404
        assert "Project not found" in exc_info.value.detail
    
    def test_require_lead_role_owner(self, db_session: Session):
        """Test require_lead_role for project owner."""
        # Create user and project
        user = User(
            email="test@example.com",
            name="Test User",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(user)
        
        project = Project(
            name="Test Project",
            description="Test description",
            status=ProjectStatus.active,
            owner_id=user.id
        )
        db_session.add(project)
        db_session.commit()
        
        result = require_lead_role(db_session, project.id, user)
        
        assert result == "owner"
    
    def test_require_lead_role_team_lead(self, db_session: Session):
        """Test require_lead_role for team lead."""
        # Create user and project
        user = User(
            email="test@example.com",
            name="Test User",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(user)
        
        project = Project(
            name="Test Project",
            description="Test description",
            status=ProjectStatus.active,
            owner_id=uuid.uuid4()
        )
        db_session.add(project)
        db_session.commit()
        
        # Add user to project team as team lead
        from app.models import project_team
        db_session.execute(
            project_team.insert().values(
                project_id=project.id,
                user_id=user.id,
                role=ProjectTeamRole.team_lead
            )
        )
        db_session.commit()
        
        result = require_lead_role(db_session, project.id, user)
        
        assert result == "team_lead"
    
    def test_require_lead_role_not_lead(self, db_session: Session):
        """Test require_lead_role when user is not a lead."""
        # Create user and project
        user = User(
            email="test@example.com",
            name="Test User",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(user)
        
        project = Project(
            name="Test Project",
            description="Test description",
            status=ProjectStatus.active,
            owner_id=uuid.uuid4()
        )
        db_session.add(project)
        db_session.commit()
        
        # Add user to project team as member
        from app.models import project_team
        db_session.execute(
            project_team.insert().values(
                project_id=project.id,
                user_id=user.id,
                role=ProjectTeamRole.member
            )
        )
        db_session.commit()
        
        with pytest.raises(HTTPException) as exc_info:
            require_lead_role(db_session, project.id, user)
        
        assert exc_info.value.status_code == 403
        assert "Lead role required" in exc_info.value.detail


class TestRoleUtilityFunctions:
    """Test role utility functions."""
    
    def test_is_lead_role(self):
        """Test is_lead_role function."""
        assert is_lead_role("owner") is True
        assert is_lead_role("team_lead") is True
        assert is_lead_role("project_manager") is True
        assert is_lead_role("member") is False
        assert is_lead_role("invalid_role") is False
    
    def test_is_lead_user(self):
        """Test is_lead_user function."""
        # Create users with different roles
        team_lead = User(
            email="teamlead@example.com",
            name="Team Lead",
            hashed_password="hashed_password",
            role=UserRole.team_lead
        )
        
        project_manager = User(
            email="pm@example.com",
            name="Project Manager",
            hashed_password="hashed_password",
            role=UserRole.project_manager
        )
        
        member = User(
            email="member@example.com",
            name="Member",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        
        assert is_lead_user(team_lead) is True
        assert is_lead_user(project_manager) is True
        assert is_lead_user(member) is False


class TestTimeTrackingFunctions:
    """Test time tracking functions."""
    
    def test_require_time_tracking_permission_view(self, db_session: Session):
        """Test time tracking permission for view action."""
        # Create user and project
        user = User(
            email="test@example.com",
            name="Test User",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(user)
        
        project = Project(
            name="Test Project",
            description="Test description",
            status=ProjectStatus.active,
            owner_id=user.id
        )
        db_session.add(project)
        db_session.commit()
        
        result = require_time_tracking_permission(db_session, project.id, user, "view")
        
        assert result == "owner"
    
    def test_require_time_tracking_permission_create(self, db_session: Session):
        """Test time tracking permission for create action."""
        # Create user and project
        user = User(
            email="test@example.com",
            name="Test User",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(user)
        
        project = Project(
            name="Test Project",
            description="Test description",
            status=ProjectStatus.active,
            owner_id=uuid.uuid4()
        )
        db_session.add(project)
        db_session.commit()
        
        # Add user to project team
        from app.models import project_team
        db_session.execute(
            project_team.insert().values(
                project_id=project.id,
                user_id=user.id,
                role=ProjectTeamRole.member
            )
        )
        db_session.commit()
        
        result = require_time_tracking_permission(db_session, project.id, user, "create")
        
        assert result == "member"
    
    def test_require_time_tracking_permission_delete_lead(self, db_session: Session):
        """Test time tracking permission for delete action as lead."""
        # Create user and project
        user = User(
            email="test@example.com",
            name="Test User",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(user)
        
        project = Project(
            name="Test Project",
            description="Test description",
            status=ProjectStatus.active,
            owner_id=uuid.uuid4()
        )
        db_session.add(project)
        db_session.commit()
        
        # Add user to project team as team lead
        from app.models import project_team
        db_session.execute(
            project_team.insert().values(
                project_id=project.id,
                user_id=user.id,
                role=ProjectTeamRole.team_lead
            )
        )
        db_session.commit()
        
        result = require_time_tracking_permission(db_session, project.id, user, "delete")
        
        assert result == "team_lead"
    
    def test_require_time_tracking_permission_delete_member(self, db_session: Session):
        """Test time tracking permission for delete action as member."""
        # Create user and project
        user = User(
            email="test@example.com",
            name="Test User",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(user)
        
        project = Project(
            name="Test Project",
            description="Test description",
            status=ProjectStatus.active,
            owner_id=uuid.uuid4()
        )
        db_session.add(project)
        db_session.commit()
        
        # Add user to project team as member
        from app.models import project_team
        db_session.execute(
            project_team.insert().values(
                project_id=project.id,
                user_id=user.id,
                role=ProjectTeamRole.member
            )
        )
        db_session.commit()
        
        with pytest.raises(HTTPException) as exc_info:
            require_time_tracking_permission(db_session, project.id, user, "delete")
        
        assert exc_info.value.status_code == 403
        assert "Delete permission requires team lead or project manager role" in exc_info.value.detail
    
    def test_can_modify_time_entry_own_entry(self, db_session: Session):
        """Test can_modify_time_entry for own entry."""
        # Create user and time entry
        user = User(
            email="test@example.com",
            name="Test User",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(user)
        
        time_entry = TimeEntry(
            user_id=user.id,
            project_id=uuid.uuid4(),
            description="Test entry",
            duration_minutes=60
        )
        db_session.add(time_entry)
        db_session.commit()
        
        result = can_modify_time_entry(db_session, time_entry, user)
        
        assert result is True
    
    def test_can_modify_time_entry_other_entry_not_lead(self, db_session: Session):
        """Test can_modify_time_entry for other user's entry when not lead."""
        # Create users and time entry
        user1 = User(
            email="user1@example.com",
            name="User 1",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(user1)
        
        user2 = User(
            email="user2@example.com",
            name="User 2",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(user2)
        
        time_entry = TimeEntry(
            user_id=user1.id,
            project_id=uuid.uuid4(),
            description="Test entry",
            duration_minutes=60
        )
        db_session.add(time_entry)
        db_session.commit()
        
        result = can_modify_time_entry(db_session, time_entry, user2)
        
        assert result is False
    
    def test_validate_time_entry_duration(self):
        """Test validate_time_entry_duration function."""
        assert validate_time_entry_duration(60) is True  # 1 hour
        assert validate_time_entry_duration(1440) is True  # 24 hours
        assert validate_time_entry_duration(0) is True  # 0 minutes
        assert validate_time_entry_duration(-60) is False  # Negative
        assert validate_time_entry_duration(1500) is False  # 25 hours
    
    def test_log_time_tracking_audit(self, db_session: Session):
        """Test log_time_tracking_audit function."""
        user_id = uuid.uuid4()
        time_entry_id = uuid.uuid4()
        project_id = uuid.uuid4()
        
        # This should not raise any exceptions
        log_time_tracking_audit(
            db_session,
            user_id,
            "create",
            time_entry_id,
            project_id,
            {"details": "test"}
        )
