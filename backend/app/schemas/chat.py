"""
Chat-related Pydantic schemas.

This module contains schemas for team communication and chat messages.
"""

from typing import Optional, List
from datetime import datetime
import uuid
from .base import BaseModel, CamelModel

# =============================================================================
# CHAT MESSAGE SCHEMAS
# =============================================================================

class ChatMessageBase(CamelModel):
    """Base chat message schema with common fields."""
    content: str
    type: str = "message"

class ChatMessageCreate(CamelModel):
    """Schema for chat message creation."""
    content: str
    type: str = "message"
    mentions: Optional[List[uuid.UUID]] = None

class ChatMessageOut(ChatMessageBase):
    """Schema for chat message output with full details."""
    id: uuid.UUID
    project_id: uuid.UUID
    user_id: uuid.UUID
    timestamp: datetime
    mentions: Optional[str] = None
    attachments: Optional[str] = None
    user: Optional[dict] = None
