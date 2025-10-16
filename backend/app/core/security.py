"""
Security and Authorization Module

This module handles all security-related functionality including user authentication,
role-based access control (RBAC), project membership validation, and permission checking.
It provides functions to ensure users have appropriate access levels for different
operations within the project management system.

The module implements a hierarchical permission system where users can have
system-wide roles and project-specific roles, with project-specific roles
taking precedence over system roles for project-related operations.
"""

from fastapi import HTTPException, Depends
from sqlalchemy.orm import Session
from .. import models
from .database import SessionLocal
from typing import Optional
from uuid import UUID
import os
from datetime import datetime, timedelta
import jwt
from passlib.context import CryptContext

# Get SECRET_KEY from environment variables for JWT token operations
# This key is used for signing and verifying authentication tokens
SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """
    Create a JWT access token.
    
    Args:
        data: Data to encode in the token
        expires_delta: Optional expiration time
        
    Returns:
        Encoded JWT token
    """
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def verify_token(token: str):
    """
    Verify and decode a JWT token.
    
    Args:
        token: JWT token to verify
        
    Returns:
        Decoded token payload or None if invalid
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except jwt.PyJWTError:
        return None

def get_password_hash(password: str) -> str:
    """
    Hash a password using bcrypt.
    
    Args:
        password: Plain text password
        
    Returns:
        Hashed password
    """
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a password against its hash.
    
    Args:
        plain_password: Plain text password
        hashed_password: Hashed password
        
    Returns:
        True if password matches, False otherwise
    """
    return pwd_context.verify(plain_password, hashed_password)

