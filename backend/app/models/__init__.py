# Models module - imports all database models

from .base import Base
from .user import User, UserNotificationSettings, UserRole, NotificationType
from .project import Project, Phase, SubPhase, ProjectTeamRole, ProjectStatus, PhaseStatus
from .task import Task, TaskStatus, Priority
from .time_entry import TimeEntry, TimeEntryAuditLog
from .chat import ChatMessage, ChatAttachment, MessageType
from .user import Notification
from .invitation import ProjectInvitation, JoinRequest
from .scaffolding import ScaffoldingSession

# Association tables
from .project import project_team

__all__ = [
    "Base",
    "User",
    "UserNotificationSettings",
    "UserRole",
    "NotificationType",
    "Project",
    "Phase",
    "SubPhase",
    "ProjectTeamRole",
    "ProjectStatus",
    "PhaseStatus",
    "Task",
    "TaskStatus",
    "Priority",
    "TimeEntry",
    "TimeEntryAuditLog",
    "ChatMessage",
    "ChatAttachment",
    "MessageType",
    "Notification",
    "ProjectInvitation",
    "JoinRequest",
    "ScaffoldingSession",
    "project_team"
]
