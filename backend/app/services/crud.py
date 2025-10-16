"""
CRUD (Create, Read, Update, Delete) Operations Module

This module contains basic database operations for user management, including
user creation, retrieval, and password verification. It provides a clean
separation between database operations and business logic.

The module uses SQLAlchemy ORM for database interactions and passlib for
secure password hashing using bcrypt algorithm. This ensures passwords are
stored securely and can be verified efficiently.
"""

from sqlalchemy.orm import Session
from ..models import User
# Import from old schemas.py file until new structure is complete
from .. import schemas
from passlib.context import CryptContext

# Password hashing context using bcrypt algorithm
# bcrypt is a secure hashing algorithm that automatically handles salt generation
# and is resistant to rainbow table attacks and brute force attempts
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def get_user_by_email(db: Session, email: str):
    """
    Retrieve a user from the database by their email address.
    
    This function performs a database query to find a user with the specified
    email address. It's commonly used for user authentication and duplicate
    email checking during registration.
    
    Args:
        db: Database session for querying
        email: Email address to search for
        
    Returns:
        User: User object if found, None otherwise
        
    Note:
        Email addresses are unique in the system, so this function will
        return at most one user. Used primarily for login and registration
        validation.
    """
    return db.query(User).filter(User.email == email).first()

def create_user(db: Session, user: schemas.UserCreate):
    """
    Create a new user in the database with hashed password.
    
    This function takes user registration data, securely hashes the password,
    and creates a new user record in the database. It handles the password
    hashing automatically to ensure security.
    
    Args:
        db: Database session for the operation
        user: UserCreate schema containing user registration data
        
    Returns:
        User: The newly created user object with database-generated fields
        
    Note:
        The password is automatically hashed using bcrypt before storage.
        The function commits the transaction and refreshes the user object
        to include database-generated fields like ID and timestamps.
        
    Raises:
        SQLAlchemy exceptions: If database operation fails (e.g., duplicate email)
    """
    # Hash the plain text password using bcrypt
    # This creates a secure hash that includes salt and can be verified later
    hashed_password = pwd_context.hash(user.password)
    
    # Create new user object with hashed password
    db_user = User(
        email=user.email,
        name=user.name,
        hashed_password=hashed_password,  # Store hashed password, not plain text
        role=user.role,
    )
    
    # Add user to database session and commit the transaction
    db.add(db_user)
    db.commit()
    
    # Refresh the user object to include database-generated fields
    # This ensures the returned object has the ID and timestamps
    db.refresh(db_user)
    
    return db_user

def verify_password(plain_password, hashed_password):
    """
    Verify a plain text password against a hashed password.
    
    This function compares a user-provided plain text password with a stored
    hashed password to determine if they match. It's used during user login
    to authenticate users without storing plain text passwords.
    
    Args:
        plain_password: The plain text password to verify
        hashed_password: The stored hashed password to compare against
        
    Returns:
        bool: True if passwords match, False otherwise
        
    Note:
        This function uses passlib's verify method which automatically handles
        salt extraction and comparison. It's secure against timing attacks
        and provides constant-time comparison.
        
    Example:
        # During login
        user = get_user_by_email(db, email)
        if user and verify_password(password, user.hashed_password):
            # Login successful
            pass
    """
    return pwd_context.verify(plain_password, hashed_password)