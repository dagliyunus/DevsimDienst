"""
Project service for project management business logic.

This module handles all project-related business operations including
project creation, team management, and project lifecycle management.
"""

from sqlalchemy.orm import Session, selectinload
from sqlalchemy import and_, or_
from typing import Optional, List, Dict, Any
import uuid

from .base import BaseService
from ..models import Project, User, project_team, ProjectTeamRole, Phase, SubPhase
from ..schemas import ProjectCreate, ProjectOut

class ProjectService(BaseService[Project, ProjectCreate, ProjectOut]):
    """
    Project service implementing business logic for project management.
    
    This service handles project creation, team management, phase management,
    and project-related business rules.
    """
    
    def __init__(self):
        super().__init__(Project)
    
    def get_by_field(self, db: Session, field: str, value: Any) -> Optional[Project]:
        """Get project by any field."""
        return db.query(self.model).filter(getattr(self.model, field) == value).first()
    
    def create_project(
        self, 
        db: Session, 
        *, 
        project_in: ProjectCreate, 
        owner: User
    ) -> Project:
        """
        Create a new project with owner and initial setup.
        
        Args:
            db: Database session
            project_in: Project creation data
            owner: Project owner
            
        Returns:
            Created project instance
        """
        # Create project
        project_data = project_in.model_dump(exclude={"team_role"})
        project_data["owner_id"] = owner.id
        
        db_project = Project(**project_data)
        db.add(db_project)
        db.flush()  # Get project ID without committing
        
        # Add owner to project team with appropriate role
        team_role = project_in.team_role or "project_manager"
        self._add_team_member(db, db_project.id, owner.id, team_role)
        
        # Create default phases if it's a team project
        if project_in.is_team_project:
            self._create_default_phases(db, db_project.id)
        
        db.commit()
        db.refresh(db_project)
        return db_project
    
    def get_user_projects(self, db: Session, user_id: uuid.UUID) -> List[Project]:
        """
        Get all projects where user is owner or team member.
        
        Args:
            db: Database session
            user_id: User ID
            
        Returns:
            List of projects
        """
        return db.query(Project).join(
            project_team, Project.id == project_team.c.project_id
        ).filter(
            or_(
                Project.owner_id == user_id,
                project_team.c.user_id == user_id
            )
        ).options(
            selectinload(Project.owner),
            selectinload(Project.team),
            selectinload(Project.phases),
            selectinload(Project.tasks)
        ).distinct().all()
    
    def get_project_with_details(self, db: Session, project_id: uuid.UUID) -> Optional[Project]:
        """
        Get project with all related data loaded.
        
        Args:
            db: Database session
            project_id: Project ID
            
        Returns:
            Project with loaded relationships or None
        """
        return db.query(Project).options(
            selectinload(Project.owner),
            selectinload(Project.team),
            selectinload(Project.phases).selectinload(Phase.subphases),
            selectinload(Project.tasks)
        ).filter(Project.id == project_id).first()
    
    def add_team_member(
        self, 
        db: Session, 
        *, 
        project_id: uuid.UUID, 
        user_id: uuid.UUID, 
        role: str = "member"
    ) -> bool:
        """
        Add a user to project team.
        
        Args:
            db: Database session
            project_id: Project ID
            user_id: User ID
            role: Team role
            
        Returns:
            True if added successfully, False if already member
        """
        # Check if user is already a team member
        existing = db.execute(
            project_team.select().where(
                and_(
                    project_team.c.project_id == project_id,
                    project_team.c.user_id == user_id
                )
            )
        ).first()
        
        if existing:
            return False
        
        return self._add_team_member(db, project_id, user_id, role)
    
    def remove_team_member(
        self, 
        db: Session, 
        *, 
        project_id: uuid.UUID, 
        user_id: uuid.UUID
    ) -> bool:
        """
        Remove a user from project team.
        
        Args:
            db: Database session
            project_id: Project ID
            user_id: User ID
            
        Returns:
            True if removed successfully
        """
        # Don't allow removing project owner
        project = self.get(db, project_id)
        if project and project.owner_id == user_id:
            raise ValueError("Cannot remove project owner from team")
        
        result = db.execute(
            project_team.delete().where(
                and_(
                    project_team.c.project_id == project_id,
                    project_team.c.user_id == user_id
                )
            )
        )
        db.commit()
        return result.rowcount > 0
    
    def update_team_member_role(
        self,
        db: Session,
        *,
        project_id: uuid.UUID,
        user_id: uuid.UUID,
        new_role: str
    ) -> bool:
        """
        Update team member role.
        
        Args:
            db: Database session
            project_id: Project ID
            user_id: User ID
            new_role: New role
            
        Returns:
            True if updated successfully
        """
        result = db.execute(
            project_team.update().where(
                and_(
                    project_team.c.project_id == project_id,
                    project_team.c.user_id == user_id
                )
            ).values(role=new_role)
        )
        db.commit()
        return result.rowcount > 0
    
    def get_team_members(self, db: Session, project_id: uuid.UUID) -> List[Dict[str, Any]]:
        """
        Get all team members with their roles.
        
        Args:
            db: Database session
            project_id: Project ID
            
        Returns:
            List of team members with role information
        """
        query = db.query(User, project_team.c.role).join(
            project_team, User.id == project_team.c.user_id
        ).filter(project_team.c.project_id == project_id)
        
        members = []
        for user, role in query.all():
            member_data = {
                "id": user.id,
                "name": user.name,
                "email": user.email,
                "avatar": user.avatar,
                "role": user.role,
                "project_role": role
            }
            members.append(member_data)
        
        return members
    
    def is_team_member(self, db: Session, project_id: uuid.UUID, user_id: uuid.UUID) -> bool:
        """
        Check if user is a team member of the project.
        
        Args:
            db: Database session
            project_id: Project ID
            user_id: User ID
            
        Returns:
            True if user is team member
        """
        result = db.execute(
            project_team.select().where(
                and_(
                    project_team.c.project_id == project_id,
                    project_team.c.user_id == user_id
                )
            )
        ).first()
        
        return result is not None
    
    def get_user_project_role(
        self, 
        db: Session, 
        project_id: uuid.UUID, 
        user_id: uuid.UUID
    ) -> Optional[str]:
        """
        Get user's role in a specific project.
        
        Args:
            db: Database session
            project_id: Project ID
            user_id: User ID
            
        Returns:
            User's project role or None if not a member
        """
        result = db.execute(
            project_team.select().where(
                and_(
                    project_team.c.project_id == project_id,
                    project_team.c.user_id == user_id
                )
            )
        ).first()
        
        return result.role if result else None
    
    def _add_team_member(
        self, 
        db: Session, 
        project_id: uuid.UUID, 
        user_id: uuid.UUID, 
        role: str
    ) -> bool:
        """
        Internal method to add team member.
        
        Args:
            db: Database session
            project_id: Project ID
            user_id: User ID
            role: Team role
            
        Returns:
            True if added successfully
        """
        # Validate role
        try:
            team_role = ProjectTeamRole(role)
        except ValueError:
            team_role = ProjectTeamRole.member
        
        db.execute(
            project_team.insert().values(
                project_id=project_id,
                user_id=user_id,
                role=team_role
            )
        )
        return True
    
    def _create_default_phases(self, db: Session, project_id: uuid.UUID) -> None:
        """
        Create default phases for a new project.
        
        Args:
            db: Database session
            project_id: Project ID
        """
        default_phases = [
            {
                "name": "Planning & Research",
                "description": "Initial planning and research phase",
                "order": 1
            },
            {
                "name": "Development",
                "description": "Main development phase",
                "order": 2
            },
            {
                "name": "Testing & QA",
                "description": "Testing and quality assurance phase",
                "order": 3
            },
            {
                "name": "Deployment",
                "description": "Deployment and launch phase",
                "order": 4
            }
        ]
        
        for phase_data in default_phases:
            phase = Phase(
                project_id=project_id,
                **phase_data
            )
            db.add(phase)
            db.flush()
            
            # Add default subphase
            subphase = SubPhase(
                phase_id=phase.id,
                name=f"{phase_data['name']} - Initial",
                description=f"Initial tasks for {phase_data['name']}",
                order=1
            )
            db.add(subphase)

# Create service instance
project_service = ProjectService()