def get_db():
    """
    Database session dependency for FastAPI endpoints.
    
    This function creates a new database session for each request and ensures
    it's properly closed when the request completes, even if an error occurs.
    
    Yields:
        Session: A SQLAlchemy database session for the current request
        
    Note:
        This is a duplicate of the function in database.py, kept here for
        convenience in security-related operations.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_user_project_role(db: Session, project_id: UUID, user_id: UUID) -> Optional[str]:
    """
    Get user's role in a specific project from the project_team association table.
    
    This function queries the many-to-many relationship table to determine
    what role a user has within a specific project. This is different from
    the user's system-wide role and takes precedence for project operations.
    
    Args:
        db: Database session for querying
        project_id: UUID of the project to check
        user_id: UUID of the user to check
        
    Returns:
        str: The user's role in the project (team_lead, project_manager, member)
             or None if the user is not a member of the project
             
    Note:
        This function only checks project team membership, not project ownership.
        Project owners have implicit full access regardless of team membership.
    """
    # Query the project_team association table for user membership
    membership = db.query(models.project_team).filter(
        models.project_team.c.project_id == str(project_id),  # Convert UUID to string for comparison
        models.project_team.c.user_id == str(user_id)
    ).first()
    
    # Return the role value if membership exists, otherwise None
    return membership.role.value if membership else None

def require_membership(db: Session, project_id: UUID, user: "models.User") -> str:
    """
    Ensure user is a member of the project and return their role.
    
    This function validates that a user has access to a specific project.
    It first checks if the user is the project owner, then checks team membership.
    If the user has no access, it raises an HTTP 403 Forbidden exception.
    
    Args:
        db: Database session for querying
        project_id: UUID of the project to check access for
        user: User model instance to check permissions for
        
    Returns:
        str: The user's role in the project ("owner", "team_lead", "project_manager", "member")
        
    Raises:
        HTTPException: 404 if project not found, 403 if user is not a member
        
    Note:
        Project owners have full access regardless of team membership status.
        This function is commonly used as a prerequisite for project operations.
    """
    # First, verify the project exists
    project = db.query(models.Project).filter(models.Project.id == str(project_id)).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Check if user is the project owner (highest privilege level)
    if project.owner_id == user.id:
        return "owner"  # Owner has full access to all project operations
    
    # If not owner, check project team membership
    role = get_user_project_role(db, project_id, user.id)
    if not role:
        raise HTTPException(status_code=403, detail="Not a member of this project")
    
    return role

def require_lead_role(db: Session, project_id: UUID, user: "models.User") -> str:
    """
    Ensure user has lead role (owner, team_lead, or project_manager) in the project.
    
    This function validates that a user has leadership permissions within a project.
    Leadership roles can perform administrative actions like managing team members,
    creating phases, and assigning tasks to other users.
    
    Args:
        db: Database session for querying
        project_id: UUID of the project to check leadership for
        user: User model instance to check permissions for
        
    Returns:
        str: The user's leadership role in the project
        
    Raises:
        HTTPException: 403 if user does not have leadership permissions
        
    Note:
        Leadership roles include: owner, team_lead, project_manager
        If no project-specific role is found, falls back to system-wide role
        for users with global leadership permissions.
    """
    # First ensure user is a member of the project
    role = require_membership(db, project_id, user)
    
    # Project owners always have leadership access
    if role == "owner":
        return role
    
    # Check if user has project-specific leadership role
    if role in ["team_lead", "project_manager"]:
        return role
    
    # Fallback to global user role if no project-specific role found
    # This allows system-wide leaders to have project leadership access
    if user.role in [models.UserRole.team_lead, models.UserRole.project_manager]:
        return user.role.value
    
    # User does not have leadership permissions
    raise HTTPException(status_code=403, detail="Lead role required")

def is_lead_role(role: str) -> bool:
    """
    Check if a role is considered a leadership role.
    
    This utility function determines whether a given role string
    represents a leadership position that can perform administrative actions.
    
    Args:
        role: Role string to check (e.g., "owner", "team_lead", "member")
        
    Returns:
        bool: True if the role is a leadership role, False otherwise
        
    Note:
        Leadership roles can perform administrative actions like:
        - Managing team members
        - Creating and modifying project phases
        - Assigning tasks to other users
        - Approving join requests
    """
    return role in ["owner", "team_lead", "project_manager"]

def is_lead_user(user: "models.User") -> bool:
    """
    Check if user has a global leadership role.
    
    This utility function checks the user's system-wide role to determine
    if they have global leadership permissions across all projects.
    
    Args:
        user: User model instance to check
        
    Returns:
        bool: True if user has a global leadership role, False otherwise
        
    Note:
        Global leadership roles provide elevated permissions across the system,
        but project-specific roles still take precedence for individual projects.
        This is useful for system administration and cross-project operations.
    """
    return user.role in [models.UserRole.team_lead, models.UserRole.project_manager]

def require_time_tracking_permission(db: Session, project_id: UUID, user: "models.User", action: str = "view") -> str:
    """
    Ensure user has appropriate permissions for time tracking operations.
    
    This function implements role-based access control for time tracking:
    - VIEW: All project members can view time entries
    - CREATE: All project members can create their own time entries
    - UPDATE: Users can update their own entries, leads can update any entry
    - DELETE: Only leads can delete time entries
    - APPROVE: Only leads can approve/reject time entries
    
    Args:
        db: Database session for querying
        project_id: UUID of the project
        user: User model instance
        action: Action being performed ("view", "create", "update", "delete", "approve")
        
    Returns:
        str: The user's role in the project
        
    Raises:
        HTTPException: 403 if user lacks required permissions
    """
    # First ensure user is a member of the project
    role = require_membership(db, project_id, user)
    
    # Project owners have full access
    if role == "owner":
        return role
    
    # All members can view and create time entries
    if action in ["view", "create"]:
        return role
    
    # For delete/approve, require leadership role
    if action in ["delete", "approve"]:
        if role in ["team_lead", "project_manager"]:
            return role
        else:
            raise HTTPException(
                status_code=403, 
                detail=f"{action.title()} permission requires team lead or project manager role"
            )
    
    # For update, we'll check ownership in the endpoint itself
    if action == "update":
        return role
    
    return role

def can_modify_time_entry(db: Session, time_entry: "models.TimeEntry", user: "models.User") -> bool:
    """
    Check if user can modify a specific time entry.
    
    Users can modify their own time entries, and leads can modify any entry.
    
    Args:
        db: Database session for querying
        time_entry: TimeEntry model instance
        user: User model instance
        
    Returns:
        bool: True if user can modify the entry, False otherwise
    """
    # User can always modify their own entries
    if time_entry.user_id == user.id:
        return True
    
    # Check if user is a lead in the project
    try:
        role = require_lead_role(db, time_entry.project_id, user)
        return role in ["owner", "team_lead", "project_manager"]
    except HTTPException:
        return False

def validate_time_entry_duration(duration_minutes: float, max_hours: float = 24.0) -> bool:
    """
    Validate time entry duration for reasonableness.
    
    Args:
        duration_minutes: Duration in minutes
        max_hours: Maximum allowed hours per entry (default 24)
        
    Returns:
        bool: True if duration is reasonable, False otherwise
    """
    duration_hours = duration_minutes / 60.0
    return 0 <= duration_hours <= max_hours

def log_time_tracking_audit(
    db: Session, 
    user_id: UUID, 
    action: str, 
    time_entry_id: UUID, 
    project_id: UUID,
    details: dict = None
):
    """
    Log time tracking audit events for compliance and security.
    
    Args:
        db: Database session
        user_id: ID of user performing the action
        action: Action performed (create, update, delete, approve)
        time_entry_id: ID of the time entry
        project_id: ID of the project
        details: Additional details about the action
    """
    # This would create an audit log entry
    # For now, we'll just print to console, but in production this should
    # be stored in a dedicated audit log table
    print(f"AUDIT: User {user_id} performed {action} on time entry {time_entry_id} in project {project_id}")
    if details:
        print(f"AUDIT DETAILS: {details}")
