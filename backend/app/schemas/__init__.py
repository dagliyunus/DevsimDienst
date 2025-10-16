# Schemas module - imports all Pydantic schemas

from .base import BaseModel, CamelModel
from .user import (
    UserCreate, UserUpdate, UserBase, UserOut, UserPublic, 
    UserNotificationSettingsCreate, UserNotificationSettingsUpdate, UserNotificationSettingsOut
)
from .project import (
    ProjectCreate, ProjectOut, ProjectBase, TeamMemberIn,
    PhaseCreate, PhaseUpdate, PhaseOut, PhaseBase,
    SubPhaseCreate, SubPhaseUpdate, SubPhaseOut, SubPhaseBase
)
from .task import TaskCreate, TaskUpdate, TaskOut, TaskBase
from .time_entry import (
    TimeEntryCreate, TimeEntryUpdate, TimeEntryOut, TimeEntryBase,
    TimeEntrySummary, TimeEntryApproval
)
from .chat import ChatMessageCreate, ChatMessageOut, ChatMessageBase
from .notification import (
    NotificationOut, NotificationCreate,
    NotificationSettingsCreate, NotificationSettingsOut
)
from .invitation import (
    InvitationCreate, InvitationOut, InvitationResponse,
    ProjectInvitationCreate, ProjectInvitationUpdate, ProjectInvitationOut,
    JoinRequestCreate, JoinRequestOut,
    TeamInvite, JoinApproval, RoleUpdate
)
from .analytics import (
    ProjectAnalytics, DashboardMetrics, ProductivityReport,
    PhaseProgress, MemberContribution, WeeklyVelocity
)

__all__ = [
    "BaseModel",
    "CamelModel",
    "UserCreate",
    "UserUpdate",
    "UserBase",
    "UserOut",
    "UserPublic",
    "UserNotificationSettingsCreate",
    "UserNotificationSettingsUpdate",
    "UserNotificationSettingsOut",
    "ProjectCreate",
    "ProjectOut",
    "ProjectBase",
    "TeamMemberIn",
    "PhaseCreate",
    "PhaseUpdate",
    "PhaseOut",
    "PhaseBase",
    "SubPhaseCreate",
    "SubPhaseUpdate",
    "SubPhaseOut",
    "SubPhaseBase",
    "TaskCreate",
    "TaskUpdate",
    "TaskOut",
    "TaskBase",
    "TimeEntryCreate",
    "TimeEntryUpdate",
    "TimeEntryOut",
    "TimeEntryBase",
    "TimeEntrySummary",
    "TimeEntryApproval",
    "ChatMessageCreate",
    "ChatMessageOut",
    "ChatMessageBase",
    "NotificationOut",
    "NotificationCreate",
    "NotificationSettingsCreate",
    "NotificationSettingsOut",
    "InvitationCreate",
    "InvitationOut",
    "InvitationResponse",
    "ProjectInvitationCreate",
    "ProjectInvitationUpdate",
    "ProjectInvitationOut",
    "JoinRequestCreate",
    "JoinRequestOut",
    "TeamInvite",
    "JoinApproval",
    "RoleUpdate",
    "ProjectAnalytics",
    "DashboardMetrics",
    "ProductivityReport",
    "PhaseProgress",
    "MemberContribution",
    "WeeklyVelocity"
]
