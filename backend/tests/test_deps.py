"""
Tests for API dependencies.

This module tests the common dependencies used across API endpoints,
including JWT authentication and database session management.
"""

import pytest
from unittest.mock import Mock, patch
from fastapi import HTTPException, Depends
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
import jwt
from datetime import datetime, timedelta

from app.api.deps import get_current_user, get_db
from app.models import User, UserRole
from app.core.security import create_access_token


class TestDatabaseDependencies:
    """Test database session dependencies."""
    
    def test_get_db_yields_session(self, test_session_factory):
        """Test that get_db yields a database session."""
        db_gen = get_db()
        db = next(db_gen)
        
        assert isinstance(db, Session)
        assert db.is_active
        
        # Clean up
        try:
            next(db_gen)
        except StopIteration:
            pass
    
    def test_get_db_closes_session_on_exception(self, test_session_factory):
        """Test that get_db closes session even when exception occurs."""
        with patch('app.api.deps.SessionLocal') as mock_session_local:
            mock_db = Mock(spec=Session)
            mock_session_local.return_value = mock_db
            
            db_gen = get_db()
            db = next(db_gen)
            
            # Simulate exception
            try:
                raise Exception("Test exception")
            except Exception:
                try:
                    next(db_gen)
                except StopIteration:
                    pass
            
            # Verify session was closed
            mock_db.close.assert_called_once()
    
    def test_get_db_normal_flow(self, test_session_factory):
        """Test normal flow of get_db dependency."""
        with patch('app.api.deps.SessionLocal') as mock_session_local:
            mock_db = Mock(spec=Session)
            mock_session_local.return_value = mock_db
            
            db_gen = get_db()
            db = next(db_gen)
            
            # Normal completion
            try:
                next(db_gen)
            except StopIteration:
                pass
            
            # Verify session was closed
            mock_db.close.assert_called_once()


class TestAuthenticationDependencies:
    """Test JWT authentication dependencies."""
    
    def test_get_current_user_valid_token(self, db_session: Session):
        """Test getting current user with valid JWT token."""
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
        credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
        
        # Test the dependency
        current_user = get_current_user(credentials, db_session)
        
        assert current_user.id == user.id
        assert current_user.email == user.email
        assert current_user.name == user.name
    
    def test_get_current_user_invalid_token(self, db_session: Session):
        """Test getting current user with invalid JWT token."""
        credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials="invalid_token")
        
        with pytest.raises(HTTPException) as exc_info:
            get_current_user(credentials, db_session)
        
        assert exc_info.value.status_code == 401
        assert "Could not validate credentials" in exc_info.value.detail
    
    def test_get_current_user_missing_sub(self, db_session: Session):
        """Test getting current user with token missing 'sub' claim."""
        # Create token without 'sub' claim
        token = create_access_token(data={"other": "claim"})
        credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
        
        with pytest.raises(HTTPException) as exc_info:
            get_current_user(credentials, db_session)
        
        assert exc_info.value.status_code == 401
        assert "Could not validate credentials" in exc_info.value.detail
    
    def test_get_current_user_user_not_found(self, db_session: Session):
        """Test getting current user when user doesn't exist in database."""
        import uuid
        non_existent_user_id = str(uuid.uuid4())
        
        # Create token for non-existent user
        token = create_access_token(data={"sub": non_existent_user_id})
        credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
        
        with pytest.raises(HTTPException) as exc_info:
            get_current_user(credentials, db_session)
        
        assert exc_info.value.status_code == 401
        assert "User not found" in exc_info.value.detail
    
    def test_get_current_user_expired_token(self, db_session: Session):
        """Test getting current user with expired JWT token."""
        # Create expired token
        expired_token = create_access_token(
            data={"sub": "test_id"},
            expires_delta=timedelta(seconds=-1)  # Expired 1 second ago
        )
        credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials=expired_token)
        
        with pytest.raises(HTTPException) as exc_info:
            get_current_user(credentials, db_session)
        
        assert exc_info.value.status_code == 401
        assert "Could not validate credentials" in exc_info.value.detail
    
    @patch('app.api.deps.verify_token')
    def test_get_current_user_jwt_error(self, mock_verify_token, db_session: Session):
        """Test getting current user when JWT verification fails."""
        mock_verify_token.side_effect = jwt.PyJWTError("JWT error")
        credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials="any_token")
        
        with pytest.raises(HTTPException) as exc_info:
            get_current_user(credentials, db_session)
        
        assert exc_info.value.status_code == 401
        assert "Could not validate credentials" in exc_info.value.detail
    
    @patch('app.api.deps.verify_token')
    def test_get_current_user_none_payload(self, mock_verify_token, db_session: Session):
        """Test getting current user when verify_token returns None."""
        mock_verify_token.return_value = None
        credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials="any_token")
        
        with pytest.raises(HTTPException) as exc_info:
            get_current_user(credentials, db_session)
        
        assert exc_info.value.status_code == 401
        assert "Could not validate credentials" in exc_info.value.detail
    
    @patch('app.api.deps.verify_token')
    def test_get_current_user_none_sub(self, mock_verify_token, db_session: Session):
        """Test getting current user when payload has None sub."""
        mock_verify_token.return_value = {"sub": None}
        credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials="any_token")
        
        with pytest.raises(HTTPException) as exc_info:
            get_current_user(credentials, db_session)
        
        assert exc_info.value.status_code == 401
        assert "Could not validate credentials" in exc_info.value.detail
    
    @patch('app.api.deps.verify_token')
    def test_get_current_user_missing_sub_key(self, mock_verify_token, db_session: Session):
        """Test getting current user when payload is missing sub key."""
        mock_verify_token.return_value = {"other": "value"}
        credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials="any_token")
        
        with pytest.raises(HTTPException) as exc_info:
            get_current_user(credentials, db_session)
        
        assert exc_info.value.status_code == 401
        assert "Could not validate credentials" in exc_info.value.detail
