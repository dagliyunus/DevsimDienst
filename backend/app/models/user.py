"""
User-related database models.

This module contains models for user management, authentication, and notification settings.
"""

import uuid
from datetime import datetime
from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, Enum, Text
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
import enum

from .base import Base

# =============================================================================
# ENUMERATION DEFINITIONS
# =============================================================================

class UserRole(enum.Enum):
    """
    User role enumeration defining the different types of users in the system.
    
    These roles determine user permissions and access levels within projects.
    """
    team_lead = 'team_lead'           # Can manage team members and project phases
    project_manager = 'project_manager'  # Can manage entire projects and assign tasks
    member = 'member'                 # Regular team member with basic permissions

class NotificationType(enum.Enum):
    """
    Notification types for categorizing different kinds of system notifications.
    
    These help users understand what kind of event triggered the notification.
    """
    task_assignment = 'task_assignment'       # User assigned to a new task
    project_update = 'project_update'         # Project status or details changed
    email_notification = 'email_notification'  # Email-based notification
    team_invitation = 'team_invitation'       # Invitation to join a project team
    task_completed = 'task_completed'         # Task marked as completed
    milestone_reached = 'milestone_reached'   # Project milestone achieved

# =============================================================================
# USER MODELS
# =============================================================================

class User(Base):
    """
    User model representing system users and team members.
    
    This is the central entity that connects to all other models through
    various relationships. Users can own projects, be assigned tasks,
    and participate in team collaborations.
    """
    __tablename__ = "users"
    
    # Primary identifier using UUID for security and scalability
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # User authentication and profile information
    email = Column(String, unique=True, index=True, nullable=False)  # Unique email for login
    name = Column(String, nullable=False)  # Display name for the user
    hashed_password = Column(String, nullable=False)  # Securely hashed password
    role = Column(Enum(UserRole), nullable=False)  # User's system-wide role
    avatar = Column(String, nullable=True)  # Optional profile picture URL

    # Relationship definitions - these create the connections between models
    owned_projects = relationship("Project", back_populates="owner", cascade="all, delete")  # Projects created by this user
    projects = relationship("Project", secondary="project_team", back_populates="team")  # Projects user is a member of
    assigned_tasks = relationship("Task", back_populates="assigned_to", foreign_keys='Task.assigned_to_id')  # Tasks assigned to this user
    notifications = relationship("Notification", back_populates="user", cascade="all, delete")  # User's notifications
    notification_settings = relationship("UserNotificationSettings", back_populates="user", uselist=False, cascade="all, delete")  # User's notification preferences

class UserNotificationSettings(Base):
    """
    User notification preferences and settings.
    
    This model stores each user's preferences for what types of notifications
    they want to receive and how they want to receive them.
    """
    __tablename__ = "user_notification_settings"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)  # Reference to user
    
    # Notification preference flags
    email_notifications = Column(Boolean, default=True)  # Whether to send email notifications
    task_assignments = Column(Boolean, default=True)     # Notify on new task assignments
    project_updates = Column(Boolean, default=True)      # Notify on project changes
    
    # Timestamp fields for tracking changes
    created_at = Column(DateTime, default=datetime.utcnow)  # When settings were created
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)  # Last modification time
    
    # Relationship back to user
    user = relationship("User", back_populates="notification_settings")

class Notification(Base):
    """
    System notifications for users.
    
    This model stores all notifications sent to users about various events
    in the system, such as task assignments, project updates, etc.
    """
    __tablename__ = "notifications"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)  # Target user
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=True, index=True)  # Related project (optional)
    
    # Notification content
    type = Column(Enum(NotificationType), nullable=False)  # Type of notification
    title = Column(String, nullable=False)  # Short notification title
    message = Column(Text, nullable=False)  # Detailed notification message
    
    # Status tracking
    is_read = Column(Boolean, default=False, index=True)  # Whether user has read the notification
    is_email_sent = Column(Boolean, default=False)  # Whether email was sent for this notification
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, index=True)  # When notification was created
    read_at = Column(DateTime, nullable=True)  # When user read the notification
    
    # Relationships
    user = relationship("User", back_populates="notifications")  # User who received the notification
    project = relationship("Project")  # Related project (if any)
