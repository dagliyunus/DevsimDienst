"""
Authentication and JWT Token Management Module

This module handles user authentication using JWT (JSON Web Tokens) and provides
functions for token validation, user retrieval, and authentication dependencies.
It implements OAuth2 password bearer token authentication for secure API access.

The module uses the python-jose library for JWT operations and integrates with
FastAPI's dependency injection system to provide seamless authentication
across all protected endpoints.
"""

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session
from .. import models
from . import database

import os

# OAuth2 password bearer scheme for token-based authentication
# This defines the endpoint where clients can obtain authentication tokens
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/login")  

# JWT configuration from environment variables
SECRET_KEY = os.getenv("SECRET_KEY")  # Secret key for signing JWT tokens
ALGORITHM = os.getenv("ALGORITHM", "HS256")  # JWT signing algorithm (HMAC with SHA-256)

def get_db():
    """
    Database session dependency for authentication operations.
    
    This function creates a new database session for each authentication request
    and ensures it's properly closed when the request completes.
    
    Yields:
        Session: A SQLAlchemy database session for the current request
        
    Note:
        This is a duplicate of the function in database.py, kept here for
        convenience in authentication-related operations.
    """
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_current_user_from_token(token: str, db: Session) -> "models.User":
    """
    Helper function to get user from JWT token without dependency injection.
    
    This function validates a JWT token and retrieves the corresponding user
    from the database. It's used in scenarios where dependency injection
    is not available or when manual token validation is needed.
    
    Args:
        token: JWT token string to validate
        db: Database session for user lookup
        
    Returns:
        models.User: The authenticated user object
        
    Raises:
        HTTPException: 401 if token is invalid or user not found
        
    Note:
        This function performs the same validation as get_current_user but
        can be called directly without FastAPI dependency injection.
        Useful for WebSocket connections or custom authentication flows.
    """
    try:
        # Decode and validate the JWT token
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")  # Extract user ID from token payload
        
        # Check if user ID is present in token
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")
            
    except JWTError:
        # Token is malformed, expired, or invalid
        raise HTTPException(status_code=401, detail="Invalid token")
    
    # Retrieve user from database using the user ID from token
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    
    return user

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> "models.User":
    """
    FastAPI dependency for getting the currently authenticated user.
    
    This function is used as a dependency in FastAPI route decorators to
    automatically authenticate users and provide the user object to endpoint
    functions. It validates JWT tokens and retrieves user information.
    
    Args:
        token: JWT token from Authorization header (injected by OAuth2PasswordBearer)
        db: Database session (injected by FastAPI dependency system)
        
    Returns:
        models.User: The authenticated user object
        
    Raises:
        HTTPException: 401 if authentication fails with proper WWW-Authenticate header
        
    Note:
        This is the primary authentication dependency used throughout the API.
        It automatically handles token extraction from Authorization headers
        and provides standardized error responses for authentication failures.
        
    Example:
        @app.get("/protected")
        def protected_route(current_user: models.User = Depends(get_current_user)):
            return {"message": f"Hello {current_user.name}"}
    """
    # Standardized authentication error response
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},  # Required for OAuth2 compliance
    )
    
    try:
        # Decode and validate the JWT token
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")  # Extract user ID from token payload
        
        # Check if user ID is present in token
        if user_id is None:
            raise credentials_exception
            
    except JWTError:
        # Token is malformed, expired, or invalid
        raise credentials_exception
    
    # Retrieve user from database using the user ID from token
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if user is None:
        raise credentials_exception
    
    return user