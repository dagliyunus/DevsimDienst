"""
Task-related database models.

This module contains models for task management and workflow.
"""

import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey, Enum, Integer, Text, Index
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
import enum

from .base import Base

# =============================================================================
# ENUMERATION DEFINITIONS
# =============================================================================

class TaskStatus(enum.Enum):
    """
    Task status enumeration for the kanban-style task management workflow.
    
    Tasks flow through these states in a typical development workflow.
    """
    todo = 'todo'             # Task is created but not yet started
    in_progress = 'in_progress'  # Task is currently being worked on
    review = 'review'         # Task is completed and awaiting review
    done = 'done'             # Task has been reviewed and approved

class Priority(enum.Enum):
    """
    Task priority levels for organizing and prioritizing work items.
    
    Higher priority tasks should be addressed before lower priority ones.
    """
    low = 'low'               # Low priority, can be addressed later
    medium = 'medium'         # Normal priority, standard workflow
    high = 'high'             # High priority, should be addressed soon
    urgent = 'urgent'         # Critical priority, immediate attention required

# =============================================================================
# TASK MODEL
# =============================================================================

class Task(Base):
    """
    Task model representing individual work items within projects.
    
    Tasks are the smallest unit of work tracking in the system.
    They can be assigned to users and organized within phases and subphases.
    """
    __tablename__ = "tasks"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Task hierarchy - task belongs to a project and optionally to a phase/subphase
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False, index=True)  # Parent project
    phase_id = Column(UUID(as_uuid=True), ForeignKey("phases.id"), nullable=True)  # Optional parent phase
    subphase_id = Column(UUID(as_uuid=True), ForeignKey("subphases.id"), nullable=True)  # Optional parent subphase
    
    # Task information
    title = Column(String, nullable=False)  # Task title
    description = Column(Text, nullable=True)  # Detailed task description
    status = Column(Enum(TaskStatus), nullable=False, default=TaskStatus.todo)  # Current task status
    priority = Column(Enum(Priority), nullable=False, default=Priority.medium)  # Task priority level
    
    # Assignment and timing
    assigned_to_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)  # User assigned to this task
    created_at = Column(DateTime, default=datetime.utcnow)  # When task was created
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)  # Last modification time
    due_date = Column(DateTime, nullable=True)  # Task deadline

    # Relationships
    project = relationship("Project", back_populates="tasks")  # Parent project
    phase = relationship("Phase", back_populates="tasks")  # Parent phase (if any)
    subphase = relationship("SubPhase", back_populates="tasks")  # Parent subphase (if any)
    assigned_to = relationship("User", back_populates="assigned_tasks")  # Assigned user
    time_entries = relationship("TimeEntry", back_populates="task", cascade="all, delete-orphan")  # Time entries for this task
    
    # Database indexes for performance optimization
    __table_args__ = (
        Index('ix_tasks_project_status', 'project_id', 'status'),  # Composite index for filtering tasks by project and status
    )
