"""
Chat-related database models.

This module contains models for team communication and file attachments.
"""

import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey, Integer, Text, Index, Enum, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
import enum

from .base import Base

# =============================================================================
# ENUMERATION DEFINITIONS
# =============================================================================

class MessageType(enum.Enum):
    """
    Chat message types for distinguishing between different kinds of messages.
    
    This helps with message filtering and UI rendering.
    """
    message = 'message'       # Regular user message
    system = 'system'         # System-generated notification
    ai_response = 'ai_response'  # AI assistant response

# =============================================================================
# CHAT MODELS
# =============================================================================

class ChatMessage(Base):
    """
    Chat message model for project team communication.
    
    This model stores messages exchanged between team members within projects.
    It supports different message types and can include mentions and attachments.
    """
    __tablename__ = "chat_messages"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Message context
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False, index=True)  # Project where message was sent
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)  # User who sent the message
    
    # Message content
    content = Column(Text, nullable=False)  # Message text content
    timestamp = Column(DateTime, default=datetime.utcnow)  # When message was sent
    type = Column(Enum(MessageType), nullable=False, default=MessageType.message)  # Type of message
    
    # Additional features
    mentions = Column(Text, nullable=True)  # JSON array of mentioned user IDs for notifications
    attachments = Column(Text, nullable=True)  # JSON array of file attachment information

    # Relationships
    user = relationship("User")  # Message sender
    project = relationship("Project", back_populates="chat_messages")  # Project where message was sent
    
    # Database indexes for performance
    __table_args__ = (
        Index('ix_chat_messages_project_timestamp', 'project_id', 'timestamp'),  # Index for chronological message retrieval
    )

class ChatAttachment(Base):
    """
    Chat attachment model for file uploads in chat messages.
    
    This model tracks files uploaded and shared in project chat messages,
    including metadata about the files and security information.
    """
    __tablename__ = "chat_attachments"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    message_id = Column(UUID(as_uuid=True), ForeignKey("chat_messages.id"), nullable=False)  # Associated chat message
    
    # File information
    filename = Column(String, nullable=False)  # System-generated filename for storage
    original_filename = Column(String, nullable=False)  # Original filename as uploaded by user
    file_path = Column(String, nullable=False)  # Path to file in storage system
    file_size = Column(Integer, nullable=False)  # File size in bytes
    mime_type = Column(String, nullable=False)  # MIME type for proper file handling
    
    # Security and access control
    is_public = Column(Boolean, default=False)  # Whether file is publicly accessible
    access_token = Column(String, nullable=True)  # Token for secure file access
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)  # When file was uploaded
    
    # Relationships
    message = relationship("ChatMessage")  # Associated chat message
