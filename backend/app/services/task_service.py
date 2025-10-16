"""
Task service for task management business logic.

This module handles all task-related business operations including
task creation, assignment, status management, and task workflow.
"""

from sqlalchemy.orm import Session, selectinload
from sqlalchemy import and_, or_, desc
from typing import Optional, List, Dict, Any
import uuid
from datetime import datetime, timedelta

from .base import BaseService
from ..models import Task, Project, User, TaskStatus, Priority
from ..schemas import TaskCreate, TaskUpdate, TaskOut

class TaskService(BaseService[Task, TaskCreate, TaskUpdate]):
    """
    Task service implementing business logic for task management.
    
    This service handles task creation, assignment, status updates,
    and task-related business rules and workflows.
    """
    
    def __init__(self):
        super().__init__(Task)
    
    def get_by_field(self, db: Session, field: str, value: Any) -> Optional[Task]:
        """Get task by any field."""
        return db.query(self.model).filter(getattr(self.model, field) == value).first()
    
    def create_task(
        self, 
        db: Session, 
        *, 
        task_in: TaskCreate, 
        project_id: uuid.UUID,
        created_by: User
    ) -> Task:
        """
        Create a new task in a project.
        
        Args:
            db: Database session
            task_in: Task creation data
            project_id: Project ID
            created_by: User creating the task
            
        Returns:
            Created task instance
        """
        task_data = task_in.model_dump()
        task_data["project_id"] = project_id
        
        # Validate assigned user is team member (if assigned)
        if task_data.get("assigned_to_id"):
            from .project_service import project_service
            if not project_service.is_team_member(db, project_id, task_data["assigned_to_id"]):
                raise ValueError("Cannot assign task to non-team member")
        
        db_task = Task(**task_data)
        db.add(db_task)
        db.commit()
        db.refresh(db_task)
        
        # Create notification for assigned user
        if db_task.assigned_to_id:
            self._create_assignment_notification(db, db_task, created_by)
        
        return db_task
    
    def update_task(
        self,
        db: Session,
        *,
        task: Task,
        task_in: TaskUpdate,
        updated_by: User
    ) -> Task:
        """
        Update an existing task.
        
        Args:
            db: Database session
            task: Existing task
            task_in: Update data
            updated_by: User making the update
            
        Returns:
            Updated task instance
        """
        old_assigned_to = task.assigned_to_id
        old_status = task.status
        
        # Update task
        updated_task = self.update(db, db_obj=task, obj_in=task_in)
        
        # Handle assignment changes
        if task_in.assigned_to_id is not None and task_in.assigned_to_id != old_assigned_to:
            if task_in.assigned_to_id:
                self._create_assignment_notification(db, updated_task, updated_by)
        
        # Handle status changes
        if task_in.status and task_in.status != old_status:
            self._handle_status_change(db, updated_task, old_status, updated_by)
        
        return updated_task
    
    def get_project_tasks(
        self, 
        db: Session, 
        project_id: uuid.UUID,
        *,
        status: Optional[str] = None,
        assigned_to: Optional[uuid.UUID] = None,
        phase_id: Optional[uuid.UUID] = None,
        subphase_id: Optional[uuid.UUID] = None
    ) -> List[Task]:
        """
        Get tasks for a project with optional filtering.
        
        Args:
            db: Database session
            project_id: Project ID
            status: Filter by status
            assigned_to: Filter by assigned user
            phase_id: Filter by phase
            subphase_id: Filter by subphase
            
        Returns:
            List of matching tasks
        """
        query = db.query(Task).options(
            selectinload(Task.assigned_to)
        ).filter(Task.project_id == project_id)
        
        if status:
            query = query.filter(Task.status == status)
        if assigned_to:
            query = query.filter(Task.assigned_to_id == assigned_to)
        if phase_id:
            query = query.filter(Task.phase_id == phase_id)
        if subphase_id:
            query = query.filter(Task.subphase_id == subphase_id)
        
        return query.order_by(desc(Task.created_at)).all()
    
    def get_user_tasks(
        self,
        db: Session,
        user_id: uuid.UUID,
        *,
        status: Optional[str] = None,
        project_id: Optional[uuid.UUID] = None
    ) -> List[Task]:
        """
        Get tasks assigned to a user.
        
        Args:
            db: Database session
            user_id: User ID
            status: Filter by status
            project_id: Filter by project
            
        Returns:
            List of assigned tasks
        """
        query = db.query(Task).options(
            selectinload(Task.project)
        ).filter(Task.assigned_to_id == user_id)
        
        if status:
            query = query.filter(Task.status == status)
        if project_id:
            query = query.filter(Task.project_id == project_id)
        
        return query.order_by(desc(Task.created_at)).all()
    
    def get_overdue_tasks(self, db: Session, project_id: Optional[uuid.UUID] = None) -> List[Task]:
        """
        Get overdue tasks.
        
        Args:
            db: Database session
            project_id: Optional project filter
            
        Returns:
            List of overdue tasks
        """
        now = datetime.utcnow()
        query = db.query(Task).options(
            selectinload(Task.assigned_to),
            selectinload(Task.project)
        ).filter(
            and_(
                Task.due_date < now,
                Task.status != TaskStatus.done
            )
        )
        
        if project_id:
            query = query.filter(Task.project_id == project_id)
        
        return query.order_by(Task.due_date).all()
    
    def get_task_statistics(self, db: Session, project_id: uuid.UUID) -> Dict[str, Any]:
        """
        Get task statistics for a project.
        
        Args:
            db: Database session
            project_id: Project ID
            
        Returns:
            Dictionary with task statistics
        """
        tasks = db.query(Task).filter(Task.project_id == project_id).all()
        
        total_tasks = len(tasks)
        if total_tasks == 0:
            return {
                "total_tasks": 0,
                "completed_tasks": 0,
                "in_progress_tasks": 0,
                "pending_tasks": 0,
                "overdue_tasks": 0,
                "completion_rate": 0.0
            }
        
        completed = len([t for t in tasks if t.status == TaskStatus.done])
        in_progress = len([t for t in tasks if t.status == TaskStatus.in_progress])
        pending = len([t for t in tasks if t.status == TaskStatus.todo])
        
        now = datetime.utcnow()
        overdue = len([
            t for t in tasks 
            if t.due_date and t.due_date < now and t.status != TaskStatus.done
        ])
        
        completion_rate = (completed / total_tasks) * 100 if total_tasks > 0 else 0
        
        return {
            "total_tasks": total_tasks,
            "completed_tasks": completed,
            "in_progress_tasks": in_progress,
            "pending_tasks": pending,
            "overdue_tasks": overdue,
            "completion_rate": completion_rate
        }
    
    def assign_task(
        self,
        db: Session,
        *,
        task_id: uuid.UUID,
        user_id: uuid.UUID,
        assigned_by: User
    ) -> Task:
        """
        Assign a task to a user.
        
        Args:
            db: Database session
            task_id: Task ID
            user_id: User to assign to
            assigned_by: User making the assignment
            
        Returns:
            Updated task
        """
        task = self.get(db, task_id)
        if not task:
            raise ValueError("Task not found")
        
        # Validate user is team member
        from .project_service import project_service
        if not project_service.is_team_member(db, task.project_id, user_id):
            raise ValueError("Cannot assign task to non-team member")
        
        task.assigned_to_id = user_id
        db.add(task)
        db.commit()
        db.refresh(task)
        
        # Create notification
        self._create_assignment_notification(db, task, assigned_by)
        
        return task
    
    def update_task_status(
        self,
        db: Session,
        *,
        task_id: uuid.UUID,
        new_status: str,
        updated_by: User
    ) -> Task:
        """
        Update task status.
        
        Args:
            db: Database session
            task_id: Task ID
            new_status: New status
            updated_by: User making the update
            
        Returns:
            Updated task
        """
        task = self.get(db, task_id)
        if not task:
            raise ValueError("Task not found")
        
        old_status = task.status
        task.status = TaskStatus(new_status)
        db.add(task)
        db.commit()
        db.refresh(task)
        
        # Handle status change
        self._handle_status_change(db, task, old_status, updated_by)
        
        return task
    
    def _create_assignment_notification(self, db: Session, task: Task, assigned_by: User):
        """Create notification for task assignment."""
        if not task.assigned_to_id or task.assigned_to_id == assigned_by.id:
            return
        
        from .notification_service import notification_service
        notification_service.create_notification(
            db,
            user_id=task.assigned_to_id,
            project_id=task.project_id,
            type="task_assignment",
            title="New Task Assigned",
            message=f"{assigned_by.name} assigned you the task: {task.title}"
        )
    
    def _handle_status_change(self, db: Session, task: Task, old_status: str, updated_by: User):
        """Handle task status change side effects."""
        # If task completed, notify project team
        if task.status == TaskStatus.done and old_status != TaskStatus.done:
            from .notification_service import notification_service
            
            # Get project team members
            from .project_service import project_service
            team_members = project_service.get_team_members(db, task.project_id)
            
            for member in team_members:
                if member["id"] != updated_by.id:  # Don't notify the person who updated it
                    notification_service.create_notification(
                        db,
                        user_id=member["id"],
                        project_id=task.project_id,
                        type="task_completed",
                        title="Task Completed",
                        message=f"{updated_by.name} completed the task: {task.title}"
                    )

# Create service instance
task_service = TaskService()
