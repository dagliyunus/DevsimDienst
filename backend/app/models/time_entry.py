"""
Time tracking database models.

This module contains models for time tracking, billing, and audit logging.
"""

import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey, Boolean, Integer, Text, Index, Numeric
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID, JSON
import enum

from .base import Base

# =============================================================================
# TIME TRACKING MODELS
# =============================================================================

class TimeEntry(Base):
    """
    Time entry model for tracking time spent on tasks.
    
    This model allows users to log time spent working on specific tasks,
    enabling time tracking, productivity analysis, and billing capabilities.
    """
    __tablename__ = "time_entries"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Relationships
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)  # User logging time
    task_id = Column(UUID(as_uuid=True), ForeignKey("tasks.id"), nullable=False, index=True)  # Task being worked on
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False, index=True)  # Project context
    
    # Time tracking information
    start_time = Column(DateTime, nullable=False)  # When work started
    end_time = Column(DateTime, nullable=True)  # When work ended (null if ongoing)
    duration_minutes = Column(Numeric(10, 2), nullable=True)  # Calculated duration in minutes
    duration_seconds = Column(Integer, nullable=True)  # Calculated duration in seconds for precision
    description = Column(Text, nullable=True)  # Optional description of work done
    
    # Billing and categorization
    is_billable = Column(Boolean, default=True)  # Whether this time is billable
    hourly_rate = Column(Numeric(10, 2), nullable=True)  # Hourly rate for billing calculations
    
    # Approval workflow
    status = Column(String, default="pending")  # pending, approved, rejected
    approved_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)  # Who approved/rejected
    approved_at = Column(DateTime, nullable=True)  # When it was approved/rejected
    approval_notes = Column(Text, nullable=True)  # Notes from approver
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow())  # When entry was created
    updated_at = Column(DateTime, default=datetime.utcnow(), onupdate=datetime.utcnow())  # Last modification time
    
    # Relationships
    user = relationship("User", foreign_keys=[user_id])  # User who logged the time
    approved_by = relationship("User", foreign_keys=[approved_by_id])  # User who approved/rejected
    task = relationship("Task", back_populates="time_entries")  # Task being worked on
    project = relationship("Project")  # Project context
    
    # Database indexes for performance optimization
    __table_args__ = (
        Index('ix_time_entries_user_date', 'user_id', 'start_time'),  # For user time reports
        Index('ix_time_entries_task', 'task_id', 'start_time'),  # For task time reports
        Index('ix_time_entries_project', 'project_id', 'start_time'),  # For project time reports
    )

class TimeEntryAuditLog(Base):
    """
    Audit log for time entry changes for compliance and security.
    
    This model tracks all changes to time entries including who made the change,
    when it was made, what was changed, and the reason for the change.
    """
    __tablename__ = "time_entry_audit_logs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Audit information
    time_entry_id = Column(UUID(as_uuid=True), ForeignKey("time_entries.id"), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)  # User who made the change
    action = Column(String, nullable=False)  # create, update, delete, approve, reject
    change_reason = Column(Text, nullable=True)  # Reason for the change
    
    # Change details (JSON)
    old_values = Column(JSON, nullable=True)  # Previous values
    new_values = Column(JSON, nullable=True)  # New values
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow())
    
    # Relationships
    time_entry = relationship("TimeEntry")
    user = relationship("User")
