from fastapi import APIRouter, Depends, HTTPException
from ..core.auth import get_current_user
from .. import models
from ..core.rate_limiter import ai_rate_limiter
from ..core.database import SessionLocal
from pydantic import BaseModel
from typing import Dict, List, Optional, Any
from datetime import datetime
import requests
import os
import json
import re
import uuid

router = APIRouter()

# Database session dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class AIScaffoldInput(BaseModel):
    project_name: str
    description: str
    mode: str  # "scaffolding" or "assisted"

class ScaffoldingStep(BaseModel):
    step_id: str
    question: str
    type: str  # "text", "choice", "number", "date"
    options: Optional[List[str]] = None
    required: bool = True
    help_text: Optional[str] = None

class ScaffoldingSession(BaseModel):
    session_id: str
    user_id: str
    project_name: str
    current_step: int = 0
    answers: Dict[str, Any] = {}
    completed: bool = False
    created_at: datetime
    updated_at: datetime

class ScaffoldingAnswer(BaseModel):
    answer: Any

class ScaffoldingResponse(BaseModel):
    status: str  # "continue" or "completed"
    next_step: Optional[ScaffoldingStep] = None
    progress: Optional[str] = None
    project_structure: Optional[dict] = None
    session: ScaffoldingSession
    fallback: Optional[bool] = False

class ProjectInfoRequest(BaseModel):
    user_input: str

class ProjectInfoResponse(BaseModel):
    project_name: str
    project_description: str

# Reusable AI scaffolding logic with Together.ai
def run_ai_scaffolding(project_name: str, description: str, api_key: str) -> dict:
    # Sanitize and truncate inputs for safety
    safe_project_name = str(project_name)[:100] if project_name else "Untitled Project"
    safe_description = str(description)[:500] if description else ""
    
    prompt = f"""
You are an AI project architect. Return only a JSON object representing a structured project plan.

Project Name: {safe_project_name}
Description: {safe_description}

Limit the plan to a maximum of 1 phase and 1 subphase per phase. 

Each subphase must include 2–3 tasks using this format:
"tasks": [
  {{
    "title": "Task Title",
    "description": "What this task involves",
    "status": "pending"
  }}
]

Return only this JSON structure. No extra text. No explanations.

{{
  "phases": [
    {{
      "name": "Phase Name",
      "description": "Phase Description",
      "status": "pending",
      "subPhases": [
        {{
          "name": "Subphase Name",
          "description": "Subphase Description",
          "status": "pending",
          "tasks": [
            {{
              "title": "Task Name",
              "description": "Task Description",
              "status": "pending"
            }}
          ]
        }}
      ]
    }}
  ]
}}
"""

    response = requests.post(
        "https://api.together.xyz/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        },
        json={
            "model": "meta-llama/Llama-3-8b-chat-hf",
            "max_tokens": 500,
            "temperature": 0.7,
            "messages": [{"role": "user", "content": prompt}]
        }
    )

    if response.status_code != 200:
        try:
            error_detail = response.json()
        except Exception:
            error_detail = response.text
        raise HTTPException(status_code=500, detail=f"Together.ai API failed: {error_detail}")

    try:
        content = response.json()["choices"][0]["message"]["content"]
        print("\n RAW AI RESPONSE:\n", content, "\n")

        match = re.search(r"\{[\s\S]*\}", content)
        if not match:
            raise ValueError("No valid JSON object found in AI response.")

        json_str = match.group()
        while json_str.count("{") > json_str.count("}"):
            json_str += "}"
        while json_str.count("[") > json_str.count("]"):
            json_str += "]"

        return json.loads(json_str)

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI response invalid JSON: {str(e)}")

