"""
Main API Routes for Project Management System

This module contains all the REST API endpoints for the DevSimDienst project
management system. It includes authentication, user management, project
operations, task management, team collaboration, and file handling endpoints.

The routes implement comprehensive CRUD operations with proper authentication,
authorization, and validation. They integrate with various services including
AI assistance, notifications, file management, and real-time chat functionality.
"""

# FastAPI and web framework imports
from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, UploadFile, File, Form, status
from fastapi.responses import FileResponse
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.encoders import jsonable_encoder

# Database and ORM imports
from sqlalchemy.orm import Session, selectinload

# Authentication and security imports
from jose import jwt
from datetime import timedelta, datetime, timezone
import os

# Local application imports
from ..services.crud import create_user, get_user_by_email, verify_password
from .. import schemas
from ..core.database import get_db
from ..core.auth import get_current_user
from .. import models
from ..core.security import (
    require_membership, 
    require_lead_role, 
    is_lead_user,
    require_time_tracking_permission,
    can_modify_time_entry,
    validate_time_entry_duration,
    log_time_tracking_audit
)
from ..services.websocket_chat import websocket_endpoint
from ..services.notification_service import notification_service
from ..services.file_service import file_service

# Utility imports
from typing import List, Optional
from uuid import UUID

import sys
import json

# AI service imports
from . import ai
from . import ai_assist

# Additional imports for request handling
from fastapi import Body
from pydantic import BaseModel
from ..models import project_team
from decimal import Decimal

# =============================================================================
# ROUTER SETUP AND CONFIGURATION
# =============================================================================

# Create main API router
router = APIRouter()

# Include AI-related routers with appropriate prefixes and tags
router.include_router(ai.router, prefix="", tags=["ai"])
router.include_router(ai_assist.router, prefix="/api")

# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================

def get_enum_role(role_str):
    """
    Convert role string to ProjectTeamRole enum with fallback handling.
    
    This function handles role string conversion with support for legacy
    role formats and provides fallback values for invalid role strings.
    
    Args:
        role_str: String representation of the role
        
    Returns:
        ProjectTeamRole: Enum value for the role
        
    Note:
        This function provides backward compatibility for different role
        naming conventions and handles edge cases gracefully.
    """
    from ..models import ProjectTeamRole
    
    if not role_str:
        return ProjectTeamRole.team_lead
        
    try:
        return ProjectTeamRole(role_str)
    except ValueError:
        # Fallback mapping for legacy or mismatched role strings
        role_map = {
            "Product Manager": ProjectTeamRole.project_manager,
            "product_manager": ProjectTeamRole.project_manager,
            "Project Manager": ProjectTeamRole.project_manager,
            "project_manager": ProjectTeamRole.project_manager,
            "Team Lead": ProjectTeamRole.team_lead,
            "team_lead": ProjectTeamRole.team_lead,
            "Team Member": ProjectTeamRole.member,
            "member": ProjectTeamRole.member
        }
        # Normalize the role string for better matching
        normalized_role = role_str.lower().replace(' ', '_')
        return role_map.get(role_str, role_map.get(normalized_role, ProjectTeamRole.team_lead))

# =============================================================================
# AUTHENTICATION CONFIGURATION
# =============================================================================

# JWT token configuration from environment variables
SECRET_KEY = os.getenv("SECRET_KEY")  # Secret key for JWT token signing
ALGORITHM = os.getenv("ALGORITHM", "HS256")  # JWT signing algorithm
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 60))  # Token expiration time

def create_access_token(data: dict, expires_delta: timedelta = None):
    """
    Create JWT access token for user authentication.
    
    This function generates a JWT token containing user information and
    expiration time for secure API access.
    
    Args:
        data: Dictionary containing user data (typically user ID)
        expires_delta: Optional custom expiration time
        
    Returns:
        str: JWT token string
        
    Note:
        The token includes an expiration timestamp and is signed with
        the application's secret key for security.
    """
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

# =============================================================================
# AUTHENTICATION ENDPOINTS
# =============================================================================

@router.post("/register", response_model=schemas.UserOut)
def register(user: schemas.UserCreate, db: Session = Depends(get_db)):
    """
    Register a new user account.
    
    This endpoint creates a new user account with validated data and
    securely hashed password. It checks for duplicate email addresses
    to prevent account conflicts.
    
    Args:
        user: User registration data from request body
        db: Database session dependency
        
    Returns:
        schemas.UserOut: Created user information (excluding password)
        
    Raises:
        HTTPException: 400 if email is already registered
        
    Note:
        The password is automatically hashed using bcrypt before storage.
        Only non-sensitive user information is returned in the response.
    """
    # Check if email is already registered
    if get_user_by_email(db, user.email):
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create new user account
    db_user = create_user(db, user)
    return db_user

@router.post("/login")
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """
    Authenticate user and provide access token.
    
    This endpoint validates user credentials and returns a JWT access token
    for authenticated API access. It uses OAuth2 password flow for security.
    
    Args:
        form_data: OAuth2 password form data (username=email, password)
        db: Database session dependency
        
    Returns:
        dict: Access token and user information
        
    Raises:
        HTTPException: 401 if credentials are invalid
        
    Note:
        The username field should contain the user's email address.
        The response includes both the access token and user information
        for immediate frontend state management.
    """
    # Validate user credentials
    db_user = get_user_by_email(db, form_data.username)
    if not db_user or not verify_password(form_data.password, db_user.hashed_password):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    
    # Generate access token
    token = create_access_token({"sub": str(db_user.id)})
    
    # Return token and user information for frontend
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": db_user.id,
            "email": db_user.email,
            "name": db_user.name,
            "role": db_user.role,
            "avatar": db_user.avatar
        }
    }

# =============================================================================
# PROJECT MANAGEMENT ENDPOINTS
# =============================================================================

