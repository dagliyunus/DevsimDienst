"""
Invitation-related Pydantic schemas.

This module contains schemas for project invitations and join requests.
"""

from typing import Optional
from datetime import datetime
import uuid
from .base import BaseModel, CamelModel

# =============================================================================
# INVITATION SCHEMAS
# =============================================================================

class InvitationCreate(CamelModel):
    """Schema for creating project invitations."""
    email: str
    role: str = "member"
    message: Optional[str] = None

class InvitationOut(CamelModel):
    """Schema for invitation output with full details."""
    id: uuid.UUID
    project_id: uuid.UUID
    invited_user_id: uuid.UUID
    invited_by_id: uuid.UUID
    message: Optional[str] = None
    role: str
    status: str = "pending"
    created_at: datetime
    updated_at: datetime
    expires_at: Optional[datetime] = None
    accepted_at: Optional[datetime] = None
    declined_at: Optional[datetime] = None
    project: Optional[dict] = None
    invited_by: Optional[dict] = None

class InvitationResponse(CamelModel):
    """Schema for responding to invitations."""
    action: str  # "accept" or "decline"

# =============================================================================
# PROJECT INVITATION SCHEMAS (Legacy compatibility)
# =============================================================================

class ProjectInvitationCreate(InvitationCreate):
    """Legacy schema for project invitation creation."""
    pass

class ProjectInvitationUpdate(CamelModel):
    """Schema for updating project invitations."""
    status: Optional[str] = None
    message: Optional[str] = None

class ProjectInvitationOut(InvitationOut):
    """Legacy schema for project invitation output."""
    pass

# =============================================================================
# JOIN REQUEST SCHEMAS
# =============================================================================

class JoinRequestCreate(CamelModel):
    """Schema for creating join requests."""
    project_id: uuid.UUID
    message: Optional[str] = None

class JoinRequestOut(CamelModel):
    """Schema for join request output with full details."""
    id: uuid.UUID
    user_id: uuid.UUID
    project_id: uuid.UUID
    approved: bool = False
    created_at: datetime
    user: Optional[dict] = None
    project: Optional[dict] = None

# =============================================================================
# TEAM MANAGEMENT SCHEMAS
# =============================================================================

class TeamInvite(CamelModel):
    """Schema for team invitations."""
    email: str
    role: str = "member"

class JoinApproval(CamelModel):
    """Schema for join request approval."""
    user_id: uuid.UUID
    approved: bool

class RoleUpdate(CamelModel):
    """Schema for updating team member roles."""
    role: str
