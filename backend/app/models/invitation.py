"""
Invitation-related database models.

This module contains models for team invitations and join requests.
"""

import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey, Boolean, Text
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
import enum

from .base import Base

# =============================================================================
# INVITATION MODELS
# =============================================================================

class JoinRequest(Base):
    """
    Join request model for users requesting to join projects.
    
    This model tracks requests from users who want to join project teams.
    Project owners or managers can approve or reject these requests.
    """
    __tablename__ = "join_requests"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)  # User requesting to join
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False)  # Project they want to join
    approved = Column(Boolean, default=False)  # Whether request was approved
    created_at = Column(DateTime, default=datetime.utcnow)  # When request was made

    # Relationships
    user = relationship("User")  # User making the request
    project = relationship("Project")  # Project they want to join

class ProjectInvitation(Base):
    """
    Project invitation model for inviting users to join project teams.
    
    This model tracks invitations sent to users to join project teams.
    Users can accept or decline these invitations.
    """
    __tablename__ = "project_invitations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Invitation details
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False)  # Project being invited to
    invited_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)  # User being invited
    invited_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)  # User sending the invitation
    
    # Invitation content
    message = Column(Text, nullable=True)  # Optional invitation message
    role = Column(String, nullable=False, default="member")  # Role being offered
    
    # Status tracking
    status = Column(String, default="pending")  # pending, accepted, declined, expired
    accepted_at = Column(DateTime, nullable=True)  # When invitation was accepted
    declined_at = Column(DateTime, nullable=True)  # When invitation was declined
    expires_at = Column(DateTime, nullable=True)  # When invitation expires
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)  # When invitation was sent
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)  # Last modification time
    
    # Relationships
    project = relationship("Project")  # Project being invited to
    invited_user = relationship("User", foreign_keys=[invited_user_id])  # User being invited
    invited_by = relationship("User", foreign_keys=[invited_by_id])  # User sending the invitation