@router.get("/projects", response_model=List[schemas.ProjectOut])
def get_user_projects(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Retrieve projects associated with the current user.
    
    This endpoint fetches projects where the user is the owner or a team member.
    It combines and deduplicates the results from owned and team-member projects.
    The function also loads all necessary relationships for the combined projects.
    
    Args:
        db: Database session dependency
        current_user: Current authenticated user object
        
    Returns:
        List[schemas.ProjectOut]: List of project details
        
    Note:
        The function ensures that the project owner is always included in the
        team with the 'owner' role, even if not explicitly listed in the team.
    """
    print("Current user ID:", current_user.id, type(current_user.id), file=sys.stderr)
    
    # Get projects where user is owner
    owned_projects = (
        db.query(models.Project)
        .filter(models.Project.owner_id == str(current_user.id))
        .all()
    )
    
    # Get projects where user is a team member
    team_member_projects = (
        db.query(models.Project)
        .join(models.project_team, models.Project.id == models.project_team.c.project_id)
        .filter(models.project_team.c.user_id == str(current_user.id))
        .all()
    )
    
    # Combine and deduplicate
    all_projects = list(set(owned_projects + team_member_projects))
    
    # Load all relationships for the combined projects
    project_ids = [p.id for p in all_projects]
    projects_with_relations = (
        db.query(models.Project)
        .options(
            selectinload(models.Project.owner),
            selectinload(models.Project.team),
            selectinload(models.Project.phases)
                .selectinload(models.Phase.subphases)
                .selectinload(models.SubPhase.tasks),         
            selectinload(models.Project.phases)
                .selectinload(models.Phase.tasks),           
            selectinload(models.Project.tasks)                
        )
        .filter(models.Project.id.in_(project_ids))
        .all()
    )
    
    # Fix team data for each project (similar to get_project_by_id)
    for project in projects_with_relations:
        # Fetch all project roles for this project
        team_roles = db.execute(
            project_team.select().where(project_team.c.project_id == str(project.id))
        ).fetchall()
        role_map = {str(row.user_id): row.role.value for row in team_roles}
        
        # Inject project_role into each team member
        for member in project.team:
            setattr(member, "project_role", role_map.get(str(member.id)))
        
        # Ensure project owner is always in the team with owner role
        if project.owner_id not in [member.id for member in project.team]:
            setattr(project.owner, "project_role", "owner")
            project.team.append(project.owner)
    
    # Convert to Pydantic schemas with proper model conversion
    result = []
    for project in projects_with_relations:
        # Convert SQLAlchemy model to dict for Pydantic validation
        project_dict = {
            "id": project.id,
            "name": project.name,
            "description": project.description,
            "status": project.status.value if hasattr(project.status, 'value') else str(project.status),
            "is_team_project": project.is_team_project,
            "owner_id": project.owner_id,
            "created_at": project.created_at,
            "updated_at": project.updated_at,
            "owner": {
                "id": project.owner.id,
                "name": project.owner.name,
                "email": project.owner.email,
                "role": project.owner.role.value if hasattr(project.owner.role, 'value') else str(project.owner.role)
            } if project.owner else None,
            "team": [
                {
                    "id": member.id,
                    "name": member.name,
                    "email": member.email,
                    "role": getattr(member, 'project_role', 'member')
                } for member in project.team
            ] if project.team else [],
            "tasks": [
                {
                    "id": task.id,
                    "title": task.title,
                    "description": task.description,
                    "status": task.status.value if hasattr(task.status, 'value') else str(task.status),
                    "priority": task.priority.value if hasattr(task.priority, 'value') else str(task.priority)
                } for task in project.tasks
            ] if project.tasks else [],
            "phases": [
                {
                    "id": phase.id,
                    "name": phase.name,
                    "description": phase.description,
                    "order": phase.order,
                    "status": phase.status.value if hasattr(phase.status, 'value') else str(phase.status)
                } for phase in project.phases
            ] if project.phases else []
        }
        result.append(schemas.ProjectOut.model_validate(project_dict))
    
    return result

@router.post("/projects", response_model=schemas.ProjectOut)
def create_project(
    project: schemas.ProjectCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):

    """
    Create a new project.
    
    This endpoint handles project creation, including AI scaffolding if
    no phases are provided. It validates and processes the project data
    and then adds it to the database.
    
    Args:
        project: Project creation data from request body
        db: Database session dependency
        current_user: Current authenticated user object
        
    Returns:
        schemas.ProjectOut: Created project details
        
    Raises:
        HTTPException: 500 if AI scaffolding fails
        
    Note:
        The function supports AI scaffolding for phase generation if
        no phases are provided in the request payload.
    """
    from fastapi import HTTPException
    from datetime import datetime
    from .ai import run_ai_scaffolding
    import os
    from .. import schemas

    print("\n========== Incoming Project Creation ==========", file=sys.stderr)
    print(f"▶ Project Name: {project.name}", file=sys.stderr)
    print(f"▶ Project Object Type: {type(project)}", file=sys.stderr)
    print(f"▶ Project Object Attributes: {dir(project)}", file=sys.stderr)
    print(f"▶ Has phases attribute: {hasattr(project, 'phases')}", file=sys.stderr)
    print(f"▶ Phases value: {getattr(project, 'phases', 'NOT_FOUND')}", file=sys.stderr)
    print(f"▶ Number of Phases: {len(getattr(project, 'phases', []) or [])}", file=sys.stderr)

    if not getattr(project, 'phases', None):
        print("!! No phases received in project payload. Attempting AI scaffolding...", file=sys.stderr)
        try:
            api_key = os.getenv("TOGETHER_API_KEY")
            if not api_key:
                raise Exception("OpenRouter API key is not set.")
            scaffolded = run_ai_scaffolding(project.name, project.description, api_key)

            structured_phases = []
            for phase_idx, p in enumerate(scaffolded.get("phases", [])):
                subphases = [
                    schemas.SubPhaseCreate(
                        name=sub["name"],
                        description=sub.get("description"),
                        status=sub["status"],
                        order=sub_idx + 1
                    )
                    for sub_idx, sub in enumerate(p.get("subPhases", []))
                ]
                structured_phases.append(schemas.PhaseCreate(
                    name=p["name"],
                    description=p.get("description"),
                    status=p["status"],
                    order=phase_idx + 1,
                    sub_phases=subphases
                ))

            project.phases = structured_phases
            print("AI scaffolding successful. Injected generated phases.", file=sys.stderr)
        except Exception as e:
            print(f"!! AI scaffolding failed: {e}", file=sys.stderr)
            # Don't fail project creation if AI scaffolding fails, just continue without phases
            print("Continuing without AI-generated phases.", file=sys.stderr)

    if getattr(project, 'phases', None):
        for i, phase in enumerate(project.phases):
            print(f"  ── Phase {i+1}: {phase.name}", file=sys.stderr)
            print(f"     ↳ SubPhases: {len(phase.sub_phases or [])}", file=sys.stderr)
            for j, sub in enumerate(phase.sub_phases or []):
                print(f"        - SubPhase {j+1}: {sub.name} | Status: {sub.status}", file=sys.stderr)

    print("========== Starting DB Creation ==========\n", file=sys.stderr)

    db_project = models.Project(
        name=project.name,
        description=project.description,
        status=project.status if hasattr(project, "status") else "planning",
        is_team_project=project.is_team_project,
        owner_id=current_user.id,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    db.add(db_project)
    db.flush()

    from ..models import ProjectTeamRole

    # Add current user with selected role (project creator is always a member)
    selected_role = get_enum_role(getattr(project, "team_role", "team_lead"))
    print(f"Setting project creator role to: {selected_role}", file=sys.stderr)
    print(f"Original team_role value: {getattr(project, 'team_role', 'team_lead')}", file=sys.stderr)
    print(f"Project object attributes: {dir(project)}", file=sys.stderr)
    
    # Ensure project creator is added to team with their selected role
    db.execute(
        project_team.insert().values(
            project_id=db_project.id,
            user_id=current_user.id,
            role=selected_role
        )
    )

    # Add other team members with their roles
    for member in getattr(project, 'team_members', []) or []:
        db.execute(
            project_team.insert().values(
                project_id=db_project.id,
                user_id=member.user_id,
                role=get_enum_role(member.role)
            )
        )
    db.commit()

    for idx, phase in enumerate(getattr(project, 'phases', []) or []):
        db_phase = models.Phase(
            name=phase.name,
            description=phase.description,
            order=phase.order if hasattr(phase, "order") else idx + 1,
            status=phase.status,
            start_date=phase.start_date,
            end_date=phase.end_date,
            project_id=db_project.id
        )
        db.add(db_phase)
        db.flush()

        for sub_idx, subphase in enumerate(phase.sub_phases or []):
            db_subphase = models.SubPhase(
                name=subphase.name,
                description=subphase.description,
                order=subphase.order if hasattr(subphase, "order") else sub_idx + 1,
                status=subphase.status,
                phase_id=db_phase.id
            )
            db.add(db_subphase)
            db.flush()

            db_task = models.Task(
                project_id=db_project.id,
                phase_id=db_phase.id,
                subphase_id=db_subphase.id,
                title=subphase.name,
                description=subphase.description or "",
                status=models.TaskStatus.todo,
                priority=models.Priority.medium,
                assigned_to_id=current_user.id,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            db.add(db_task)

    db.commit()
    db.refresh(db_project)
    print("🎉 Project + Phases + SubPhases successfully created.\n", file=sys.stderr)
    
    # Convert to response format
    project_dict = {
        "id": db_project.id,
        "name": db_project.name,
        "description": db_project.description,
        "status": db_project.status.value if hasattr(db_project.status, 'value') else str(db_project.status),
        "is_team_project": db_project.is_team_project,
        "owner_id": db_project.owner_id,
        "created_at": db_project.created_at,
        "updated_at": db_project.updated_at,
        "owner": {
            "id": current_user.id,
            "name": current_user.name,
            "email": current_user.email,
            "role": current_user.role.value if hasattr(current_user.role, 'value') else str(current_user.role)
        },
        "team": [
            {
                "id": current_user.id,
                "name": current_user.name,
                "email": current_user.email,
                "role": "team_lead"
            }
        ],
        "tasks": [],
        "phases": []
    }
    
    return schemas.ProjectOut.model_validate(project_dict)

@router.get("/projects/{project_id}", response_model=schemas.ProjectOut)
def get_project_by_id(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Retrieve a specific project by its ID.
    
    This endpoint fetches a project along with its owner, team, phases,
    subphases, and tasks. It also checks user permissions (owner or team member).
    
    Args:
        project_id: ID of the project to retrieve
        db: Database session dependency
        current_user: Current authenticated user object
        
    Returns:
        schemas.ProjectOut: Project details
        
    Raises:
        HTTPException: 404 if project not found
        HTTPException: 403 if user does not have access
    """
    project = (
        db.query(models.Project)
        .options(
            selectinload(models.Project.owner),
            selectinload(models.Project.team),
            selectinload(models.Project.phases)
                .selectinload(models.Phase.subphases)
                .selectinload(models.SubPhase.tasks)
                .selectinload(models.Task.assigned_to),
            selectinload(models.Project.phases)
                .selectinload(models.Phase.tasks)
                .selectinload(models.Task.assigned_to),
            selectinload(models.Project.tasks)
                .selectinload(models.Task.assigned_to),
        )
        .filter(
            models.Project.id == str(project_id)
        )
        .first()
    )

    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Check if user has access to this project (owner or team member)
    is_owner = str(project.owner_id) == str(current_user.id)
    is_team_member = db.execute(
        project_team.select().where(
            (project_team.c.project_id == str(project_id)) &
            (project_team.c.user_id == str(current_user.id))
        )
    ).first()
    
    if not is_owner and not is_team_member:
        raise HTTPException(status_code=403, detail="Access denied")

    # --- Fetch all project roles for this project ---
    team_roles = db.execute(
        project_team.select().where(project_team.c.project_id == str(project_id))
    ).fetchall()
    role_map = {str(row.user_id): row.role for row in team_roles}

    # --- Inject project_role into each team member ---
    print("=== TEAM MEMBERS DEBUG ===", file=sys.stderr)
    for member in project.team:
        setattr(member, "project_role", role_map.get(str(member.id)))
        print(
            f"User: {member.id}, Name: {getattr(member, 'name', None)}, "
            f"Email: {getattr(member, 'email', None)}, "
            f"Project Role: {getattr(member, 'project_role', None)} "
            f"Type: {type(getattr(member, 'project_role', None))}",
            file=sys.stderr
        )

    # Ensure project owner is always in the team with owner role
    if project.owner_id not in [member.id for member in project.team]:
        setattr(project.owner, "project_role", "owner")
        project.team.append(project.owner)

    print("=== RAW TEAM ROLES FROM DB ===", file=sys.stderr)
    for row in team_roles:
        print(f"user_id: {row.user_id}, role: {row.role}, type: {type(row.role)}", file=sys.stderr)

    print("=== FULL PROJECT TEAM JSON ===", file=sys.stderr)
    print(json.dumps(jsonable_encoder(project.team), indent=2), file=sys.stderr)

    print("=== FULL PROJECT RESPONSE JSON ===", file=sys.stderr)
    print(json.dumps(jsonable_encoder(project), indent=2), file=sys.stderr)

    # Convert SQLAlchemy model to dict for Pydantic validation
    project_dict = {
        "id": project.id,
        "name": project.name,
        "description": project.description,
        "status": project.status.value if hasattr(project.status, 'value') else str(project.status),
        "is_team_project": project.is_team_project,
        "owner_id": project.owner_id,
        "created_at": project.created_at,
        "updated_at": project.updated_at,
        "owner": {
            "id": project.owner.id,
            "name": project.owner.name,
            "email": project.owner.email,
            "role": project.owner.role.value if hasattr(project.owner.role, 'value') else str(project.owner.role)
        } if project.owner else None,
        "team": [
            {
                "id": member.id,
                "name": member.name,
                "email": member.email,
                "role": getattr(member, 'project_role', 'member')
            } for member in project.team
        ] if project.team else [],
        "tasks": [
            {
                "id": task.id,
                "title": task.title,
                "description": task.description,
                "status": task.status.value if hasattr(task.status, 'value') else str(task.status),
                "priority": task.priority.value if hasattr(task.priority, 'value') else str(task.priority),
                "project_id": task.project_id,
                "phase_id": task.phase_id,
                "subphase_id": task.subphase_id,
                "assigned_to_id": task.assigned_to_id,
                "due_date": task.due_date,
                "created_at": task.created_at,
                "updated_at": task.updated_at,
                "assigned_to": {
                    "id": task.assigned_to.id,
                    "name": task.assigned_to.name,
                    "email": task.assigned_to.email,
                    "role": task.assigned_to.role.value if hasattr(task.assigned_to.role, 'value') else str(task.assigned_to.role),
                    "project_role": getattr(task.assigned_to, 'project_role', 'member')
                } if task.assigned_to else None
            } for task in project.tasks
        ] if project.tasks else [],
        "phases": [
            {
                "id": phase.id,
                "name": phase.name,
                "description": phase.description,
                "order": phase.order,
                "status": phase.status.value if hasattr(phase.status, 'value') else str(phase.status),
                "project_id": phase.project_id,
                "start_date": phase.start_date,
                "end_date": phase.end_date,
                "subphases": [
                    {
                        "id": subphase.id,
                        "name": subphase.name,
                        "description": subphase.description,
                        "order": subphase.order,
                        "status": subphase.status.value if hasattr(subphase.status, 'value') else str(subphase.status),
                        "phase_id": subphase.phase_id,
                        "tasks": [
                            {
                                "id": task.id,
                                "title": task.title,
                                "description": task.description,
                                "status": task.status.value if hasattr(task.status, 'value') else str(task.status),
                                "priority": task.priority.value if hasattr(task.priority, 'value') else str(task.priority),
                                "project_id": task.project_id,
                                "phase_id": task.phase_id,
                                "subphase_id": task.subphase_id,
                                "assigned_to_id": task.assigned_to_id,
                                "due_date": task.due_date,
                                "created_at": task.created_at,
                                "updated_at": task.updated_at,
                                "assigned_to": {
                                    "id": task.assigned_to.id,
                                    "name": task.assigned_to.name,
                                    "email": task.assigned_to.email,
                                    "role": task.assigned_to.role.value if hasattr(task.assigned_to.role, 'value') else str(task.assigned_to.role),
                                    "project_role": getattr(task.assigned_to, 'project_role', 'member')
                                } if task.assigned_to else None
                            } for task in subphase.tasks
                        ] if subphase.tasks else []
                    } for subphase in phase.subphases
                ] if phase.subphases else [],
                "tasks": [
                    {
                        "id": task.id,
                        "title": task.title,
                        "description": task.description,
                        "status": task.status.value if hasattr(task.status, 'value') else str(task.status),
                        "priority": task.priority.value if hasattr(task.priority, 'value') else str(task.priority),
                        "project_id": task.project_id,
                        "phase_id": task.phase_id,
                        "subphase_id": task.subphase_id,
                        "assigned_to_id": task.assigned_to_id,
                        "due_date": task.due_date,
                        "created_at": task.created_at,
                        "updated_at": task.updated_at,
                        "assigned_to": {
                            "id": task.assigned_to.id,
                            "name": task.assigned_to.name,
                            "email": task.assigned_to.email,
                            "role": task.assigned_to.role.value if hasattr(task.assigned_to.role, 'value') else str(task.assigned_to.role),
                            "project_role": getattr(task.assigned_to, 'project_role', 'member')
                        } if task.assigned_to else None
                    } for task in phase.tasks
                ] if phase.tasks else []
            } for phase in project.phases
        ] if project.phases else []
    }
    
    return schemas.ProjectOut.model_validate(project_dict)

@router.delete("/projects/{project_id}")
def delete_project(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Delete a project.
    
    This endpoint allows project owners to delete their projects.
    It enforces ownership and cascades deletion to all related data.
    
    Args:
        project_id: ID of the project to delete
        db: Database session dependency
        current_user: Current authenticated user object
        
    Returns:
        dict: Success message
        
    Raises:
        HTTPException: 404 if project not found
        HTTPException: 403 if user is not the project owner
    """
    # Fetch the project
    project = db.query(models.Project).filter(models.Project.id == str(project_id)).first()
    
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Check if user is the project owner
    if str(project.owner_id) != str(current_user.id):
        raise HTTPException(status_code=403, detail="Only the project owner can delete the project")
    
    try:
        # Delete the project (cascade will handle related data)
        db.delete(project)
        db.commit()
        
        return {"message": "Project deleted successfully"}
    except Exception as e:
        db.rollback()
        print(f"Error deleting project: {e}", file=sys.stderr)
        raise HTTPException(status_code=500, detail="Failed to delete project")

class AddUserToTeamRequest(BaseModel):
    user_id: str
    role: str

@router.post("/projects/{project_id}/team", response_model=schemas.ProjectOut)
def add_user_to_project_team(
    project_id: UUID,
    payload: AddUserToTeamRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Add a user to the project team.
    
    This endpoint allows authorized users (team leads or project owners)
    to add new users to the project team. It validates permissions and
    prevents duplicate memberships.
    
    Args:
        project_id: ID of the project to add the user to
        payload: Request body containing user_id and role
        db: Database session dependency
        current_user: Current authenticated user object
        
    Returns:
        schemas.ProjectOut: Updated project details with new team member
        
    Raises:
        HTTPException: 404 if project not found
        HTTPException: 403 if user does not have permission
        HTTPException: 400 if user is already a member
    """
    from ..models import project_team

    # 1. Fetch project
    project = db.query(models.Project).filter(models.Project.id == str(project_id)).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # 2. Validate permissions — either team_lead or project owner
    user_project_role = db.execute(
        project_team.select().where(
            (project_team.c.project_id == str(project_id)) &
            (project_team.c.user_id == str(current_user.id))
        )
    ).first()

    if not user_project_role or user_project_role.role != "team_lead":
        if str(project.owner_id) != str(current_user.id):
            raise HTTPException(
                status_code=403,
                detail="Only team leads or the project owner can add team members"
            )

    # 3. Fetch new user
    new_user = db.query(models.User).filter(models.User.id == payload.user_id).first()
    if not new_user:
        raise HTTPException(status_code=404, detail="User to add not found")

    # 4. Prevent duplicate membership
    if new_user in project.team:
        raise HTTPException(status_code=400, detail="User is already in the project team")

    # 5. Add to association table with correct role
    db.execute(
        project_team.insert().values(
            project_id=str(project_id),
            user_id=payload.user_id,
            role=payload.role
        )
    )
    db.commit()

    # 6. Re-fetch project with nested relations
    fresh_project = (
        db.query(models.Project)
        .options(
            selectinload(models.Project.owner),
            selectinload(models.Project.team),
            selectinload(models.Project.phases)
                .selectinload(models.Phase.subphases)
                .selectinload(models.SubPhase.tasks)
                .selectinload(models.Task.assigned_to),
            selectinload(models.Project.phases)
                .selectinload(models.Phase.tasks)
                .selectinload(models.Task.assigned_to),
            selectinload(models.Project.tasks)
                .selectinload(models.Task.assigned_to),
        )
        .filter(models.Project.id == str(project_id))
        .first()
    )

    # 7. Inject per-project roles into each team member
    team_roles = db.execute(
        project_team.select().where(project_team.c.project_id == str(project_id))
    ).fetchall()
    role_map = {str(row.user_id): row.role for row in team_roles}

    for member in fresh_project.team:
        setattr(member, "project_role", role_map.get(str(member.id)))

    return fresh_project

@router.get("/users", response_model=List[schemas.UserOut], status_code=status.HTTP_200_OK)
def list_all_users(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    List all users except the current authenticated user.
    
    This endpoint fetches all users from the database, excluding the
    current authenticated user.
    
    Args:
        db: Database session dependency
        current_user: Current authenticated user object
        
    Returns:
        List[schemas.UserOut]: List of user details
    """
    return db.query(models.User).filter(models.User.id != current_user.id).all()

@router.get("/users/me", response_model=schemas.UserOut)
def get_current_user_info(
    current_user: models.User = Depends(get_current_user)
):
    """
    Get current authenticated user information.
    
    This endpoint returns the current authenticated user's information.
    
    Args:
        current_user: Current authenticated user object
        
    Returns:
        schemas.UserOut: Current user details
    """
    return current_user

@router.put("/users/me", response_model=schemas.UserOut)
def update_current_user(
    user_update: schemas.UserUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Update current authenticated user's profile.
    
    This endpoint allows users to update their own profile information.
    
    Args:
        user_update: Updated user data from request body
        db: Database session dependency
        current_user: Current authenticated user object
        
    Returns:
        schemas.UserOut: Updated user details
    """
    # Update user fields
    for field, value in user_update.dict(exclude_unset=True).items():
        setattr(current_user, field, value)
    
    db.commit()
    db.refresh(current_user)
    return current_user

# ------------------------
# 1. Send a Chat Message
# ------------------------
@router.post("/projects/{project_id}/chat/messages")
def send_message(project_id: UUID, payload: schemas.ChatMessageCreate, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    """
    Send a new chat message in a project.
    
    This endpoint allows authenticated users to send messages to a project's
    chat channel. It enforces membership and creates a new message record.
    
    Args:
        project_id: ID of the project to send the message to
        payload: Chat message creation data from request body
        db: Database session dependency
        current_user: Current authenticated user object
        
    Returns:
        schemas.ChatMessage: Created chat message details
        
    Raises:
        HTTPException: 404 if project not found
    """
    # Enforce membership check
    require_membership(db, project_id, current_user)

    message = models.ChatMessage(
        project_id=project_id,
        user_id=current_user.id,
        content=payload.content
    )
    db.add(message)
    db.commit()
    db.refresh(message)
    
    # Load the user relationship for the response
    db.refresh(message.user)
    return message

# ------------------------
# 2. Fetch Chat Messages
# ------------------------
@router.get("/projects/{project_id}/chat/messages")
def get_messages(project_id: UUID, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    """
    Retrieve chat messages for a specific project.
    
    This endpoint fetches all messages associated with a project, ordered
    by their timestamp. It enforces membership.
    
    Args:
        project_id: ID of the project to fetch messages for
        db: Database session dependency
        current_user: Current authenticated user object
        
    Returns:
        List[schemas.ChatMessage]: List of chat message details
        
    Raises:
        HTTPException: 404 if project not found
    """
    # Enforce membership check
    require_membership(db, project_id, current_user)
    
    messages = (
        db.query(models.ChatMessage)
        .options(selectinload(models.ChatMessage.user))
        .filter_by(project_id=project_id)
        .order_by(models.ChatMessage.timestamp)
        .all()
    )
    return messages

# ------------------------
# 3. Fetch Project Team
# ------------------------
@router.get("/projects/{project_id}/team")
def get_project_team(project_id: UUID, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    """
    Retrieve the team members of a specific project.
    
    This endpoint fetches all users who are members of a project,
    including their roles. It enforces membership.
    
    Args:
        project_id: ID of the project to fetch team for
        db: Database session dependency
        current_user: Current authenticated user object
        
    Returns:
        List[dict]: List of team member details including user info
        
    Raises:
        HTTPException: 404 if project not found
    """
    # Enforce membership check
    require_membership(db, project_id, current_user)
    
    # Get project team members from the project_team table
    members = db.query(models.project_team).filter(models.project_team.c.project_id == str(project_id)).all()
    
    # Convert to a more useful format
    team_data = []
    for member in members:
        user = db.query(models.User).filter(models.User.id == member.user_id).first()
        if user:
            team_data.append({
                "user_id": member.user_id,
                "role": member.role.value,
                "user": {
                    "id": user.id,
                    "name": user.name,
                    "email": user.email,
                    "avatar": user.avatar
                }
            })
    
    return team_data

@router.put("/projects/{project_id}/team/{user_id}/role")
def update_team_member_role(
    project_id: UUID, 
    user_id: UUID, 
    role_update: schemas.RoleUpdate,
    db: Session = Depends(get_db), 
    current_user: models.User = Depends(get_current_user)
):
    """
    Update the role of a team member in a project.
    
    This endpoint allows authorized users (project managers or team leads)
    to change the role of a member in the project team.
    
    Args:
        project_id: ID of the project to update
        user_id: ID of the user whose role to update
        role_update: New role data from request body
        db: Database session dependency
        current_user: Current authenticated user object
        
    Returns:
        dict: Success message
        
    Raises:
        HTTPException: 403 if user does not have permission
        HTTPException: 404 if user is not a member
        HTTPException: 400 if role is invalid
    """
    # Check if current user has permission to manage team
    current_user_role = get_user_project_role(db, project_id, current_user.id)
    if not current_user_role or current_user_role not in ['project_manager', 'team_lead']:
        raise HTTPException(status_code=403, detail="Only Project Managers and Team Leads can manage team roles")
    
    # Check if target user is a member of the project
    member_exists = db.execute(
        project_team.select().where(
            (project_team.c.project_id == str(project_id)) &
            (project_team.c.user_id == str(user_id))
        )
    ).first()
    
    if not member_exists:
        raise HTTPException(status_code=404, detail="User is not a member of this project")
    
    # Update the role
    try:
        new_role = models.ProjectTeamRole(role_update.role)
        db.execute(
            project_team.update().where(
                (project_team.c.project_id == str(project_id)) &
                (project_team.c.user_id == str(user_id))
            ).values(role=new_role)
        )
        db.commit()
        
        return {"message": "Role updated successfully"}
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid role")
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail="Failed to update role")

@router.delete("/projects/{project_id}/team/{user_id}")
def remove_team_member(
    project_id: UUID, 
    user_id: UUID,
    db: Session = Depends(get_db), 
    current_user: models.User = Depends(get_current_user)
):
    """
    Remove a team member from a project.
    
    This endpoint allows authorized users (project managers or team leads)
    to remove users from the project team. It prevents removing the current
    user and checks for membership.
    
    Args:
        project_id: ID of the project to remove the user from
        user_id: ID of the user to remove
        db: Database session dependency
        current_user: Current authenticated user object
        
    Returns:
        dict: Success message
        
    Raises:
        HTTPException: 403 if user does not have permission
        HTTPException: 400 if user is trying to remove themselves
        HTTPException: 404 if user is not a member
    """
    # Check if current user has permission to manage team
    current_user_role = get_user_project_role(db, project_id, current_user.id)
    if not current_user_role or current_user_role not in ['project_manager', 'team_lead']:
        raise HTTPException(status_code=403, detail="Only Project Managers and Team Leads can remove team members")
    
    # Prevent removing yourself
    if str(user_id) == str(current_user.id):
        raise HTTPException(status_code=400, detail="Cannot remove yourself from the team")
    
    # Check if target user is a member of the project
    member_exists = db.execute(
        project_team.select().where(
            (project_team.c.project_id == str(project_id)) &
            (project_team.c.user_id == str(user_id))
        )
    ).first()
    
    if not member_exists:
        raise HTTPException(status_code=404, detail="User is not a member of this project")
    
    # Remove the member
    try:
        db.execute(
            project_team.delete().where(
                (project_team.c.project_id == str(project_id)) &
                (project_team.c.user_id == str(user_id))
            )
        )
        db.commit()
        
        return {"message": "Team member removed successfully"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail="Failed to remove team member")

def get_user_project_role(db: Session, project_id: UUID, user_id: UUID) -> Optional[str]:
    """
    Helper function to get user's role in a project.
    
    This function queries the project_team association table to find the
    role of a specific user in a given project.
    
    Args:
        db: Database session dependency
        project_id: ID of the project
        user_id: ID of the user
        
    Returns:
        Optional[str]: String representation of the role, or None if not found
    """
    result = db.execute(
        project_team.select().where(
            (project_team.c.project_id == str(project_id)) &
            (project_team.c.user_id == str(user_id))
        )
    ).first()
    
    return result.role.value if result else None

# ------------------------
# 4. Invite User to Project Team
# ------------------------
@router.post("/projects/{project_id}/team/invite")
def invite_user(project_id: UUID, invite: schemas.TeamInvite, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    """
    Invite a user to join the project team.
    
    This endpoint allows authorized users (project leads) to invite new
    users to join the project team. It checks for existing invitations
    and prevents duplicate invitations.
    
    Args:
        project_id: ID of the project to invite the user to
        invite: Invitation creation data from request body
        db: Database session dependency
        current_user: Current authenticated user object
        
    Returns:
        dict: Success message
        
    Raises:
        HTTPException: 404 if project not found
        HTTPException: 403 if user does not have permission
        HTTPException: 400 if user is already a member or has a pending invitation
    """
    # Enforce lead role check
    require_lead_role(db, project_id, current_user)
    
    # Check if user is already in team
    exists = db.query(models.project_team).filter(
        models.project_team.c.project_id == str(project_id),
        models.project_team.c.user_id == str(invite.user_id)
    ).first()
    
    if exists:
        raise HTTPException(status_code=400, detail="User already in team")

    # Add user to project team
    from sqlalchemy import insert
    stmt = insert(models.project_team).values(
        project_id=str(project_id),
        user_id=str(invite.user_id),
        role=invite.role
    )
    db.execute(stmt)
    db.commit()
    return {"detail": "User invited successfully"}

# ------------------------
# 5. View Join Requests
# ------------------------
@router.get("/projects/{project_id}/team/requests")
def get_join_requests(project_id: UUID, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    """
    Retrieve join requests for a project.
    
    This endpoint allows authorized users (project leads) to view pending
    join requests for a project.
    
    Args:
        project_id: ID of the project to view requests for
        db: Database session dependency
        current_user: Current authenticated user object
        
    Returns:
        List[schemas.JoinRequest]: List of join request details
        
    Raises:
        HTTPException: 404 if project not found
        HTTPException: 403 if user does not have permission
    """
    # Enforce lead role check
    require_lead_role(db, project_id, current_user)

    requests = db.query(models.JoinRequest).filter_by(project_id=project_id, approved=False).all()
    return requests

# ------------------------
# 6. Approve Join Request
# ------------------------
@router.post("/projects/{project_id}/team/approve")
def approve_join_request(project_id: UUID, payload: schemas.JoinApproval, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    """
    Approve a join request for a project.
    
    This endpoint allows authorized users (project leads) to approve join
    requests, which adds the user to the project team with a default role.
    
    Args:
        project_id: ID of the project to approve the request for
        payload: Join approval data from request body
        db: Database session dependency
        current_user: Current authenticated user object
        
    Returns:
        dict: Success message
        
    Raises:
        HTTPException: 404 if request not found
        HTTPException: 403 if user does not have permission
    """
    # Enforce lead role check
    require_lead_role(db, project_id, current_user)

    req = db.query(models.JoinRequest).filter_by(id=payload.request_id, project_id=project_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Request not found")

    req.approved = True
    
    # Add user to project team
    from sqlalchemy import insert
    stmt = insert(models.project_team).values(
        project_id=str(project_id),
        user_id=str(req.user_id),
        role='member'
    )
    db.execute(stmt)
    db.commit()
    return {"detail": "User approved and added to project"}


@router.get("/users/search", response_model=list[schemas.UserPublic])
def search_users(
    query: str = Query(..., min_length=2),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Search for users by name or email.
    
    This endpoint allows users to search for other users in the system
    by name or email. It provides a paginated response.
    
    Args:
        query: Search query string
        db: Database session dependency
        current_user: Current authenticated user object
        
    Returns:
        List[schemas.UserPublic]: List of user details matching the query
        
    Raises:
        HTTPException: 400 if query is empty
    """
    if not query.strip():
        raise HTTPException(status_code=400, detail="Query must not be empty")

    users = db.query(models.User).filter(
        (models.User.name.ilike(f"%{query}%")) | 
        (models.User.email.ilike(f"%{query}%"))
    ).limit(10).all()

    return users

# ------------------------
# WebSocket Chat Endpoint
# ------------------------
@router.websocket("/ws/chat/{project_id}")
async def websocket_chat(websocket: WebSocket, project_id: str, token: str):
    """
    Handle WebSocket connections for real-time chat.
    
    This endpoint establishes a WebSocket connection for real-time chat
    functionality within a project. It uses the websocket_endpoint utility
    to manage the connection.
    
    Args:
        websocket: WebSocket dependency
        project_id: ID of the project for the chat
        token: Authentication token for the WebSocket
        
    Returns:
        None
    """
    await websocket_endpoint(websocket, project_id, token)

# ------------------------
# Task Management Endpoints
# ------------------------

@router.post("/projects/{project_id}/tasks", response_model=schemas.TaskOut)
def create_task(
    project_id: UUID,
    task: schemas.TaskCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Create a new task in a project.
    
    This endpoint allows authenticated users to create tasks within a project.
    It enforces membership, validates phase and subphase relationships,
    and creates the task with proper relationships.
    
    Args:
        project_id: ID of the project to create the task in
        task: Task creation data from request body
        db: Database session dependency
        current_user: Current authenticated user object
        
    Returns:
        schemas.TaskOut: Created task details
        
    Raises:
        HTTPException: 404 if project not found
        HTTPException: 400 if phase or subphase IDs are invalid
    """
    # Enforce membership check
    require_membership(db, project_id, current_user)
    
    # Validate phase and subphase if provided
    if task.phase_id:
        phase = db.query(models.Phase).filter(
            models.Phase.id == task.phase_id,
            models.Phase.project_id == project_id
        ).first()
        if not phase:
            raise HTTPException(status_code=400, detail="Invalid phase ID")
    
    if task.subphase_id:
        subphase = db.query(models.SubPhase).filter(
            models.SubPhase.id == task.subphase_id,
            models.SubPhase.phase.has(project_id=project_id)
        ).first()
        if not subphase:
            raise HTTPException(status_code=400, detail="Invalid subphase ID")
    
    # Create the task with proper relationships
    db_task = models.Task(
        project_id=project_id,
        phase_id=task.phase_id,
        subphase_id=task.subphase_id,
        title=task.title,
        description=task.description,
        status=task.status,
        priority=task.priority,
        assigned_to_id=getattr(task, 'assigned_to_id', None),
        due_date=task.due_date,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    
    # Load the assigned user for the response
    if db_task.assigned_to_id:
        db.refresh(db_task.assigned_to)
    
    # Send notification if task is assigned to someone other than the creator
    if db_task.assigned_to_id and str(db_task.assigned_to_id) != str(current_user.id):
        project = db.query(models.Project).filter(models.Project.id == project_id).first()
        if project:
            notification_service.notify_task_assignment(
                db, 
                str(db_task.assigned_to_id), 
                db_task.title, 
                project.name,
                str(project_id)
            )
    
    # Convert to response format to match TaskOut schema
    task_dict = {
        "id": db_task.id,
        "project_id": db_task.project_id,
        "phase_id": db_task.phase_id,
        "subphase_id": db_task.subphase_id,
        "title": db_task.title,
        "description": db_task.description,
        "status": db_task.status.value if hasattr(db_task.status, 'value') else str(db_task.status),
        "priority": db_task.priority.value if hasattr(db_task.priority, 'value') else str(db_task.priority),
        "assigned_to_id": db_task.assigned_to_id,
        "due_date": db_task.due_date,
        "created_at": db_task.created_at,
        "updated_at": db_task.updated_at,
        "assigned_to": {
            "id": db_task.assigned_to.id,
            "name": db_task.assigned_to.name,
            "email": db_task.assigned_to.email,
            "role": db_task.assigned_to.role.value if hasattr(db_task.assigned_to.role, 'value') else str(db_task.assigned_to.role)
        } if db_task.assigned_to else None
    }
    
    return schemas.TaskOut.model_validate(task_dict)

@router.put("/projects/{project_id}/tasks/{task_id}", response_model=schemas.TaskOut)
def update_task(
    project_id: UUID,
    task_id: UUID,
    task_update: schemas.TaskUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Update an existing task in a project.
    
    This endpoint allows authenticated users to update task details,
    including title, description, status, priority, and due date.
    It enforces membership.
    
    Args:
        project_id: ID of the project containing the task
        task_id: ID of the task to update
        task_update: Updated task data from request body
        db: Database session dependency
        current_user: Current authenticated user object
        
    Returns:
        schemas.TaskOut: Updated task details
        
    Raises:
        HTTPException: 404 if task not found
    """
    # Enforce membership check
    require_membership(db, project_id, current_user)
    
    db_task = db.query(models.Task).filter(
        models.Task.id == task_id,
        models.Task.project_id == project_id
    ).first()
    
    if not db_task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    # Update task fields
    for field, value in task_update.model_dump(exclude_unset=True).items():
        setattr(db_task, field, value)
    
    db_task.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(db_task)
    
    # Load the assigned user for the response
    if db_task.assigned_to_id:
        db.refresh(db_task.assigned_to)
    
    # Convert to response format to match TaskOut schema
    task_dict = {
        "id": db_task.id,
        "project_id": db_task.project_id,
        "phase_id": db_task.phase_id,
        "subphase_id": db_task.subphase_id,
        "title": db_task.title,
        "description": db_task.description,
        "status": db_task.status.value if hasattr(db_task.status, 'value') else str(db_task.status),
        "priority": db_task.priority.value if hasattr(db_task.priority, 'value') else str(db_task.priority),
        "assigned_to_id": db_task.assigned_to_id,
        "due_date": db_task.due_date,
        "created_at": db_task.created_at,
        "updated_at": db_task.updated_at,
        "assigned_to": {
            "id": db_task.assigned_to.id,
            "name": db_task.assigned_to.name,
            "email": db_task.assigned_to.email,
            "role": db_task.assigned_to.role.value if hasattr(db_task.assigned_to.role, 'value') else str(db_task.assigned_to.role)
        } if db_task.assigned_to else None
    }
    
    return schemas.TaskOut.model_validate(task_dict)


@router.delete("/projects/{project_id}/tasks/{task_id}")
def delete_task(
    project_id: UUID,
    task_id: UUID,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Delete a task from a project.
    
    This endpoint allows authenticated users to delete tasks. It enforces
    membership and ensures the task exists.
    
    Args:
        project_id: ID of the project containing the task
        task_id: ID of the task to delete
        db: Database session dependency
        current_user: Current authenticated user object
        
    Returns:
        dict: Success message
        
    Raises:
        HTTPException: 404 if task not found
    """
    # Enforce membership check
    require_membership(db, project_id, current_user)
    
    db_task = db.query(models.Task).filter(
        models.Task.id == task_id,
        models.Task.project_id == project_id
    ).first()
    
    if not db_task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    db.delete(db_task)
    db.commit()
    return {"detail": "Task deleted successfully"}

@router.get("/projects/{project_id}/tasks", response_model=List[schemas.TaskOut])
def get_project_tasks(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Get all tasks for a project.
    
    This endpoint returns all tasks for a specific project.
    
    Args:
        project_id: ID of the project to get tasks for
        db: Database session dependency
        current_user: Current authenticated user object
        
    Returns:
        List[schemas.TaskOut]: List of task details
        
    Raises:
        HTTPException: 404 if project not found
    """
    # Enforce membership check
    require_membership(db, project_id, current_user)
    
    tasks = db.query(models.Task).filter(
        models.Task.project_id == project_id
    ).all()
    
    return tasks

@router.get("/tasks", response_model=List[schemas.TaskOut])
def get_user_tasks(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Get all tasks assigned to the current user.
    
    This endpoint returns all tasks assigned to the current authenticated user.
    
    Args:
        db: Database session dependency
        current_user: Current authenticated user object
        
    Returns:
        List[schemas.TaskOut]: List of task details
    """
    tasks = db.query(models.Task).filter(
        models.Task.assigned_to_id == current_user.id
    ).all()
    
    return tasks

@router.get("/tasks/{task_id}", response_model=schemas.TaskOut)
def get_task(
    task_id: UUID,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Get a specific task by ID.
    
    This endpoint returns a specific task if the user has access to it.
    
    Args:
        task_id: ID of the task to get
        db: Database session dependency
        current_user: Current authenticated user object
        
    Returns:
        schemas.TaskOut: Task details
        
    Raises:
        HTTPException: 404 if task not found
    """
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    # Check if user has access to the task (assigned to them or project member)
    if task.assigned_to_id != current_user.id:
        # Check if user is a member of the project
        is_member = db.execute(
            project_team.select().where(
                (project_team.c.project_id == str(task.project_id)) &
                (project_team.c.user_id == str(current_user.id))
            )
        ).first()
        
        if not is_member:
            raise HTTPException(status_code=403, detail="Access denied")
    
    return task

# ============ Invitation Endpoints ============

@router.post("/projects/{project_id}/invitations", response_model=schemas.InvitationOut)
def create_invitation(
    project_id: UUID,
    invitation: schemas.InvitationCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Create a new project invitation.
    
    This endpoint allows authorized users (project owners or team leads)
    to send invitations to new users to join their project. It validates
    permissions, checks for existing invitations, and creates a new one.
    
    Args:
        project_id: ID of the project to send the invitation for
        invitation: Invitation creation data from request body
        db: Database session dependency
        current_user: Current authenticated user object
        
    Returns:
        schemas.InvitationOut: Created invitation details
        
    Raises:
        HTTPException: 404 if project not found
        HTTPException: 403 if user does not have permission
        HTTPException: 400 if user is already a member or has a pending invitation
    """
    """Create a new project invitation"""
    # Check if user has permission to invite (project owner or team lead)
    project = db.query(models.Project).filter(models.Project.id == str(project_id)).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Check if current user is project owner or team lead
    user_project_role = db.execute(
        project_team.select().where(
            (project_team.c.project_id == str(project_id)) &
            (project_team.c.user_id == str(current_user.id))
        )
    ).first()
    
    if not user_project_role or user_project_role.role != "team_lead":
        if str(project.owner_id) != str(current_user.id):
            raise HTTPException(
                status_code=403,
                detail="Only team leads or the project owner can send invitations"
            )
    
    # Check if invited user exists
    invited_user = db.query(models.User).filter(models.User.id == invitation.invited_user_id).first()
    if not invited_user:
        raise HTTPException(status_code=404, detail="User to invite not found")
    
    # Check if user is already a member
    existing_member = db.execute(
        project_team.select().where(
            (project_team.c.project_id == str(project_id)) &
            (project_team.c.user_id == str(invitation.invited_user_id))
        )
    ).first()
    
    if existing_member:
        raise HTTPException(status_code=400, detail="User is already a member of this project")
    
    # Check if there's already a pending invitation
    existing_invitation = db.query(models.ProjectInvitation).filter(
        models.ProjectInvitation.project_id == str(project_id),
        models.ProjectInvitation.invited_user_id == str(invitation.invited_user_id),
        models.ProjectInvitation.status == "pending"
    ).first()
    
    if existing_invitation:
        raise HTTPException(status_code=400, detail="User already has a pending invitation")
    
    # Create invitation (expires in 7 days)
    expires_at = datetime.utcnow() + timedelta(days=7)
    
    db_invitation = models.ProjectInvitation(
        project_id=str(project_id),
        invited_user_id=str(invitation.invited_user_id),
        invited_by_id=str(current_user.id),
        role=invitation.role,
        message=invitation.message,
        expires_at=expires_at
    )
    
    db.add(db_invitation)
    db.commit()
    db.refresh(db_invitation)
    
    # Send team invitation notification
    notification_service.notify_team_invitation(
        db,
        str(invitation.invited_user_id),
        project.name,
        current_user.name,
        str(project_id)
    )
    
    # Convert to response format
    return {
        "id": db_invitation.id,
        "project_id": db_invitation.project_id,
        "invited_user_id": db_invitation.invited_user_id,
        "invited_by_id": db_invitation.invited_by_id,
        "role": db_invitation.role,
        "status": db_invitation.status,
        "message": db_invitation.message,
        "created_at": db_invitation.created_at,
        "expires_at": db_invitation.expires_at,
        "responded_at": db_invitation.responded_at,
        "project": {
            "id": project.id,
            "name": project.name,
            "description": project.description
        },
        "invited_by": {
            "id": current_user.id,
            "name": current_user.name,
            "email": current_user.email,
            "avatar": current_user.avatar,
            "role": current_user.role
        }
    }

@router.get("/invitations", response_model=List[schemas.InvitationOut])
def get_user_invitations(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Retrieve all invitations for the current authenticated user.
    
    This endpoint fetches all invitations that are pending and not expired
    for the current user.
    
    Args:
        db: Database session dependency
        current_user: Current authenticated user object
        
    Returns:
        List[schemas.InvitationOut]: List of invitation details
    """
    """Get all invitations for the current user"""
    invitations = db.query(models.ProjectInvitation).filter(
        models.ProjectInvitation.invited_user_id == str(current_user.id),
        models.ProjectInvitation.status == "pending",
        models.ProjectInvitation.expires_at > datetime.utcnow()
    ).all()
    
    # Convert to response format
    result = []
    for invitation in invitations:
        # Get project and inviter info
        project = db.query(models.Project).filter(models.Project.id == invitation.project_id).first()
        inviter = db.query(models.User).filter(models.User.id == invitation.invited_by_id).first()
        
        result.append({
            "id": invitation.id,
            "project_id": invitation.project_id,
            "invited_user_id": invitation.invited_user_id,
            "invited_by_id": invitation.invited_by_id,
            "role": invitation.role,
            "status": invitation.status,
            "message": invitation.message,
            "created_at": invitation.created_at,
            "expires_at": invitation.expires_at,
            "responded_at": invitation.responded_at,
            "project": {
                "id": project.id,
                "name": project.name,
                "description": project.description
            } if project else None,
            "invited_by": {
                "id": inviter.id,
                "name": inviter.name,
                "email": inviter.email,
                "avatar": inviter.avatar,
                "role": inviter.role
            } if inviter else None
        })
    
    return result

@router.post("/invitations/{invitation_id}/respond", response_model=schemas.InvitationOut)
def respond_to_invitation(
    invitation_id: UUID,
    response: schemas.InvitationResponse,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Accept or decline an invitation.
    
    This endpoint allows users to respond to project invitations. It
    validates the invitation, checks for expiration, and updates the
    invitation status. If accepted, it adds the user to the project team.
    
    Args:
        invitation_id: ID of the invitation to respond to
        response: Invitation response data from request body
        db: Database session dependency
        current_user: Current authenticated user object
        
    Returns:
        schemas.InvitationOut: Updated invitation details
        
    Raises:
        HTTPException: 404 if invitation not found
        HTTPException: 400 if invitation has already been responded to or expired
    """
    """Accept or decline an invitation"""
    invitation = db.query(models.ProjectInvitation).filter(
        models.ProjectInvitation.id == str(invitation_id),
        models.ProjectInvitation.invited_user_id == str(current_user.id)
    ).first()
    
    if not invitation:
        raise HTTPException(status_code=404, detail="Invitation not found")
    
    if invitation.status != "pending":
        raise HTTPException(status_code=400, detail="Invitation has already been responded to")
    
    if invitation.expires_at < datetime.utcnow():
        invitation.status = "expired"
        db.commit()
        raise HTTPException(status_code=400, detail="Invitation has expired")
    
    invitation.responded_at = datetime.utcnow()
    
    if response.action == "accept":
        invitation.status = "accepted"
        
        # Add user to project team
        db.execute(
            project_team.insert().values(
                project_id=invitation.project_id,
                user_id=invitation.invited_user_id,
                role=get_enum_role(invitation.role)
            )
        )
        
        db.commit()
        
        # Get project and inviter info for response
        project = db.query(models.Project).filter(models.Project.id == invitation.project_id).first()
        inviter = db.query(models.User).filter(models.User.id == invitation.invited_by_id).first()
        
        return {
            "id": invitation.id,
            "project_id": invitation.project_id,
            "invited_user_id": invitation.invited_user_id,
            "invited_by_id": invitation.invited_by_id,
            "role": invitation.role,
            "status": invitation.status,
            "message": invitation.message,
            "created_at": invitation.created_at,
            "expires_at": invitation.expires_at,
            "responded_at": invitation.responded_at,
            "project": {
                "id": project.id,
                "name": project.name,
                "description": project.description
            } if project else None,
            "invited_by": {
                "id": inviter.id,
                "name": inviter.name,
                "email": inviter.email,
                "avatar": inviter.avatar,
                "role": inviter.role
            } if inviter else None
        }
        
    elif response.action == "decline":
        invitation.status = "declined"
        db.commit()
        
        # Get project and inviter info for response
        project = db.query(models.Project).filter(models.Project.id == invitation.project_id).first()
        inviter = db.query(models.User).filter(models.User.id == invitation.invited_by_id).first()
        
        return {
            "id": invitation.id,
            "project_id": invitation.project_id,
            "invited_user_id": invitation.invited_user_id,
            "invited_by_id": invitation.invited_by_id,
            "role": invitation.role,
            "status": invitation.status,
            "message": invitation.message,
            "created_at": invitation.created_at,
            "expires_at": invitation.expires_at,
            "responded_at": invitation.responded_at,
            "project": {
                "id": project.id,
                "name": project.name,
                "description": project.description
            } if project else None,
            "invited_by": {
                "id": inviter.id,
                "name": inviter.name,
                "email": inviter.email,
                "avatar": inviter.avatar,
                "role": inviter.role
            } if inviter else None
        }
        
    else:
        raise HTTPException(status_code=400, detail="Invalid action. Use 'accept' or 'decline'")

@router.get("/projects/{project_id}/invitations", response_model=List[schemas.InvitationOut])
def get_project_invitations(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Retrieve all invitations for a specific project (project leads only).
    
    This endpoint allows authorized users (project leads) to view all
    invitations sent for a project.
    
    Args:
        project_id: ID of the project to view invitations for
        db: Database session dependency
        current_user: Current authenticated user object
        
    Returns:
        List[schemas.InvitationOut]: List of invitation details
        
    Raises:
        HTTPException: 404 if project not found
        HTTPException: 403 if user does not have permission
    """
    """Get all invitations for a project (project leads only)"""
    # Check permissions
    project = db.query(models.Project).filter(models.Project.id == str(project_id)).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    user_project_role = db.execute(
        project_team.select().where(
            (project_team.c.project_id == str(project_id)) &
            (project_team.c.user_id == str(current_user.id))
        )
    ).first()
    
    if not user_project_role or user_project_role.role != "team_lead":
        if str(project.owner_id) != str(current_user.id):
            raise HTTPException(
                status_code=403,
                detail="Only team leads or the project owner can view invitations"
            )
    
    invitations = db.query(models.ProjectInvitation).filter(
        models.ProjectInvitation.project_id == str(project_id)
    ).all()
    
    # Convert to response format
    result = []
    for invitation in invitations:
        # Get project and inviter info
        project = db.query(models.Project).filter(models.Project.id == invitation.project_id).first()
        inviter = db.query(models.User).filter(models.User.id == invitation.invited_by_id).first()
        invited_user = db.query(models.User).filter(models.User.id == invitation.invited_user_id).first()
        
        result.append({
            "id": invitation.id,
            "project_id": invitation.project_id,
            "invited_user_id": invitation.invited_user_id,
            "invited_by_id": invitation.invited_by_id,
            "role": invitation.role,
            "status": invitation.status,
            "message": invitation.message,
            "created_at": invitation.created_at,
            "expires_at": invitation.expires_at,
            "responded_at": invitation.responded_at,
            "project": {
                "id": project.id,
                "name": project.name,
                "description": project.description
            } if project else None,
            "invited_by": {
                "id": inviter.id,
                "name": inviter.name,
                "email": inviter.email,
                "avatar": inviter.avatar,
                "role": inviter.role
            } if inviter else None
        })
    
    return result

# ============ Notification Endpoints ============

@router.get("/notifications", response_model=List[schemas.NotificationOut])
def get_user_notifications(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0)
):
    """
    Retrieve user's notifications with pagination.
    
    This endpoint fetches notifications for the current authenticated user,
    including pagination. It also includes project information for each notification.
    
    Args:
        db: Database session dependency
        current_user: Current authenticated user object
        limit: Number of notifications to return per page
        offset: Number of notifications to skip
        
    Returns:
        List[schemas.NotificationOut]: List of notification details
    """
    """Get user's notifications with pagination"""
    notifications = (
        db.query(models.Notification)
        .filter(models.Notification.user_id == str(current_user.id))
        .order_by(models.Notification.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    
    # Add project info to notifications
    result = []
    for notification in notifications:
        notification_dict = {
            "id": notification.id,
            "user_id": notification.user_id,
            "project_id": notification.project_id,
            "type": notification.type.value,
            "title": notification.title,
            "message": notification.message,
            "is_read": notification.is_read,
            "is_email_sent": notification.is_email_sent,
            "created_at": notification.created_at,
            "read_at": notification.read_at,
            "project": None
        }
        
        if notification.project_id:
            project = db.query(models.Project).filter(models.Project.id == notification.project_id).first()
            if project:
                notification_dict["project"] = {
                    "id": project.id,
                    "name": project.name,
                    "description": project.description
                }
        
        result.append(notification_dict)
    
    return result

@router.get("/notifications/unread-count")
def get_unread_notifications_count(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Get count of unread notifications for the current user.
    
    This endpoint returns the number of unread notifications for the
    current authenticated user.
    
    Args:
        db: Database session dependency
        current_user: Current authenticated user object
        
    Returns:
        dict: Count of unread notifications
    """
    """Get count of unread notifications"""
    count = (
        db.query(models.Notification)
        .filter(
            models.Notification.user_id == str(current_user.id),
            models.Notification.is_read == False
        )
        .count()
    )
    return {"unread_count": count}

@router.post("/notifications/{notification_id}/mark-read")
def mark_notification_read(
    notification_id: UUID,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Mark a specific notification as read.
    
    This endpoint allows users to mark a single notification as read.
    
    Args:
        notification_id: ID of the notification to mark as read
        db: Database session dependency
        current_user: Current authenticated user object
        
    Returns:
        dict: Success message
        
    Raises:
        HTTPException: 404 if notification not found
    """
    """Mark a notification as read"""
    notification = (
        db.query(models.Notification)
        .filter(
            models.Notification.id == notification_id,
            models.Notification.user_id == str(current_user.id)
        )
        .first()
    )
    
    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")
    
    notification.is_read = True
    notification.read_at = datetime.utcnow()
    db.commit()
    
    return {"message": "Notification marked as read"}

@router.post("/notifications/mark-all-read")
def mark_all_notifications_read(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Mark all notifications for the current user as read.
    
    This endpoint allows users to mark all their notifications as read
    in one go.
    
    Args:
        db: Database session dependency
        current_user: Current authenticated user object
        
    Returns:
        dict: Success message
    """
    """Mark all user's notifications as read"""
    (
        db.query(models.Notification)
        .filter(
            models.Notification.user_id == str(current_user.id),
            models.Notification.is_read == False
        )
        .update({
            "is_read": True,
            "read_at": datetime.utcnow()
        })
    )
    db.commit()
    
    return {"message": "All notifications marked as read"}

@router.get("/notification-settings", response_model=schemas.NotificationSettingsOut)
def get_notification_settings(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Retrieve user's notification settings.
    
    This endpoint fetches the notification settings for the current
    authenticated user, creating default settings if none exist.
    
    Args:
        db: Database session dependency
        current_user: Current authenticated user object
        
    Returns:
        schemas.NotificationSettingsOut: User's notification settings
    """
    """Get user's notification settings"""
    settings = (
        db.query(models.UserNotificationSettings)
        .filter(models.UserNotificationSettings.user_id == str(current_user.id))
        .first()
    )
    
    if not settings:
        # Create default settings if none exist
        settings = models.UserNotificationSettings(
            user_id=str(current_user.id),
            email_notifications=True,
            task_assignments=True,
            project_updates=True
        )
        db.add(settings)
        db.commit()
        db.refresh(settings)
    
    return settings

@router.put("/notification-settings", response_model=schemas.NotificationSettingsOut)
def update_notification_settings(
    settings: schemas.NotificationSettingsCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Update user's notification settings.
    
    This endpoint allows users to update their notification preferences,
    including email notifications, task assignments, and project updates.
    
    Args:
        settings: Updated notification settings from request body
        db: Database session dependency
        current_user: Current authenticated user object
        
    Returns:
        schemas.NotificationSettingsOut: Updated notification settings
    """
    """Update user's notification settings"""
    db_settings = (
        db.query(models.UserNotificationSettings)
        .filter(models.UserNotificationSettings.user_id == str(current_user.id))
        .first()
    )
    
    if not db_settings:
        db_settings = models.UserNotificationSettings(
            user_id=str(current_user.id)
        )
        db.add(db_settings)
    
    db_settings.email_notifications = settings.email_notifications
    db_settings.task_assignments = settings.task_assignments
    db_settings.project_updates = settings.project_updates
    db_settings.updated_at = datetime.utcnow()
    
    db.commit()
    db.refresh(db_settings)
    
    return db_settings

# File upload endpoint for chat attachments
@router.post("/projects/{project_id}/chat/upload", response_model=dict)
async def upload_chat_file(
    project_id: str,
    file: UploadFile = File(...),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Upload a file for chat attachment.
    
    This endpoint allows authenticated users to upload files that can be
    attached to chat messages. It enforces membership and securely saves
    the file.
    
    Args:
        project_id: ID of the project to which the file belongs
        file: File object from FastAPI UploadFile
        current_user: Current authenticated user object
        db: Database session dependency
        
    Returns:
        dict: File information and access token
        
    Raises:
        HTTPException: 400 if file upload fails
    """
    """Upload a file for chat attachment"""
    # Check if user is project member
    require_membership(db, project_id, current_user)
    
    try:
        # Save file securely
        file_info = await file_service.save_file(file, project_id)
        
        # Create attachment record
        attachment = models.ChatAttachment(
            filename=file_info["filename"],
            original_filename=file_info["original_filename"],
            file_path=file_info["file_path"],
            file_size=file_info["file_size"],
            mime_type=file_info["mime_type"],
            uploaded_by_id=current_user.id
        )
        
        # Generate access token
        access_token = file_service.generate_access_token(
            str(attachment.id), 
            str(current_user.id)
        )
        attachment.access_token = access_token
        
        db.add(attachment)
        db.commit()
        db.refresh(attachment)
        
        return {
            "attachment_id": str(attachment.id),
            "filename": file_info["original_filename"],
            "file_size": file_info["file_size"],
            "mime_type": file_info["mime_type"],
            "access_token": access_token
        }
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# File download endpoint
@router.get("/projects/{project_id}/chat/files/{filename}")
async def download_chat_file(
    project_id: str,
    filename: str,
    token: str = Query(...),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Download a chat attachment file.
    
    This endpoint allows users to download files that have been uploaded
    for chat attachments. It verifies the access token and handles file
    retrieval and streaming.
    
    Args:
        project_id: ID of the project to which the file belongs
        filename: Name of the file to download
        token: Access token for file download
        current_user: Current authenticated user object
        db: Database session dependency
        
    Returns:
        FileResponse: FastAPI FileResponse object for file streaming
        
    Raises:
        HTTPException: 404 if file not found or access token is invalid
    """
    """Download a chat attachment file"""
    # Verify access token
    try:
        payload = file_service.verify_access_token(token)
        file_id = payload.get("file_id")
        user_id = payload.get("user_id")
        
        # Check if user is project member
        require_membership(db, project_id, current_user)
        
        # Get attachment
        attachment = db.query(models.ChatAttachment).filter(
            models.ChatAttachment.id == file_id,
            models.ChatAttachment.filename == filename
        ).first()
        
        if not attachment:
            raise HTTPException(status_code=404, detail="File not found")
        
        # Check if user has access to the message
        message = db.query(models.ChatMessage).filter(
            models.ChatMessage.id == attachment.message_id
        ).first()
        
        if not message or message.project_id != project_id:
            raise HTTPException(status_code=404, detail="File not found")
        
        # Return file
        file_path = file_service.get_file_path(project_id, filename)
        if not file_path.exists():
            raise HTTPException(status_code=404, detail="File not found")
        
        return FileResponse(
            path=file_path,
            filename=attachment.original_filename,
            media_type=attachment.mime_type
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail="Invalid access token")

# =============================================================================
# TIME TRACKING ENDPOINTS
# =============================================================================

@router.post("/projects/{project_id}/tasks/{task_id}/time-entries", response_model=schemas.TimeEntryOut)
def create_time_entry(
    project_id: UUID,
    task_id: UUID,
    time_entry: schemas.TimeEntryCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Create a new time entry for a specific task.
    
    This endpoint allows users to log time spent working on tasks,
    enabling time tracking and productivity analysis.
    """
    print(f"DEBUG: Creating time entry for project {project_id}, task {task_id}", file=sys.stderr)
    print(f"DEBUG: Time entry data: {time_entry}", file=sys.stderr)
    
    # Verify time tracking permissions
    require_time_tracking_permission(db, project_id, current_user, "create")
    
    # Verify task exists and belongs to the project
    task = db.query(models.Task).filter(
        models.Task.id == task_id,
        models.Task.project_id == project_id
    ).first()
    
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    # Calculate duration if end_time is provided
    duration_minutes = None
    duration_seconds = None
    if time_entry.end_time:
        # Ensure both datetimes are timezone-aware for proper subtraction
        start_time = time_entry.start_time
        end_time = time_entry.end_time
        
        # If start_time is timezone-naive, assume UTC
        if start_time.tzinfo is None:
            start_time = start_time.replace(tzinfo=timezone.utc)
        
        # If end_time is timezone-naive, assume UTC
        if end_time.tzinfo is None:
            end_time = end_time.replace(tzinfo=timezone.utc)
        
        duration = end_time - start_time
        duration_seconds = int(duration.total_seconds())
        duration_minutes = round(duration_seconds / 60, 2)
    
    # Create the time entry
    db_time_entry = models.TimeEntry(
        user_id=current_user.id,
        task_id=task_id,
        project_id=project_id,
        start_time=time_entry.start_time,
        end_time=time_entry.end_time,
        duration_minutes=duration_minutes,
        duration_seconds=duration_seconds,
        description=time_entry.description,
        is_billable=time_entry.is_billable,
        hourly_rate=time_entry.hourly_rate
    )
    
    # Validate duration if provided
    if duration_minutes is not None:
        if not validate_time_entry_duration(duration_minutes):
            raise HTTPException(
                status_code=400, 
                detail="Invalid time duration. Maximum allowed is 24 hours per entry."
            )
    
    db.add(db_time_entry)
    db.commit()
    db.refresh(db_time_entry)
    
    # Log audit event
    log_time_tracking_audit(
        db=db,
        user_id=current_user.id,
        action="create",
        time_entry_id=db_time_entry.id,
        project_id=project_id,
        details={
            "task_id": str(task_id),
            "duration_minutes": duration_minutes,
            "is_billable": time_entry.is_billable
        }
    )
    
    # Load related data for response
    db.refresh(db_time_entry.user)
    db.refresh(db_time_entry.task)
    db.refresh(db_time_entry.project)
    
    return db_time_entry

@router.get("/projects/{project_id}/time-entries", response_model=List[schemas.TimeEntryOut])
def get_project_time_entries(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Get all time entries for a project.
    
    This endpoint returns all time entries for a specific project,
    allowing for project-wide time tracking analysis.
    """
    # Verify project membership
    require_membership(db, project_id, current_user)
    
    time_entries = db.query(models.TimeEntry).filter(
        models.TimeEntry.project_id == project_id
    ).order_by(models.TimeEntry.start_time.desc()).all()
    
    # Load related data for each entry and ensure status is not None
    for entry in time_entries:
        db.refresh(entry.user)
        db.refresh(entry.task)
        db.refresh(entry.project)
        # Ensure status is not None
        if entry.status is None:
            entry.status = "pending"
    
    return time_entries

@router.get("/tasks/{task_id}/time-entries", response_model=List[schemas.TimeEntryOut])
def get_task_time_entries(
    task_id: UUID,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Get all time entries for a specific task.
    
    This endpoint returns all time entries for a specific task,
    allowing for detailed task-level time tracking analysis.
    """
    # Get the task and verify project membership
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    require_membership(db, task.project_id, current_user)
    
    time_entries = db.query(models.TimeEntry).filter(
        models.TimeEntry.task_id == task_id
    ).order_by(models.TimeEntry.start_time.desc()).all()
    
    # Load related data for each entry
    for entry in time_entries:
        db.refresh(entry.user)
        db.refresh(entry.task)
        db.refresh(entry.project)
    
    return time_entries

@router.put("/time-entries/{entry_id}", response_model=schemas.TimeEntryOut)
def update_time_entry(
    entry_id: UUID,
    time_entry_update: schemas.TimeEntryUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Update an existing time entry.
    
    This endpoint allows users to update time entry details,
    such as adding an end time or updating the description.
    Users can only modify their own entries unless they are team leads or project managers.
    """
    # Get the time entry
    db_time_entry = db.query(models.TimeEntry).filter(
        models.TimeEntry.id == entry_id
    ).first()
    
    if not db_time_entry:
        raise HTTPException(status_code=404, detail="Time entry not found")
    
    # Check if user can modify this time entry
    if not can_modify_time_entry(db, db_time_entry, current_user):
        raise HTTPException(
            status_code=403, 
            detail="You can only modify your own time entries unless you are a team lead or project manager"
        )
    
    # Update fields if provided
    if time_entry_update.duration_seconds is not None:
        # Use the provided duration in seconds (for pause/resume scenarios)
        db_time_entry.duration_seconds = time_entry_update.duration_seconds
        db_time_entry.duration_minutes = round(time_entry_update.duration_seconds / 60, 2)  # Convert to minutes with 2 decimal places
        print(f"DEBUG: Updated time entry {entry_id} with duration_seconds={time_entry_update.duration_seconds}, duration_minutes={db_time_entry.duration_minutes}")
    elif time_entry_update.duration_minutes is not None:
        # Use the provided duration in minutes (for pause/resume scenarios)
        db_time_entry.duration_minutes = time_entry_update.duration_minutes
        db_time_entry.duration_seconds = time_entry_update.duration_minutes * 60  # Convert to seconds
    elif time_entry_update.end_time is not None:
        db_time_entry.end_time = time_entry_update.end_time
        # Recalculate duration only if no manual duration provided
        if db_time_entry.start_time and db_time_entry.end_time:
            # Ensure both datetimes are timezone-aware for proper subtraction
            start_time = db_time_entry.start_time
            end_time = db_time_entry.end_time
            
            # If start_time is timezone-naive, assume UTC
            if start_time.tzinfo is None:
                start_time = start_time.replace(tzinfo=timezone.utc)
            
            # If end_time is timezone-naive, assume UTC
            if end_time.tzinfo is None:
                end_time = end_time.replace(tzinfo=timezone.utc)
            
            duration = end_time - start_time
            db_time_entry.duration_minutes = int(duration.total_seconds() / 60)
    
    if time_entry_update.description is not None:
        db_time_entry.description = time_entry_update.description
    
    if time_entry_update.is_billable is not None:
        db_time_entry.is_billable = time_entry_update.is_billable
    
    if time_entry_update.hourly_rate is not None:
        db_time_entry.hourly_rate = time_entry_update.hourly_rate
    
    # Validate duration if provided
    if db_time_entry.duration_minutes is not None:
        if not validate_time_entry_duration(db_time_entry.duration_minutes):
            raise HTTPException(
                status_code=400, 
                detail="Invalid time duration. Maximum allowed is 24 hours per entry."
            )
    
    db_time_entry.updated_at = datetime.utcnow()
    
    db.commit()
    db.refresh(db_time_entry)
    
    # Log audit event
    log_time_tracking_audit(
        db=db,
        user_id=current_user.id,
        action="update",
        time_entry_id=db_time_entry.id,
        project_id=db_time_entry.project_id,
        details={
            "updated_fields": {
                "duration_seconds": time_entry_update.duration_seconds,
                "duration_minutes": time_entry_update.duration_minutes,
                "end_time": time_entry_update.end_time,
                "description": time_entry_update.description,
                "is_billable": time_entry_update.is_billable,
                "hourly_rate": time_entry_update.hourly_rate
            }
        }
    )
    
    # Load related data for response
    db.refresh(db_time_entry.user)
    db.refresh(db_time_entry.task)
    db.refresh(db_time_entry.project)
    
    return db_time_entry

@router.delete("/time-entries/{entry_id}")
def delete_time_entry(
    entry_id: UUID,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Delete a time entry.
    
    This endpoint allows team leads and project managers to delete time entries.
    Regular team members cannot delete time entries for security reasons.
    """
    # Get the time entry
    db_time_entry = db.query(models.TimeEntry).filter(
        models.TimeEntry.id == entry_id
    ).first()
    
    if not db_time_entry:
        raise HTTPException(status_code=404, detail="Time entry not found")
    
    # Verify time tracking permissions for delete action
    require_time_tracking_permission(db, db_time_entry.project_id, current_user, "delete")
    
    # Log audit event before deletion
    log_time_tracking_audit(
        db=db,
        user_id=current_user.id,
        action="delete",
        time_entry_id=db_time_entry.id,
        project_id=db_time_entry.project_id,
        details={
            "deleted_entry": {
                "user_id": str(db_time_entry.user_id),
                "task_id": str(db_time_entry.task_id),
                "duration_minutes": db_time_entry.duration_minutes,
                "is_billable": db_time_entry.is_billable
            }
        }
    )
    
    db.delete(db_time_entry)
    db.commit()
    
    return {"message": "Time entry deleted successfully"}

@router.post("/time-entries/{entry_id}/approve")
def approve_time_entry(
    entry_id: UUID,
    approval_data: dict = Body(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Approve a time entry.
    
    This endpoint allows team leads and project managers to approve time entries.
    """
    # Get the time entry
    db_time_entry = db.query(models.TimeEntry).filter(
        models.TimeEntry.id == entry_id
    ).first()
    
    if not db_time_entry:
        raise HTTPException(status_code=404, detail="Time entry not found")
    
    # Verify time tracking permissions for approve action
    require_time_tracking_permission(db, db_time_entry.project_id, current_user, "approve")
    
    # Update approval status
    db_time_entry.status = "approved"
    db_time_entry.approved_by_id = current_user.id
    db_time_entry.approved_at = datetime.utcnow()
    db_time_entry.approval_notes = approval_data.get("notes", "")
    
    db.commit()
    db.refresh(db_time_entry)
    
    # Log audit event
    log_time_tracking_audit(
        db=db,
        user_id=current_user.id,
        action="approve",
        time_entry_id=db_time_entry.id,
        project_id=db_time_entry.project_id,
        details={
            "approval_notes": approval_data.get("notes", ""),
            "status": "approved"
        }
    )
    
    return {"message": "Time entry approved successfully"}

@router.post("/time-entries/{entry_id}/reject")
def reject_time_entry(
    entry_id: UUID,
    rejection_data: dict = Body(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Reject a time entry.
    
    This endpoint allows team leads and project managers to reject time entries.
    """
    # Get the time entry
    db_time_entry = db.query(models.TimeEntry).filter(
        models.TimeEntry.id == entry_id
    ).first()
    
    if not db_time_entry:
        raise HTTPException(status_code=404, detail="Time entry not found")
    
    # Verify time tracking permissions for approve action
    require_time_tracking_permission(db, db_time_entry.project_id, current_user, "approve")
    
    # Update approval status
    db_time_entry.status = "rejected"
    db_time_entry.approved_by_id = current_user.id
    db_time_entry.approved_at = datetime.utcnow()
    db_time_entry.approval_notes = rejection_data.get("notes", "")
    
    db.commit()
    db.refresh(db_time_entry)
    
    # Log audit event
    log_time_tracking_audit(
        db=db,
        user_id=current_user.id,
        action="reject",
        time_entry_id=db_time_entry.id,
        project_id=db_time_entry.project_id,
        details={
            "rejection_notes": rejection_data.get("notes", ""),
            "status": "rejected"
        }
    )
    
    return {"message": "Time entry rejected successfully"}

@router.get("/debug/time-entries/{project_id}")
def debug_time_entries(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Debug endpoint to check time entries data
    """
    # Verify project membership
    require_membership(db, project_id, current_user)
    
    # Get all time entries for the project
    time_entries = db.query(models.TimeEntry).filter(
        models.TimeEntry.project_id == project_id
    ).all()
    
    debug_data = []
    for entry in time_entries:
        debug_data.append({
            "id": str(entry.id),
            "start_time": entry.start_time.isoformat() if entry.start_time else None,
            "end_time": entry.end_time.isoformat() if entry.end_time else None,
            "duration_minutes": entry.duration_minutes,
            "duration_seconds": entry.duration_seconds,
            "is_billable": entry.is_billable,
            "description": entry.description,
            "created_at": entry.created_at.isoformat() if entry.created_at else None,
            "updated_at": entry.updated_at.isoformat() if entry.updated_at else None
        })
    
    return {
        "project_id": str(project_id),
        "total_entries": len(time_entries),
        "entries": debug_data
    }

@router.get("/projects/{project_id}/time-summary", response_model=schemas.TimeEntrySummary)
def get_project_time_summary(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Get time tracking summary for a project.
    
    This endpoint provides aggregated time tracking data for project reporting.
    """
    # Verify project membership
    require_membership(db, project_id, current_user)
    
    # Get all time entries for the project
    time_entries = db.query(models.TimeEntry).filter(
        models.TimeEntry.project_id == project_id
    ).all()
    
    # Calculate summary statistics
    total_minutes = sum(float(entry.duration_minutes or 0) for entry in time_entries)
    total_hours = total_minutes / 60.0
    
    # Debug logging
    print(f"DEBUG: Time summary calculation - {len(time_entries)} entries")
    for entry in time_entries:
        print(f"DEBUG: Entry {entry.id}: duration_minutes={entry.duration_minutes}, duration_seconds={entry.duration_seconds}")
    print(f"DEBUG: Total minutes: {total_minutes}, Total hours: {total_hours}")
    
    billable_entries = [entry for entry in time_entries if entry.is_billable]
    billable_minutes = sum(float(entry.duration_minutes or 0) for entry in billable_entries)
    billable_hours = billable_minutes / 60.0
    
    total_entries = len(time_entries)
    average_session_length = total_minutes / total_entries if total_entries > 0 else 0.0
    
    # Calculate total billable amount
    total_billable_amount = None
    if billable_entries:
        total_amount = 0
        for entry in billable_entries:
            if entry.hourly_rate and entry.duration_minutes:
                hours = float(entry.duration_minutes) / 60.0
                total_amount += float(entry.hourly_rate) * hours
        total_billable_amount = Decimal(str(total_amount))
    
    return schemas.TimeEntrySummary(
        total_minutes=total_minutes,
        total_hours=total_hours,
        billable_minutes=billable_minutes,
        billable_hours=billable_hours,
        total_entries=total_entries,
        average_session_minutes=average_session_length,
        total_billable_amount=total_billable_amount
    )

# =============================================================================
# ANALYTICS ENDPOINTS
# =============================================================================

@router.get("/projects/{project_id}/analytics", response_model=schemas.ProjectAnalytics)
def get_project_analytics(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Get comprehensive analytics for a project.
    
    This endpoint provides detailed project analytics including task metrics,
    time tracking data, progress analysis, and team performance insights.
    """
    # Verify project membership
    require_membership(db, project_id, current_user)
    
    # Get project data
    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Get all tasks for the project
    tasks = db.query(models.Task).filter(models.Task.project_id == project_id).all()
    
    # Calculate task metrics
    total_tasks = len(tasks)
    completed_tasks = len([t for t in tasks if t.status.value == 'done'])
    in_progress_tasks = len([t for t in tasks if t.status.value == 'in_progress'])
    pending_tasks = len([t for t in tasks if t.status.value == 'todo'])
    completion_rate = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
    

    

    
    # Get time tracking data
    time_entries = db.query(models.TimeEntry).filter(
        models.TimeEntry.project_id == project_id
    ).all()
    

    
    total_time_logged = sum(float(entry.duration_minutes or 0) for entry in time_entries)
    total_time_logged_hours = total_time_logged / 60.0
    average_task_duration = total_time_logged / total_tasks if total_tasks > 0 else 0.0
    
    # Calculate progress by phase
    phases = db.query(models.Phase).filter(models.Phase.project_id == project_id).all()
    phase_progress = []
    for phase in phases:
        phase_tasks = [t for t in tasks if str(t.phase_id) == str(phase.id)]
        phase_completed = len([t for t in phase_tasks if t.status.value == 'done'])
        phase_progress_rate = (phase_completed / len(phase_tasks) * 100) if phase_tasks else 0
        phase_progress.append({
            "phaseId": str(phase.id),
            "phaseName": phase.name,
            "totalTasks": len(phase_tasks),
            "completedTasks": phase_completed,
            "progressRate": phase_progress_rate
        })
    
    # Calculate team metrics
    team_members = db.query(models.User).join(models.project_team).filter(
        models.project_team.c.project_id == project_id
    ).all()
    
    active_team_members = len(team_members)
    team_productivity = completion_rate  # Simple productivity metric
    
    # Calculate member contributions
    member_contributions = []
    for member in team_members:
        member_tasks = [t for t in tasks if str(t.assigned_to_id) == str(member.id)]
        member_completed = len([t for t in member_tasks if t.status.value == 'done'])
        member_time = sum(float(entry.duration_minutes or 0) for entry in time_entries if str(entry.user_id) == str(member.id))
        
        member_contributions.append({
            "userId": str(member.id),
            "userName": member.name,
            "tasksAssigned": len(member_tasks),
            "tasksCompleted": member_completed,
            "timeLoggedMinutes": member_time,
            "contributionRate": (member_completed / len(member_tasks) * 100) if member_tasks else 0
        })
    
    # Calculate risk metrics
    overdue_tasks = len([t for t in tasks if t.due_date and t.due_date < datetime.utcnow() and t.status.value != 'done'])
    high_priority_tasks = len([t for t in tasks if t.priority.value in ['high', 'urgent']])
    
    # Risk score calculation: Lower score = lower risk
    # Base risk: 0-100 scale where 0 = no risk, 100 = high risk
    if total_tasks == 0:
        risk_score = 0.0
    elif completed_tasks == total_tasks:
        # All tasks completed = very low risk
        risk_score = 5.0
    else:
        # Calculate risk based on overdue and high priority incomplete tasks
        overdue_risk = (overdue_tasks / (total_tasks - completed_tasks) * 50) if (total_tasks - completed_tasks) > 0 else 0
        priority_risk = (high_priority_tasks / total_tasks * 30) if total_tasks > 0 else 0
        completion_risk = ((total_tasks - completed_tasks) / total_tasks * 20) if total_tasks > 0 else 0
        risk_score = min(100.0, overdue_risk + priority_risk + completion_risk)
    
    # Calculate weekly velocity (simplified)
    weekly_velocity = []
    
    # For now, let's just show the current week with all time entries
    current_week_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=datetime.utcnow().weekday())
    current_week_end = datetime.utcnow()
    
    # Get all tasks completed in current week
    current_week_tasks = [t for t in tasks if t.updated_at and current_week_start <= t.updated_at <= current_week_end and t.status.value == 'done']
    
    # Get all time entries in current week
    current_week_time_entries = [entry for entry in time_entries 
                               if entry.start_time and current_week_start <= entry.start_time <= current_week_end]
    current_week_time_logged = sum(entry.duration_minutes or 0 for entry in current_week_time_entries)
    

    
    # Add current week
    weekly_velocity.append({
        "week": current_week_start.strftime("%Y-%m-%d"),
        "tasksCompleted": len(current_week_tasks),
        "timeLogged": current_week_time_logged
    })
    
    # Add 3 more weeks with 0 data for now
    for i in range(1, 4):
        week_start = current_week_start - timedelta(weeks=i)
        weekly_velocity.append({
            "week": week_start.strftime("%Y-%m-%d"),
            "tasksCompleted": 0,
            "timeLogged": 0
        })
    
    # Calculate average task completion time (simplified - using total time / completed tasks)
    average_task_completion_time = total_time_logged / completed_tasks if completed_tasks > 0 else 0.0
    
    analytics_response = schemas.ProjectAnalytics(
        project_id=project_id,
        project_name=project.name,
        total_tasks=total_tasks,
        completed_tasks=completed_tasks,
        in_progress_tasks=in_progress_tasks,
        pending_tasks=pending_tasks,
        completion_rate=completion_rate,
        total_time_logged=total_time_logged,
        total_time_logged_hours=total_time_logged_hours,
        average_task_duration=average_task_duration,
        average_task_completion_time=average_task_completion_time,
        estimated_vs_actual_time=0.0,  # Placeholder for future implementation
        overall_progress=completion_rate,
        phase_progress=phase_progress,
        weekly_velocity=weekly_velocity,
        active_team_members=active_team_members,
        team_productivity=team_productivity,
        member_contributions=member_contributions,
        overdue_tasks=overdue_tasks,
        high_priority_tasks=high_priority_tasks,
        risk_score=risk_score
    )
    

    
    return analytics_response

@router.get("/dashboard/metrics", response_model=schemas.DashboardMetrics)
def get_dashboard_metrics(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Get dashboard overview metrics.
    
    This endpoint provides high-level metrics for the main dashboard view,
    including project counts, task statistics, and recent activity.
    """
    # Get user's projects
    user_projects = db.query(models.Project).join(models.project_team).filter(
        models.project_team.c.user_id == current_user.id
    ).all()
    
    # Calculate project metrics
    total_projects = len(user_projects)
    active_projects = len([p for p in user_projects if p.status == models.ProjectStatus.active])
    completed_projects = len([p for p in user_projects if p.status == models.ProjectStatus.completed])
    
    # Get all tasks across user's projects
    project_ids = [p.id for p in user_projects]
    all_tasks = db.query(models.Task).filter(models.Task.project_id.in_(project_ids)).all()
    
    total_tasks = len(all_tasks)
    completed_tasks = len([t for t in all_tasks if t.status == models.TaskStatus.done])
    
    # Get time tracking data
    time_entries = db.query(models.TimeEntry).filter(
        models.TimeEntry.user_id == current_user.id
    ).all()
    
    total_time_logged = sum(float(entry.duration_minutes or 0) for entry in time_entries)
    
    # Get team members across all projects
    team_members = set()
    for project in user_projects:
        project_members = db.query(models.User).join(models.project_team).filter(
            models.project_team.c.project_id == project.id
        ).all()
        team_members.update([m.id for m in project_members])
    
    # Get recent activity (simplified)
    recent_activity = []
    recent_tasks = db.query(models.Task).filter(
        models.Task.project_id.in_(project_ids),
        models.Task.updated_at >= datetime.utcnow() - timedelta(days=7)
    ).order_by(models.Task.updated_at.desc()).limit(10).all()
    
    for task in recent_tasks:
        recent_activity.append({
            "type": "task_update",
            "task_id": str(task.id),
            "task_title": task.title,
            "project_id": str(task.project_id),
            "status": task.status,
            "updated_at": task.updated_at.isoformat()
        })
    
    # Calculate overdue tasks
    overdue_tasks = len([t for t in all_tasks if t.due_date and t.due_date < datetime.utcnow() and t.status != models.TaskStatus.done])
    
    # Calculate active team members (users who have logged time in the last 30 days)
    active_team_members = db.query(models.TimeEntry.user_id).filter(
        models.TimeEntry.user_id.in_(list(team_members)),
        models.TimeEntry.created_at >= datetime.utcnow() - timedelta(days=30)
    ).distinct().count()
    
    return schemas.DashboardMetrics(
        total_projects=total_projects,
        active_projects=active_projects,
        completed_projects=completed_projects,
        total_tasks=total_tasks,
        completed_tasks=completed_tasks,
        overdue_tasks=overdue_tasks,
        total_time_logged=total_time_logged,
        active_team_members=active_team_members,
        recent_activity=recent_activity
    )

# =============================================================================
# SMART TASK MANAGEMENT ENDPOINTS
# =============================================================================

@router.post("/projects/{project_id}/tasks/smart-prioritization")
def smart_task_prioritization(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Apply AI-powered smart prioritization to project tasks.
    
    This endpoint analyzes task dependencies, deadlines, and team capacity
    to suggest optimal task prioritization.
    """
    # Verify project membership and lead role
    require_membership(db, project_id, current_user)
    require_lead_role(db, project_id, current_user)
    
    # Get all tasks for the project
    tasks = db.query(models.Task).filter(models.Task.project_id == project_id).all()
    
    # Simple prioritization algorithm (can be enhanced with AI)
    prioritized_tasks = []
    
    for task in tasks:
        priority_score = 0
        
        # Factor in current priority
        if task.priority == models.Priority.urgent:
            priority_score += 100
        elif task.priority == models.Priority.high:
            priority_score += 80
        elif task.priority == models.Priority.medium:
            priority_score += 60
        else:
            priority_score += 40
        
        # Factor in due date
        if task.due_date:
            days_until_due = (task.due_date - datetime.utcnow()).days
            if days_until_due < 0:  # Overdue
                priority_score += 50
            elif days_until_due <= 3:  # Due soon
                priority_score += 30
            elif days_until_due <= 7:  # Due this week
                priority_score += 20
        
        # Factor in task status
        if task.status == models.TaskStatus.in_progress:
            priority_score += 10
        
        prioritized_tasks.append({
            "task_id": str(task.id),
            "task_title": task.title,
            "current_priority": task.priority,
            "suggested_priority": "high" if priority_score >= 80 else "medium" if priority_score >= 60 else "low",
            "priority_score": priority_score,
            "reasoning": f"Score: {priority_score} - Based on current priority, due date, and status"
        })
    
    # Sort by priority score
    prioritized_tasks.sort(key=lambda x: x["priority_score"], reverse=True)
    
    return {
        "project_id": str(project_id),
        "prioritization_date": datetime.utcnow().isoformat(),
        "total_tasks": len(tasks),
        "prioritized_tasks": prioritized_tasks
    }

@router.post("/projects/{project_id}/tasks/auto-schedule")
def auto_schedule_tasks(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Automatically schedule tasks based on team capacity and dependencies.
    
    This endpoint suggests optimal task scheduling considering team availability,
    task dependencies, and project deadlines.
    """
    # Verify project membership and lead role
    require_membership(db, project_id, current_user)
    require_lead_role(db, project_id, current_user)
    
    # Get project tasks and team members
    tasks = db.query(models.Task).filter(models.Task.project_id == project_id).all()
    team_members = db.query(models.User).join(models.project_team).filter(
        models.project_team.c.project_id == project_id
    ).all()
    
    # Simple scheduling algorithm (can be enhanced with AI)
    scheduled_tasks = []
    
    for task in tasks:
        if task.status == models.TaskStatus.todo:
            # Find team member with least workload
            member_workloads = {}
            for member in team_members:
                member_tasks = [t for t in tasks if t.assigned_to_id == member.id and t.status != models.TaskStatus.done]
                member_workloads[member.id] = len(member_tasks)
            
            if member_workloads:
                suggested_assignee = min(member_workloads, key=member_workloads.get)
                suggested_assignee_name = next(m.name for m in team_members if m.id == suggested_assignee)
                
                # Estimate duration based on priority
                estimated_hours = 4 if task.priority in [models.Priority.high, models.Priority.urgent] else 8
                
                scheduled_tasks.append({
                    "task_id": str(task.id),
                    "task_title": task.title,
                    "suggested_assignee": str(suggested_assignee),
                    "suggested_assignee_name": suggested_assignee_name,
                    "estimated_hours": estimated_hours,
                    "reasoning": f"Assigned to {suggested_assignee_name} (lowest workload: {member_workloads[suggested_assignee]} tasks)"
                })
    
    return {
        "project_id": str(project_id),
        "scheduling_date": datetime.utcnow().isoformat(),
        "total_tasks_scheduled": len(scheduled_tasks),
        "scheduled_tasks": scheduled_tasks
    }