# Enhanced AI scaffolding with interactive chat flow
class EnhancedAIScaffoldingService:
    def __init__(self):
        self.api_key = os.getenv("TOGETHER_API_KEY")
        self.base_url = "https://api.together.xyz/v1/chat/completions"
        
        # Define the scaffolding flow steps
        self.scaffolding_steps = [
            ScaffoldingStep(
                step_id="project_overview",
                question="What's the main goal of your project?",
                type="text",
                help_text="Describe the primary objective and what you want to achieve"
            ),
            ScaffoldingStep(
                step_id="team_size",
                question="How many team members will be working on this project?",
                type="number",
                help_text="Include all roles: developers, designers, managers, etc."
            ),
            ScaffoldingStep(
                step_id="timeline",
                question="What's your target timeline for this project?",
                type="choice",
                options=["1-2 weeks", "1 month", "2-3 months", "3-6 months", "6+ months"],
                help_text="Select the most realistic timeframe"
            ),
            ScaffoldingStep(
                step_id="complexity",
                question="How would you rate the project complexity?",
                type="choice",
                options=["Simple", "Moderate", "Complex", "Very Complex"],
                help_text="Consider technical challenges, scope, and dependencies"
            ),
            ScaffoldingStep(
                step_id="methodology",
                question="What development methodology do you prefer?",
                type="choice",
                options=["Agile/Scrum", "Waterfall", "Kanban", "Hybrid", "Not sure"],
                help_text="This will influence how we structure your project phases"
            ),
            ScaffoldingStep(
                step_id="industry",
                question="What industry or domain is this project for?",
                type="text",
                help_text="e.g., Healthcare, Finance, Education, E-commerce, etc."
            ),
            ScaffoldingStep(
                step_id="key_features",
                question="What are the key features or deliverables?",
                type="text",
                help_text="List the main functionalities or outcomes you need"
            ),
            ScaffoldingStep(
                step_id="constraints",
                question="Are there any specific constraints or requirements?",
                type="text",
                required=False,
                help_text="Budget, technology stack, compliance, etc. (optional)"
            )
        ]

    def get_next_step(self, session: ScaffoldingSession) -> Optional[ScaffoldingStep]:
        """Get the next step in the scaffolding process"""
        if session.current_step >= len(self.scaffolding_steps):
            return None
        return self.scaffolding_steps[session.current_step]

    def process_answer(self, session: ScaffoldingSession, answer: Any) -> Dict[str, Any]:
        """Process user answer and move to next step"""
        current_step = self.scaffolding_steps[session.current_step]
        session.answers[current_step.step_id] = answer
        session.current_step += 1
        session.updated_at = datetime.utcnow()
        
        # Check if scaffolding is complete
        if session.current_step >= len(self.scaffolding_steps):
            session.completed = True
            return self.generate_project_structure(session)
        
        return {
            "status": "continue",
            "next_step": self.get_next_step(session),
            "progress": f"{session.current_step}/{len(self.scaffolding_steps)}",
            "session": session
        }

    def generate_project_structure(self, session: ScaffoldingSession) -> Dict[str, Any]:
        """Generate comprehensive project structure using AI"""
        if not self.api_key:
            raise Exception("AI service not configured")

        # Build comprehensive prompt from all answers
        prompt = self._build_comprehensive_prompt(session)
        
        try:
            response = requests.post(
                self.base_url,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "meta-llama/Llama-3-8b-chat-hf",
                    "max_tokens": 1000,
                    "temperature": 0.7,
                    "messages": [{"role": "user", "content": prompt}]
                }
            )

            if response.status_code != 200:
                raise Exception(f"AI API failed: {response.text}")

            content = response.json()["choices"][0]["message"]["content"]
            
            # Parse AI response
            project_structure = self._parse_ai_response(content)
            
            return {
                "status": "completed",
                "project_structure": project_structure,
                "session": session
            }

        except Exception as e:
            # Fallback to template-based generation
            return {
                "status": "completed",
                "project_structure": self._generate_fallback_structure(session),
                "session": session,
                "fallback": True
            }

    def _build_comprehensive_prompt(self, session: ScaffoldingSession) -> str:
        """Build a comprehensive prompt from all user answers"""
        answers = session.answers
        
        prompt = f"""
You are an expert project architect. Create a comprehensive project structure based on the following requirements:

PROJECT DETAILS:
- Name: {session.project_name}
- Goal: {answers.get('project_overview', 'Not specified')}
- Team Size: {answers.get('team_size', 'Not specified')} members
- Timeline: {answers.get('timeline', 'Not specified')}
- Complexity: {answers.get('complexity', 'Not specified')}
- Methodology: {answers.get('methodology', 'Not specified')}
- Industry: {answers.get('industry', 'Not specified')}
- Key Features: {answers.get('key_features', 'Not specified')}
- Constraints: {answers.get('constraints', 'None specified')}

REQUIREMENTS:
1. Create realistic phases based on the timeline and complexity
2. Include appropriate subphases for each phase
3. Generate 3-5 tasks per subphase with realistic descriptions
4. Consider the methodology when structuring phases
5. Include task dependencies and priorities
6. Add estimated effort levels (low/medium/high)
7. Consider team size for task distribution

Return ONLY a JSON object with this structure:
{{
  "phases": [
    {{
      "name": "Phase Name",
      "description": "Detailed phase description",
      "status": "pending",
      "order": 1,
      "estimated_duration": "2 weeks",
      "subPhases": [
        {{
          "name": "Subphase Name",
          "description": "Subphase description",
          "status": "pending",
          "order": 1,
          "estimated_duration": "3 days",
          "tasks": [
            {{
              "title": "Task Title",
              "description": "Detailed task description",
              "status": "pending",
              "priority": "high",
              "effort": "medium",
              "estimated_hours": 8
            }}
          ]
        }}
      ]
    }}
  ],
  "recommendations": {{
    "team_structure": "Suggested team roles",
    "risks": ["Risk 1", "Risk 2"],
    "success_metrics": ["Metric 1", "Metric 2"],
    "timeline_notes": "Timeline considerations"
  }}
}}

Ensure the structure is realistic and actionable.
"""

        return prompt

    def _parse_ai_response(self, content: str) -> Dict[str, Any]:
        """Parse AI response and extract project structure"""
        try:
            # Find JSON in response
            match = re.search(r"\{[\s\S]*\}", content)
            if not match:
                raise ValueError("No valid JSON found in AI response")

            json_str = match.group()
            # Fix common JSON issues
            json_str = self._fix_json_string(json_str)
            
            return json.loads(json_str)
        except Exception as e:
            raise Exception(f"Failed to parse AI response: {str(e)}")

    def _fix_json_string(self, json_str: str) -> str:
        """Fix common JSON formatting issues"""
        # Fix unclosed brackets
        while json_str.count("{") > json_str.count("}"):
            json_str += "}"
        while json_str.count("[") > json_str.count("]"):
            json_str += "]"
        
        # Remove trailing commas
        json_str = re.sub(r',(\s*[}\]])', r'\1', json_str)
        
        return json_str

    def _generate_fallback_structure(self, session: ScaffoldingSession) -> Dict[str, Any]:
        """Generate a fallback project structure when AI fails"""
        answers = session.answers
        
        # Determine number of phases based on timeline
        timeline_phases = {
            "1-2 weeks": 2,
            "1 month": 3,
            "2-3 months": 4,
            "3-6 months": 5,
            "6+ months": 6
        }
        
        num_phases = timeline_phases.get(answers.get('timeline', '1 month'), 3)
        
        phases = []
        for i in range(num_phases):
            phase_names = ["Planning", "Development", "Testing", "Deployment", "Maintenance", "Optimization"]
            phase_name = phase_names[i] if i < len(phase_names) else f"Phase {i+1}"
            
            phases.append({
                "name": phase_name,
                "description": f"{phase_name} phase for {session.project_name}",
                "status": "pending",
                "order": i + 1,
                "estimated_duration": "1-2 weeks",
                "subPhases": [
                    {
                        "name": f"{phase_name} Setup",
                        "description": f"Initial setup and preparation for {phase_name.lower()}",
                        "status": "pending",
                        "order": 1,
                        "estimated_duration": "2-3 days",
                        "tasks": [
                            {
                                "title": f"Plan {phase_name.lower()} activities",
                                "description": "Define activities and deliverables for this phase",
                                "status": "pending",
                                "priority": "high",
                                "effort": "medium",
                                "estimated_hours": 4
                            },
                            {
                                "title": f"Set up {phase_name.lower()} environment",
                                "description": "Prepare tools and resources needed for this phase",
                                "status": "pending",
                                "priority": "medium",
                                "effort": "low",
                                "estimated_hours": 2
                            }
                        ]
                    }
                ]
            })
        
        return {
            "phases": phases,
            "recommendations": {
                "team_structure": "Based on team size, consider role distribution",
                "risks": ["Scope creep", "Timeline delays", "Resource constraints"],
                "success_metrics": ["On-time delivery", "Quality standards", "Team satisfaction"],
                "timeline_notes": "Consider buffer time for unexpected challenges"
            }
        }

