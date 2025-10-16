"""
Analytics-related Pydantic schemas.

This module contains schemas for project analytics, metrics, and reporting.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime
import uuid
from .base import BaseModel, CamelModel

# =============================================================================
# ANALYTICS SCHEMAS
# =============================================================================

class PhaseProgress(CamelModel):
    """Schema for phase progress analytics."""
    phase_id: uuid.UUID
    phase_name: str
    total_tasks: int
    completed_tasks: int
    progress_rate: float

class MemberContribution(CamelModel):
    """Schema for team member contribution analytics."""
    user_id: uuid.UUID
    user_name: str
    tasks_assigned: int
    tasks_completed: int
    time_logged_minutes: float
    contribution_rate: float

class WeeklyVelocity(CamelModel):
    """Schema for weekly velocity analytics."""
    week: str
    tasks_completed: int
    time_logged: float

class ProjectAnalytics(CamelModel):
    """Schema for comprehensive project analytics."""
    project_id: uuid.UUID
    project_name: str
    total_tasks: int
    completed_tasks: int
    in_progress_tasks: int
    pending_tasks: int
    overdue_tasks: int
    high_priority_tasks: int
    active_team_members: int
    total_time_logged: float
    total_time_logged_hours: float
    completion_rate: float
    average_task_duration: float
    average_task_completion_time: float
    estimated_vs_actual_time: float
    overall_progress: float
    team_productivity: float
    risk_score: float
    phase_progress: List[PhaseProgress]
    member_contributions: List[MemberContribution]
    weekly_velocity: List[WeeklyVelocity]

class DashboardMetrics(CamelModel):
    """Schema for dashboard metrics."""
    total_projects: int
    active_projects: int
    completed_projects: int
    total_tasks: int
    completed_tasks: int
    overdue_tasks: int
    total_time_logged: float
    active_team_members: int
    recent_activity: List[Dict[str, Any]]

class ProductivityReport(CamelModel):
    """Schema for productivity reporting."""
    user_id: uuid.UUID
    user_name: str
    period_start: datetime
    period_end: datetime
    total_tasks_completed: int
    total_time_logged: float
    billable_time: float
    average_daily_hours: float
    most_productive_day: str
    projects_contributed: List[str]
