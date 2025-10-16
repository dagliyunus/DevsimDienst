"""
Project-related database models.

This module contains models for project management, phases, subphases, and team relationships.
"""

import uuid
from datetime import datetime
from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, Enum, Integer, Text, Index, Table
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
import enum

from .base import Base

# =============================================================================
# ENUMERATION DEFINITIONS
# =============================================================================

class ProjectStatus(enum.Enum):
    """
    Project status enumeration tracking the lifecycle of projects.
    
    Projects progress through these states from initial planning to completion.
    """
    planning = 'planning'     # Initial project setup and planning phase
    active = 'active'         # Project is currently being worked on
    on_hold = 'on_hold'       # Project temporarily paused
    completed = 'completed'   # Project finished successfully

class PhaseStatus(enum.Enum):
    """
    Phase status enumeration for tracking individual project phases.
    
    Each project phase can be in one of these states, independent of other phases.
    """
    pending = 'pending'       # Phase is planned but not yet started
    active = 'active'         # Phase is currently being worked on
    completed = 'completed'   # Phase has been finished

class ProjectTeamRole(enum.Enum):
    """
    Role enumeration for team members within a specific project.
    
    These roles can be different from the user's system-wide role and
    are specific to their participation in a particular project.
    """
    team_lead = 'team_lead'           # Leads the team for this specific project
    project_manager = 'project_manager'  # Manages this specific project
    member = 'member'                 # Regular team member for this project

# =============================================================================
# ASSOCIATION TABLES
# =============================================================================

# Association table for many-to-many relationship between projects and users
project_team = Table(
    "project_team",
    Base.metadata,
    Column("project_id", UUID(as_uuid=True), ForeignKey("projects.id"), primary_key=True),  # Project reference
    Column("user_id", UUID(as_uuid=True), ForeignKey("users.id"), primary_key=True),  # User reference
    Column("role", Enum(ProjectTeamRole), nullable=False, default=ProjectTeamRole.member),  # User's role in this project
    Index('ix_project_team_project_user', 'project_id', 'user_id')  # Composite index for performance
)

# =============================================================================
# PROJECT MODELS
# =============================================================================

class Project(Base):
    """
    Project model representing the main organizational unit.
    
    Projects are the top-level containers that organize teams, tasks, and phases.
    Each project has an owner and can have multiple team members with different roles.
    """
    __tablename__ = "projects"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Project information
    name = Column(String, nullable=False)  # Project name
    description = Column(Text, nullable=True)  # Detailed project description
    status = Column(Enum(ProjectStatus), nullable=False, default=ProjectStatus.planning)  # Current project status
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)  # When project was created
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)  # Last modification time
    
    # Ownership and team settings
    owner_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)  # Project owner
    is_team_project = Column(Boolean, default=False)  # Whether this is a team project or individual

    # Relationships
    owner = relationship("User", back_populates="owned_projects")  # Project owner
    phases = relationship("Phase", back_populates="project", cascade="all, delete-orphan")  # Project phases
    team = relationship("User", secondary=project_team, back_populates="projects")  # Team members (many-to-many)
    tasks = relationship("Task", back_populates="project", cascade="all, delete-orphan")  # Project tasks
    chat_messages = relationship("ChatMessage", back_populates="project", cascade="all, delete-orphan")  # Project chat
    notifications = relationship("Notification", back_populates="project")  # Project-related notifications

class Phase(Base):
    """
    Phase model representing major project milestones or stages.
    
    Phases are used to organize project work into logical stages.
    Each phase can contain multiple subphases and tasks.
    """
    __tablename__ = "phases"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False, index=True)  # Parent project
    
    # Phase information
    name = Column(String, nullable=False)  # Phase name
    description = Column(Text, nullable=True)  # Phase description
    order = Column(Integer, nullable=False)  # Display order within project
    status = Column(Enum(PhaseStatus), nullable=False, default=PhaseStatus.pending)  # Current phase status
    
    # Timeline information
    start_date = Column(DateTime, nullable=True)  # When phase started
    end_date = Column(DateTime, nullable=True)  # When phase is expected to end

    # Relationships
    project = relationship("Project", back_populates="phases")  # Parent project
    subphases = relationship("SubPhase", back_populates="phase", cascade="all, delete-orphan")  # Child subphases
    tasks = relationship("Task", back_populates="phase")  # Tasks in this phase

class SubPhase(Base):
    """
    SubPhase model for breaking down phases into smaller, manageable units.
    
    Subphases provide an additional level of organization within phases,
    allowing for more granular project management.
    """
    __tablename__ = "subphases"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    phase_id = Column(UUID(as_uuid=True), ForeignKey("phases.id"), nullable=False)  # Parent phase
    
    # Subphase information
    name = Column(String, nullable=False)  # Subphase name
    description = Column(Text, nullable=True)  # Subphase description
    order = Column(Integer, nullable=False)  # Display order within phase
    status = Column(Enum(PhaseStatus), nullable=False, default=PhaseStatus.pending)  # Current subphase status

    # Relationships
    phase = relationship("Phase", back_populates="subphases")  # Parent phase
    tasks = relationship("Task", back_populates="subphase")  # Tasks in this subphase
