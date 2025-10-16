"""
User service for user management business logic.

This module handles all user-related business operations including
authentication, user creation, and profile management.
"""

from sqlalchemy.orm import Session
from typing import Optional, List
from passlib.context import CryptContext

from .base import BaseService
from ..models import User, UserNotificationSettings
from ..schemas import UserCreate, UserOut, UserNotificationSettingsCreate

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class UserService(BaseService[User, UserCreate, UserOut]):
    """
    User service implementing business logic for user management.
    
    This service handles user authentication, registration, profile management,
    and user-related business rules.
    """
    
    def __init__(self):
        super().__init__(User)
    
    def get_by_field(self, db: Session, field: str, value: str) -> Optional[User]:
        """Get user by any field."""
        return db.query(self.model).filter(getattr(self.model, field) == value).first()
    
    def get_by_email(self, db: Session, email: str) -> Optional[User]:
        """
        Get user by email address.
        
        Args:
            db: Database session
            email: User email address
            
        Returns:
            User instance or None if not found
        """
        return self.get_by_field(db, "email", email)
    
    def create_user(self, db: Session, *, user_in: UserCreate) -> User:
        """
        Create a new user with hashed password.
        
        Args:
            db: Database session
            user_in: User creation data
            
        Returns:
            Created user instance
            
        Raises:
            ValueError: If email already exists
        """
        # Check if user already exists
        existing_user = self.get_by_email(db, user_in.email)
        if existing_user:
            raise ValueError("Email already registered")
        
        # Hash password
        hashed_password = pwd_context.hash(user_in.password)
        
        # Create user
        user_data = user_in.model_dump()
        user_data["hashed_password"] = hashed_password
        del user_data["password"]  # Remove plain password
        
        db_user = User(**user_data)
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
        
        # Create default notification settings
        self._create_default_notification_settings(db, db_user.id)
        
        return db_user
    
    def authenticate(self, db: Session, *, email: str, password: str) -> Optional[User]:
        """
        Authenticate user with email and password.
        
        Args:
            db: Database session
            email: User email
            password: Plain text password
            
        Returns:
            User instance if authentication successful, None otherwise
        """
        user = self.get_by_email(db, email)
        if not user:
            return None
        
        if not self.verify_password(password, user.hashed_password):
            return None
        
        return user
    
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """
        Verify password against hash.
        
        Args:
            plain_password: Plain text password
            hashed_password: Hashed password from database
            
        Returns:
            True if password matches, False otherwise
        """
        return pwd_context.verify(plain_password, hashed_password)
    
    def update_password(self, db: Session, *, user: User, new_password: str) -> User:
        """
        Update user password.
        
        Args:
            db: Database session
            user: User instance
            new_password: New plain text password
            
        Returns:
            Updated user instance
        """
        hashed_password = pwd_context.hash(new_password)
        user.hashed_password = hashed_password
        db.add(user)
        db.commit()
        db.refresh(user)
        return user
    
    def get_active_users(self, db: Session) -> List[User]:
        """
        Get all active users.
        
        Args:
            db: Database session
            
        Returns:
            List of active users
        """
        # For now, all users are considered active
        # This can be extended with an is_active field
        return db.query(User).all()
    
    def search_users(self, db: Session, *, query: str, limit: int = 10) -> List[User]:
        """
        Search users by name or email.
        
        Args:
            db: Database session
            query: Search query
            limit: Maximum results
            
        Returns:
            List of matching users
        """
        return db.query(User).filter(
            (User.name.ilike(f"%{query}%")) | 
            (User.email.ilike(f"%{query}%"))
        ).limit(limit).all()
    
    def _create_default_notification_settings(self, db: Session, user_id: str) -> UserNotificationSettings:
        """
        Create default notification settings for a new user.
        
        Args:
            db: Database session
            user_id: User ID
            
        Returns:
            Created notification settings
        """
        settings = UserNotificationSettings(
            user_id=user_id,
            email_notifications=True,
            task_assignments=True,
            project_updates=True
        )
        db.add(settings)
        db.commit()
        db.refresh(settings)
        return settings

# Create service instance
user_service = UserService()
