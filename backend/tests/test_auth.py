"""
Tests for authentication functions.

This module tests the authentication utilities and functions.
"""

import pytest
from unittest.mock import Mock, patch
from fastapi import HTTPException
from sqlalchemy.orm import Session
import uuid
from datetime import datetime, timedelta

from app.core.auth import (
    get_current_user,
    get_current_user_from_token,
    get_db
)
from app.models import User, UserRole
from app.core.security import create_access_token


class TestAuthFunctions:
    """Test authentication functions."""
    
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
    
    def test_get_current_user_from_token_valid(self, db_session: Session):
        """Test getting current user from valid token."""
        # Create a test user
        user = User(
            email="test@example.com",
            name="Test User",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(user)
        db_session.commit()
        
        # Create valid token
        token = create_access_token(data={"sub": str(user.id)})
        
        # Test the function
        result = get_current_user_from_token(token, db_session)
        
        assert result is not None
        assert result.id == user.id
        assert result.email == user.email
    
    def test_get_current_user_from_token_invalid(self, db_session: Session):
        """Test getting current user from invalid token."""
        with pytest.raises(HTTPException) as exc_info:
            get_current_user_from_token("invalid_token", db_session)
        
        assert exc_info.value.status_code == 401
        assert "Invalid token" in exc_info.value.detail
    
    def test_get_current_user_from_token_missing_sub(self, db_session: Session):
        """Test getting current user from token missing sub claim."""
        # Create token without 'sub' claim
        token = create_access_token(data={"other": "claim"})
        
        with pytest.raises(HTTPException) as exc_info:
            get_current_user_from_token(token, db_session)
        
        assert exc_info.value.status_code == 401
        assert "Invalid token" in exc_info.value.detail
    
    def test_get_current_user_from_token_user_not_found(self, db_session: Session):
        """Test getting current user when user doesn't exist."""
        non_existent_user_id = str(uuid.uuid4())
        
        # Create token for non-existent user
        token = create_access_token(data={"sub": non_existent_user_id})
        
        with pytest.raises(HTTPException) as exc_info:
            get_current_user_from_token(token, db_session)
        
        assert exc_info.value.status_code == 401
        assert "User not found" in exc_info.value.detail
    
    def test_get_current_user_from_token_expired(self, db_session: Session):
        """Test getting current user from expired token."""
        # Create expired token
        expired_token = create_access_token(
            data={"sub": "test_id"},
            expires_delta=timedelta(seconds=-1)  # Expired 1 second ago
        )
        
        with pytest.raises(HTTPException) as exc_info:
            get_current_user_from_token(expired_token, db_session)
        
        assert exc_info.value.status_code == 401
        assert "Invalid token" in exc_info.value.detail


class TestAuthDependencies:
    """Test authentication dependencies."""
    
    def test_get_current_user_dependency(self, db_session: Session):
        """Test get_current_user dependency function."""
        # Create a test user
        user = User(
            email="test@example.com",
            name="Test User",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(user)
        db_session.commit()
        
        # Create valid token
        token = create_access_token(data={"sub": str(user.id)})
        
        # Test the dependency function
        result = get_current_user(token, db_session)
        
        assert result is not None
        assert result.id == user.id
        assert result.email == user.email
    
    def test_get_current_user_dependency_invalid_token(self, db_session: Session):
        """Test get_current_user dependency with invalid token."""
        with pytest.raises(HTTPException) as exc_info:
            get_current_user("invalid_token", db_session)
        
        assert exc_info.value.status_code == 401
        assert "Could not validate credentials" in exc_info.value.detail
        assert "WWW-Authenticate" in exc_info.value.headers
    
    def test_get_current_user_dependency_missing_sub(self, db_session: Session):
        """Test get_current_user dependency with token missing sub claim."""
        # Create token without 'sub' claim
        token = create_access_token(data={"other": "claim"})
        
        with pytest.raises(HTTPException) as exc_info:
            get_current_user(token, db_session)
        
        assert exc_info.value.status_code == 401
        assert "Could not validate credentials" in exc_info.value.detail
        assert "WWW-Authenticate" in exc_info.value.headers
    
    def test_get_current_user_dependency_user_not_found(self, db_session: Session):
        """Test get_current_user dependency when user doesn't exist."""
        non_existent_user_id = str(uuid.uuid4())
        
        # Create token for non-existent user
        token = create_access_token(data={"sub": non_existent_user_id})
        
        with pytest.raises(HTTPException) as exc_info:
            get_current_user(token, db_session)
        
        assert exc_info.value.status_code == 401
        assert "Could not validate credentials" in exc_info.value.detail
        assert "WWW-Authenticate" in exc_info.value.headers


class TestAuthEdgeCases:
    """Test authentication edge cases."""
    
    def test_get_current_user_from_token_with_none_sub(self, db_session: Session):
        """Test getting current user from token with None sub."""
        # Create token with None sub
        token = create_access_token(data={"sub": None})
        
        with pytest.raises(HTTPException) as exc_info:
            get_current_user_from_token(token, db_session)
        
        assert exc_info.value.status_code == 401
        assert "Invalid token" in exc_info.value.detail
    
    def test_get_current_user_from_token_with_empty_sub(self, db_session: Session):
        """Test getting current user from token with empty sub."""
        # Create token with empty sub
        token = create_access_token(data={"sub": ""})
        
        with pytest.raises(HTTPException) as exc_info:
            get_current_user_from_token(token, db_session)
        
        assert exc_info.value.status_code == 401
        assert "User not found" in exc_info.value.detail
    
    def test_get_current_user_from_token_with_invalid_uuid(self, db_session: Session):
        """Test getting current user from token with invalid UUID."""
        # Create token with invalid UUID
        token = create_access_token(data={"sub": "invalid-uuid"})
        
        with pytest.raises(HTTPException) as exc_info:
            get_current_user_from_token(token, db_session)
        
        assert exc_info.value.status_code == 401
        assert "User not found" in exc_info.value.detail
    
    def test_get_current_user_from_token_with_special_characters(self, db_session: Session):
        """Test getting current user from token with special characters in user ID."""
        # Create token with special characters in user ID
        special_user_id = "user@#$%^&*()"
        token = create_access_token(data={"sub": special_user_id})
        
        with pytest.raises(HTTPException) as exc_info:
            get_current_user_from_token(token, db_session)
        
        assert exc_info.value.status_code == 401
        assert "User not found" in exc_info.value.detail
    
    def test_get_current_user_from_token_with_long_user_id(self, db_session: Session):
        """Test getting current user from token with very long user ID."""
        # Create token with very long user ID
        long_user_id = "x" * 1000
        token = create_access_token(data={"sub": long_user_id})
        
        with pytest.raises(HTTPException) as exc_info:
            get_current_user_from_token(token, db_session)
        
        assert exc_info.value.status_code == 401
        assert "User not found" in exc_info.value.detail
    
    def test_get_current_user_from_token_with_unicode_user_id(self, db_session: Session):
        """Test getting current user from token with unicode user ID."""
        # Create token with unicode user ID
        unicode_user_id = "用户_пользователь_사용자"
        token = create_access_token(data={"sub": unicode_user_id})
        
        with pytest.raises(HTTPException) as exc_info:
            get_current_user_from_token(token, db_session)
        
        assert exc_info.value.status_code == 401
        assert "User not found" in exc_info.value.detail
