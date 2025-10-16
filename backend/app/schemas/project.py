"""
Project-related Pydantic schemas.

This module contains schemas for project management, phases, and subphases.
"""

from typing import Optional, List, TYPE_CHECKING
from datetime import datetime
import uuid
from .base import BaseModel, CamelModel

# Forward reference for SubPhaseCreate

# =============================================================================
# PROJECT SCHEMAS
# =============================================================================

class ProjectBase(CamelModel):
    """Base project schema with common fields."""
    name: str
    description: Optional[str] = None
    status: str = "planning"
    is_team_project: bool = False

class TeamMemberIn(BaseModel):
    """Schema for team member input."""
    user_id: uuid.UUID
    role: str = "member"

class ProjectCreate(ProjectBase):
    """Schema for project creation."""
    team_role: Optional[str] = None
    phases: Optional[List['PhaseCreate']] = None

class ProjectOut(ProjectBase):
    """Schema for project output with full details."""
    id: uuid.UUID
    owner_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    owner: Optional[dict] = None
    team: Optional[List[dict]] = None
    tasks: Optional[List[dict]] = None
    phases: Optional[List[dict]] = None

# =============================================================================
# PHASE SCHEMAS
# =============================================================================

class PhaseBase(CamelModel):
    """Base phase schema with common fields."""
    name: str
    description: Optional[str] = None
    order: int
    status: str = "pending"

class PhaseCreate(PhaseBase):
    """Schema for phase creation."""
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    sub_phases: Optional[List['SubPhaseCreate']] = None

class PhaseUpdate(CamelModel):
    """Schema for phase updates."""
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None

class PhaseOut(PhaseBase):
    """Schema for phase output with full details."""
    id: uuid.UUID
    project_id: uuid.UUID
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    subphases: Optional[List[dict]] = None
    tasks: Optional[List[dict]] = None

# =============================================================================
# SUBPHASE SCHEMAS
# =============================================================================

class SubPhaseBase(CamelModel):
    """Base subphase schema with common fields."""
    name: str
    description: Optional[str] = None
    order: int
    status: str = "pending"

class SubPhaseCreate(SubPhaseBase):
    """Schema for subphase creation."""
    pass

class SubPhaseUpdate(CamelModel):
    """Schema for subphase updates."""
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None

class SubPhaseOut(SubPhaseBase):
    """Schema for subphase output with full details."""
    id: uuid.UUID
    phase_id: uuid.UUID
    tasks: Optional[List[dict]] = None
