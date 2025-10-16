# =============================================================================
# ai_assist.py
# -----------------------------------------------------------------------------
# Provides an endpoint for an AI assistant that helps project leads by
# summarizing project tasks and answering questions using Together.ai's API.
# Includes authentication, project access control, and prompt construction.
# =============================================================================

from fastapi import APIRouter, Depends, HTTPException  # FastAPI imports for routing and dependencies
from sqlalchemy.orm import Session, selectinload               # SQLAlchemy ORM for DB session and eager loading
from .. import models                                          # Import project models
from ..core.auth import get_current_user                            # Auth dependency for current user
from ..core.database import SessionLocal                            # DB session factory
from ..core.security import require_lead_role                       # Security helpers
from ..core.rate_limiter import ai_rate_limiter                     # Rate limiting
from pydantic import BaseModel                                 # Pydantic for request validation
import os, requests, json                                      # Standard libraries for env, HTTP, JSON
from uuid import UUID                                          # UUID type for project/user IDs
from datetime import datetime                                  # For timestamps
import sys                                                     # For debug printing to stderr

# Initialize FastAPI router for this module
router = APIRouter()

# Debug print to confirm router initialization
print(" ai_assist router initialized", file=sys.stderr, flush=True)

# -----------------------------------------------------------------------------
# Pydantic model for the assistant query payload
# -----------------------------------------------------------------------------
class AssistantQuery(BaseModel):
    project_id: UUID  # The project to assist with
    message: str      # The user's question or request

# -----------------------------------------------------------------------------
# Dependency to get a database session
# -----------------------------------------------------------------------------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# -----------------------------------------------------------------------------
# Main AI assistant endpoint
# -----------------------------------------------------------------------------
@router.post("/ai/assistant")
def ai_project_assistant(
    query: AssistantQuery,                          # Request body: project_id and message
    db: Session = Depends(get_db),                  # DB session dependency
    current_user: models.User = Depends(get_current_user)  # Authenticated user
):
    # Debug: Log incoming request details
    print(" Received POST /api/ai/assistant", file=sys.stderr, flush=True)
    print(f" User: {current_user.email}, ID: {current_user.id}", file=sys.stderr, flush=True)
    print(f" Project ID received: {query.project_id}", file=sys.stderr, flush=True)
    print(f" User message: {query.message}", file=sys.stderr, flush=True)

    # Rate limiting
    if not ai_rate_limiter.is_allowed(str(current_user.id)):
        raise HTTPException(status_code=429, detail="Rate limit exceeded. Please try again later.")

    # Enforce lead-only access
    try:
        require_lead_role(db, query.project_id, current_user)
    except HTTPException as e:
        print(f"!! Access denied: {e.detail}", file=sys.stderr, flush=True)
        raise e

    # Get Together.ai API key from environment only
    api_key = os.getenv("TOGETHER_API_KEY")
    if not api_key:
        print("!! No TOGETHER_API_KEY in environment", file=sys.stderr, flush=True)
        raise HTTPException(status_code=500, detail="AI service not configured")

    # -------------------------------------------------------------------------
    # Load the project from the database, including its tasks
    # -------------------------------------------------------------------------
    project = db.query(models.Project)\
        .options(selectinload(models.Project.tasks))\
        .filter(models.Project.id == str(query.project_id))\
        .first()

    # If project not found, return 404
    if not project:
        print("!! Project not found in database", file=sys.stderr, flush=True)
        raise HTTPException(status_code=404, detail="Project not found")



    # -------------------------------------------------------------------------
    # Summarize project tasks for AI context (with safety limits)
    # -------------------------------------------------------------------------
    task_summaries = []
    for task in project.tasks[:20]:  # Limit to 20 tasks
        task_summary = f"- {task.title} (Status: {task.status}, Due: {task.due_date.strftime('%Y-%m-%d') if task.due_date else 'N/A'})"
        task_summaries.append(task_summary)
    
    task_summary = "\n".join(task_summaries) or "No tasks found."
    
    # Truncate if too long
    if len(task_summary) > 2000:
        task_summary = task_summary[:2000] + "... (truncated)"

    print(f" Task Summary:\n{task_summary}", file=sys.stderr, flush=True)

    # -------------------------------------------------------------------------
    # Construct the prompt for the AI model (with safety limits)
    # -------------------------------------------------------------------------
    # Sanitize user message
    safe_message = str(query.message)[:500] if query.message else ""
    safe_project_name = str(project.name)[:100] if project.name else "Untitled Project"
    safe_description = str(project.description)[:300] if project.description else ""
    
    prompt = f"""
You are a private AI assistant for the team lead of a software project.

Project Name: {safe_project_name}
Description: {safe_description}

Tasks:
{task_summary}

Current Date: {datetime.utcnow().strftime('%Y-%m-%d')}

The user asks: \"{safe_message}\"

Respond in a short, helpful, and professional tone.
"""

    print(" Sending prompt to Together API...", file=sys.stderr, flush=True)

    # -------------------------------------------------------------------------
    # Call Together.ai API with the constructed prompt
    # -------------------------------------------------------------------------
    response = requests.post(
        "https://api.together.xyz/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        },
        json={
            "model": "meta-llama/Llama-3-8b-chat-hf",
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 300,
            "temperature": 0.7
        }
    )

    print(f"📡 Together API response code: {response.status_code}", file=sys.stderr, flush=True)

    # If the API call fails, return 500
    if response.status_code != 200:
        print(f"!! Together API Error: {response.text}", file=sys.stderr, flush=True)
        raise HTTPException(status_code=500, detail="AI service failed")

    # -------------------------------------------------------------------------
    # Parse and return the AI's response
    # -------------------------------------------------------------------------
    try:
        parsed = response.json()
        print(f" AI response parsed:\n{json.dumps(parsed, indent=2)}", file=sys.stderr, flush=True)
        return {
            "role": "assistant",
            "content": parsed["choices"][0]["message"]["content"]
        }
    except Exception as e:
        print(f"!! Error parsing AI response: {e}", file=sys.stderr, flush=True)
        raise HTTPException(status_code=500, detail="Invalid AI response")