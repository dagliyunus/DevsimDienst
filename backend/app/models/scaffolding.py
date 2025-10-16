"""
AI scaffolding database models.

This module contains models for AI-assisted project creation and scaffolding sessions.
"""

import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey, Boolean, Integer, Text
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID

from .base import Base

# =============================================================================
# SCAFFOLDING MODELS
# =============================================================================

class ScaffoldingSession(Base):
    """
    AI scaffolding session model for tracking AI-assisted project creation.
    
    This model tracks sessions where users are guided through project creation
    using AI assistance, storing their answers and progress through the process.
    """
    __tablename__ = "scaffolding_sessions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)  # User creating the project
    
    # Session information
    project_name = Column(String, nullable=False)  # Name of the project being created
    current_step = Column(Integer, default=0)  # Current step in the scaffolding process
    answers = Column(Text, nullable=True)  # JSON string containing user's answers to scaffolding questions
    completed = Column(Boolean, default=False)  # Whether the scaffolding process is complete
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)  # When session was started
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)  # Last activity time

    # Relationships
    user = relationship("User")  # User creating the project
