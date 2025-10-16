"""
Notification-related Pydantic schemas.

This module contains schemas for system notifications and notification settings.
"""

from typing import Optional
from datetime import datetime
import uuid
from .base import BaseModel, CamelModel

# =============================================================================
# NOTIFICATION SCHEMAS
# =============================================================================

class NotificationCreate(CamelModel):
    """Schema for notification creation."""
    user_id: uuid.UUID
    project_id: Optional[uuid.UUID] = None
    type: str
    title: str
    message: str

class NotificationOut(CamelModel):
    """Schema for notification output with full details."""
    id: uuid.UUID
    user_id: uuid.UUID
    project_id: Optional[uuid.UUID] = None
    type: str
    title: str
    message: str
    is_read: bool = False
    is_email_sent: bool = False
    created_at: datetime
    read_at: Optional[datetime] = None

# =============================================================================
# NOTIFICATION SETTINGS SCHEMAS
# =============================================================================

class NotificationSettingsCreate(CamelModel):
    """Schema for creating notification settings."""
    email_notifications: bool = True
    task_assignments: bool = True
    project_updates: bool = True

class NotificationSettingsOut(CamelModel):
    """Schema for notification settings output."""
    id: uuid.UUID
    user_id: uuid.UUID
    email_notifications: bool
    task_assignments: bool
    project_updates: bool
    created_at: datetime
    updated_at: datetime