# Global instance
ai_scaffolding_service = EnhancedAIScaffoldingService()

# Main route (for frontend) - Enhanced version
@router.post("/ai/scaffold")
def ai_scaffold(
    input: AIScaffoldInput,
    current_user: models.User = Depends(get_current_user)
):
    # Rate limiting
    if not ai_rate_limiter.is_allowed(str(current_user.id)):
        raise HTTPException(status_code=429, detail="Rate limit exceeded. Please try again later.")
    
    api_key = os.getenv("TOGETHER_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="AI service not configured")

    return run_ai_scaffolding(input.project_name, input.description, api_key)

# Interactive scaffolding endpoints
@router.post("/ai/scaffolding/start", response_model=ScaffoldingResponse)
def start_scaffolding_session(
    session_data: dict,
    current_user: models.User = Depends(get_current_user),
    db: SessionLocal = Depends(get_db)
):
    """Start a new AI scaffolding session"""
    # Rate limiting
    if not ai_rate_limiter.is_allowed(str(current_user.id)):
        raise HTTPException(status_code=429, detail="Rate limit exceeded. Please try again later.")
    
    # Create new session in database
    session_id = str(uuid.uuid4())
    db_session = models.ScaffoldingSession(
        id=uuid.UUID(session_id),
        user_id=current_user.id,
        project_name=session_data["project_name"],
        current_step=0,
        answers="{}",
        completed=False
    )
    
    db.add(db_session)
    db.commit()
    db.refresh(db_session)
    
    # Convert to Pydantic model for response
    session = ScaffoldingSession(
        session_id=session_id,
        user_id=str(current_user.id),
        project_name=session_data["project_name"],
        current_step=0,
        answers={},
        completed=False,
        created_at=db_session.created_at,
        updated_at=db_session.updated_at
    )
    
    # Get first step
    next_step = ai_scaffolding_service.get_next_step(session)
    
    return ScaffoldingResponse(
        status="continue",
        next_step=next_step,
        progress="1/8",
        project_structure=None,
        session=session,
        fallback=False
    )

@router.post("/ai/scaffolding/{session_id}/answer", response_model=ScaffoldingResponse)
def process_scaffolding_answer(
    session_id: str,
    answer_data: ScaffoldingAnswer,
    current_user: models.User = Depends(get_current_user),
    db: SessionLocal = Depends(get_db)
):
    """Process user answer and get next step or final result"""
    # Rate limiting
    if not ai_rate_limiter.is_allowed(str(current_user.id)):
        raise HTTPException(status_code=429, detail="Rate limit exceeded. Please try again later.")
    
    # Get session from database
    db_session = db.query(models.ScaffoldingSession).filter(
        models.ScaffoldingSession.id == session_id
    ).first()
    
    if not db_session:
        raise HTTPException(status_code=404, detail="Scaffolding session not found")
    
    if db_session.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    if db_session.completed:
        raise HTTPException(status_code=400, detail="Session already completed")
    
    # Convert to Pydantic model for processing
    session = ScaffoldingSession(
        session_id=str(db_session.id),
        user_id=str(db_session.user_id),
        project_name=db_session.project_name,
        current_step=db_session.current_step,
        answers=json.loads(db_session.answers) if db_session.answers else {},
        completed=db_session.completed,
        created_at=db_session.created_at,
        updated_at=db_session.updated_at
    )
    
    # Process answer
    result = ai_scaffolding_service.process_answer(session, answer_data.answer)
    
    # Update database session
    db_session.current_step = result["session"].current_step
    db_session.answers = json.dumps(result["session"].answers)
    db_session.completed = result["session"].completed
    db_session.updated_at = datetime.utcnow()
    
    db.commit()
    db.refresh(db_session)
    
    return ScaffoldingResponse(
        status=result["status"],
        next_step=result.get("next_step"),
        progress=result.get("progress"),
        project_structure=result.get("project_structure"),
        session=result["session"],
        fallback=result.get("fallback", False)
    )

@router.get("/ai/scaffolding/{session_id}", response_model=ScaffoldingResponse)
def get_scaffolding_session(
    session_id: str,
    current_user: models.User = Depends(get_current_user),
    db: SessionLocal = Depends(get_db)
):
    """Get current scaffolding session status"""
    # Rate limiting
    if not ai_rate_limiter.is_allowed(str(current_user.id)):
        raise HTTPException(status_code=429, detail="Rate limit exceeded. Please try again later.")
    
    db_session = db.query(models.ScaffoldingSession).filter(
        models.ScaffoldingSession.id == session_id
    ).first()
    
    if not db_session:
        raise HTTPException(status_code=404, detail="Scaffolding session not found")
    
    if db_session.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Convert to Pydantic model
    session = ScaffoldingSession(
        session_id=str(db_session.id),
        user_id=str(db_session.user_id),
        project_name=db_session.project_name,
        current_step=db_session.current_step,
        answers=json.loads(db_session.answers) if db_session.answers else {},
        completed=db_session.completed,
        created_at=db_session.created_at,
        updated_at=db_session.updated_at
    )
    
    if db_session.completed:
        return ScaffoldingResponse(
            status="completed",
            next_step=None,
            progress="8/8",
            project_structure=None,
            session=session,
            fallback=False
        )
    
    # Get next step
    next_step = ai_scaffolding_service.get_next_step(session)
    
    return ScaffoldingResponse(
        status="continue",
        next_step=next_step,
        progress=f"{db_session.current_step}/8",
        project_structure=None,
        session=session,
        fallback=False
    )

@router.post("/ai/generate-project-info", response_model=ProjectInfoResponse)
def generate_project_info(
    request: ProjectInfoRequest,
    current_user: models.User = Depends(get_current_user)
):
    """Generate project name and description from user input"""
    # Rate limiting
    if not ai_rate_limiter.is_allowed(str(current_user.id)):
        raise HTTPException(status_code=429, detail="Rate limit exceeded. Please try again later.")
    
    api_key = os.getenv("TOGETHER_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="AI service not configured")

    try:
        # Create prompt for generating project info
        prompt = f"""
Based on the following user input, generate a concise and descriptive project name and description.

User Input: {request.user_input}

Generate a JSON response with:
- project_name: A clear, concise project name (max 50 characters)
- project_description: A brief description explaining the project goals and scope (max 200 characters)

Return only the JSON object, no additional text.

Example format:
{{
  "project_name": "Fitness Tracker Pro",
  "project_description": "A mobile application for tracking fitness goals, workouts, and progress with social features and personalized recommendations."
}}
"""

        response = requests.post(
            "https://api.together.xyz/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            json={
                "model": "meta-llama/Llama-3-8b-chat-hf",
                "max_tokens": 300,
                "temperature": 0.7,
                "messages": [{"role": "user", "content": prompt}]
            }
        )

        if response.status_code != 200:
            raise HTTPException(status_code=500, detail="AI service error")

        result = response.json()
        content = result["choices"][0]["message"]["content"].strip()
        
        # Extract JSON from response
        try:
            # Find JSON object in the response
            import re
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if json_match:
                json_str = json_match.group()
                project_info = json.loads(json_str)
                
                return ProjectInfoResponse(
                    project_name=project_info.get("project_name", "Untitled Project"),
                    project_description=project_info.get("project_description", "Project description will be generated.")
                )
            else:
                raise ValueError("No JSON found in response")
                
        except (json.JSONDecodeError, ValueError) as e:
            # Fallback: generate simple name and description
            fallback_name = "New Project"
            fallback_description = request.user_input[:200] if len(request.user_input) <= 200 else request.user_input[:197] + "..."
            
            return ProjectInfoResponse(
                project_name=fallback_name,
                project_description=fallback_description
            )

    except Exception as e:
        print(f"Error generating project info: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate project information")