"""
Task-related Pydantic schemas.

This module contains schemas for task management and workflow.
"""

from typing import Optional
from datetime import datetime
import uuid
from .base import BaseModel, CamelModel

# =============================================================================
# TASK SCHEMAS
# =============================================================================

class TaskBase(CamelModel):
    """Base task schema with common fields."""
    title: str
    description: Optional[str] = None
    status: str = "todo"
    priority: str = "medium"
    due_date: Optional[datetime] = None

class TaskCreate(TaskBase):
    """Schema for task creation."""
    assigned_to_id: Optional[uuid.UUID] = None
    phase_id: Optional[uuid.UUID] = None
    subphase_id: Optional[uuid.UUID] = None

class TaskUpdate(CamelModel):
    """Schema for task updates."""
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    priority: Optional[str] = None
    assigned_to_id: Optional[uuid.UUID] = None
    phase_id: Optional[uuid.UUID] = None
    subphase_id: Optional[uuid.UUID] = None
    due_date: Optional[datetime] = None

class TaskOut(TaskBase):
    """Schema for task output with full details."""
    id: uuid.UUID
    project_id: uuid.UUID
    phase_id: Optional[uuid.UUID] = None
    subphase_id: Optional[uuid.UUID] = None
    assigned_to_id: Optional[uuid.UUID] = None
    created_at: datetime
    updated_at: datetime
    assigned_to: Optional[dict] = None
