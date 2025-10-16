"""
Time tracking related Pydantic schemas.

This module contains schemas for time tracking, billing, and time entry management.
"""

from typing import Optional
from datetime import datetime
import uuid
from .base import BaseModel, CamelModel

# =============================================================================
# TIME ENTRY SCHEMAS
# =============================================================================

class TimeEntryBase(CamelModel):
    """Base time entry schema with common fields."""
    start_time: datetime
    end_time: Optional[datetime] = None
    duration_minutes: Optional[float] = None
    duration_seconds: Optional[int] = None
    description: Optional[str] = None
    is_billable: bool = True
    hourly_rate: Optional[float] = None

class TimeEntryCreate(CamelModel):
    """Schema for time entry creation."""
    start_time: datetime
    end_time: Optional[datetime] = None
    duration_seconds: Optional[int] = None
    description: Optional[str] = None
    is_billable: bool = True
    hourly_rate: Optional[float] = None

class TimeEntryUpdate(CamelModel):
    """Schema for time entry updates."""
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    duration_seconds: Optional[int] = None
    duration_minutes: Optional[float] = None
    description: Optional[str] = None
    is_billable: Optional[bool] = None
    hourly_rate: Optional[float] = None

class TimeEntryOut(TimeEntryBase):
    """Schema for time entry output with full details."""
    id: uuid.UUID
    user_id: uuid.UUID
    task_id: uuid.UUID
    project_id: uuid.UUID
    status: str = "pending"
    approved_by_id: Optional[uuid.UUID] = None
    approved_at: Optional[datetime] = None
    approval_notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime

class TimeEntryApproval(CamelModel):
    """Schema for time entry approval/rejection."""
    status: str  # "approved" or "rejected"
    notes: Optional[str] = None

class TimeEntrySummary(CamelModel):
    """Schema for time entry summary data."""
    total_entries: int
    total_minutes: float
    billable_minutes: float
    total_hours: float
    billable_hours: float
    average_session_minutes: float
