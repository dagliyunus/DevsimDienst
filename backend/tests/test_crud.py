"""
Tests for CRUD operations.

This module tests the basic CRUD operations for user management,
including user creation, retrieval, and password verification.
"""

import pytest
from sqlalchemy.orm import Session
from passlib.context import CryptContext

from app.services.crud import get_user_by_email, create_user, verify_password
from app.models import User, UserRole
from app.schemas import UserCreate


class TestCRUDOperations:
    """Test CRUD operations for user management."""
    
    def test_get_user_by_email_found(self, db_session: Session):
        """Test retrieving user by email when user exists."""
        # Create a test user
        user = User(
            email="test@example.com",
            name="Test User",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(user)
        db_session.commit()
        
        # Test retrieval
        found_user = get_user_by_email(db_session, "test@example.com")
        
        assert found_user is not None
        assert found_user.email == "test@example.com"
        assert found_user.name == "Test User"
        assert found_user.role == UserRole.member
    
    def test_get_user_by_email_not_found(self, db_session: Session):
        """Test retrieving user by email when user doesn't exist."""
        # Test retrieval of non-existent user
        found_user = get_user_by_email(db_session, "nonexistent@example.com")
        
        assert found_user is None
    
    def test_get_user_by_email_case_sensitive(self, db_session: Session):
        """Test that email retrieval is case sensitive."""
        # Create a test user with lowercase email
        user = User(
            email="test@example.com",
            name="Test User",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(user)
        db_session.commit()
        
        # Test retrieval with different case
        found_user = get_user_by_email(db_session, "TEST@EXAMPLE.COM")
        
        assert found_user is None  # Should not find due to case sensitivity
    
    def test_create_user_success(self, db_session: Session):
        """Test successful user creation."""
        # Create user data
        user_data = UserCreate(
            email="newuser@example.com",
            name="New User",
            password="SecurePass123!",
            role=UserRole.member
        )
        
        # Create user
        created_user = create_user(db_session, user_data)
        
        # Verify user was created
        assert created_user is not None
        assert created_user.email == "newuser@example.com"
        assert created_user.name == "New User"
        assert created_user.role == UserRole.member
        assert created_user.id is not None
        
        # Verify password was hashed
        assert created_user.hashed_password != "SecurePass123!"
        assert len(created_user.hashed_password) > 20  # bcrypt hashes are long
        
        # Verify we can retrieve the user
        found_user = get_user_by_email(db_session, "newuser@example.com")
        assert found_user is not None
        assert found_user.id == created_user.id
    
    def test_create_user_with_team_lead_role(self, db_session: Session):
        """Test user creation with team lead role."""
        user_data = UserCreate(
            email="teamlead@example.com",
            name="Team Lead",
            password="SecurePass123!",
            role=UserRole.team_lead
        )
        
        created_user = create_user(db_session, user_data)
        
        assert created_user.role == UserRole.team_lead
        assert created_user.email == "teamlead@example.com"
    
    def test_create_user_with_project_manager_role(self, db_session: Session):
        """Test user creation with project manager role."""
        user_data = UserCreate(
            email="pm@example.com",
            name="Project Manager",
            password="SecurePass123!",
            role=UserRole.project_manager
        )
        
        created_user = create_user(db_session, user_data)
        
        assert created_user.role == UserRole.project_manager
        assert created_user.email == "pm@example.com"
    
    def test_verify_password_correct(self, db_session: Session):
        """Test password verification with correct password."""
        # Create a user with a known password
        user_data = UserCreate(
            email="test@example.com",
            name="Test User",
            password="MyPassword123!",
            role=UserRole.member
        )
        
        created_user = create_user(db_session, user_data)
        
        # Verify the password
        is_valid = verify_password("MyPassword123!", created_user.hashed_password)
        
        assert is_valid is True
    
    def test_verify_password_incorrect(self, db_session: Session):
        """Test password verification with incorrect password."""
        # Create a user with a known password
        user_data = UserCreate(
            email="test@example.com",
            name="Test User",
            password="MyPassword123!",
            role=UserRole.member
        )
        
        created_user = create_user(db_session, user_data)
        
        # Verify with wrong password
        is_valid = verify_password("WrongPassword123!", created_user.hashed_password)
        
        assert is_valid is False
    
    def test_verify_password_empty(self, db_session: Session):
        """Test password verification with empty password."""
        # Create a user with a known password
        user_data = UserCreate(
            email="test@example.com",
            name="Test User",
            password="MyPassword123!",
            role=UserRole.member
        )
        
        created_user = create_user(db_session, user_data)
        
        # Verify with empty password
        is_valid = verify_password("", created_user.hashed_password)
        
        assert is_valid is False
    
    def test_verify_password_none(self, db_session: Session):
        """Test password verification with None password."""
        # Create a user with a known password
        user_data = UserCreate(
            email="test@example.com",
            name="Test User",
            password="MyPassword123!",
            role=UserRole.member
        )
        
        created_user = create_user(db_session, user_data)
        
        # Verify with None password - should raise TypeError
        with pytest.raises(TypeError, match="secret must be unicode or bytes, not None"):
            verify_password(None, created_user.hashed_password)
    
    def test_password_hashing_consistency(self, db_session: Session):
        """Test that password hashing is consistent and secure."""
        password = "TestPassword123!"
        
        # Create two users with the same password
        user1_data = UserCreate(
            email="user1@example.com",
            name="User 1",
            password=password,
            role=UserRole.member
        )
        
        user2_data = UserCreate(
            email="user2@example.com",
            name="User 2",
            password=password,
            role=UserRole.member
        )
        
        user1 = create_user(db_session, user1_data)
        user2 = create_user(db_session, user2_data)
        
        # Verify both passwords work
        assert verify_password(password, user1.hashed_password) is True
        assert verify_password(password, user2.hashed_password) is True
        
        # Verify hashes are different (due to salt)
        assert user1.hashed_password != user2.hashed_password
        
        # Verify hashes don't contain the original password
        assert password not in user1.hashed_password
        assert password not in user2.hashed_password
