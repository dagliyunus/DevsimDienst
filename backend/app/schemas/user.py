"""
User-related Pydantic schemas.

This module contains schemas for user management, authentication, and notification settings.
"""

from typing import Optional
from datetime import datetime
import uuid
from pydantic import EmailStr
from .base import BaseModel, CamelModel

# =============================================================================
# USER SCHEMAS
# =============================================================================

class UserCreate(CamelModel):
    """Schema for user registration/creation."""
    email: EmailStr
    name: str
    password: str
    role: str = "member"

class UserUpdate(CamelModel):
    """Schema for user updates."""
    email: Optional[EmailStr] = None
    name: Optional[str] = None
    role: Optional[str] = None
    avatar: Optional[str] = None

class UserBase(CamelModel):
    """Base user schema with common fields."""
    id: uuid.UUID
    email: str
    name: str
    role: str
    avatar: Optional[str] = None

class UserOut(UserBase):
    """Schema for user output with full details."""
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

class UserPublic(CamelModel):
    """Public user schema with limited information."""
    id: uuid.UUID
    name: str
    email: str
    avatar: Optional[str] = None

# =============================================================================
# NOTIFICATION SETTINGS SCHEMAS
# =============================================================================

class UserNotificationSettingsCreate(CamelModel):
    """Schema for creating notification settings."""
    email_notifications: bool = True
    task_assignments: bool = True
    project_updates: bool = True

class UserNotificationSettingsUpdate(CamelModel):
    """Schema for updating notification settings."""
    email_notifications: Optional[bool] = None
    task_assignments: Optional[bool] = None
    project_updates: Optional[bool] = None

class UserNotificationSettingsOut(CamelModel):
    """Schema for notification settings output."""
    id: uuid.UUID
    user_id: uuid.UUID
    email_notifications: bool
    task_assignments: bool
    project_updates: bool
    created_at: datetime
    updated_at: datetime
