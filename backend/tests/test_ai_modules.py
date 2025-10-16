"""
Tests for AI-related modules.

This module tests the AI scaffolding and AI assistant functionality.
"""

import pytest
from unittest.mock import Mock, patch, AsyncMock
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
import json
import uuid
from datetime import datetime

from app.main import app
from app.models import User, UserRole, Project, ProjectStatus
from app.core.security import create_access_token
from app.api.ai import EnhancedAIScaffoldingService, ScaffoldingSession, ScaffoldingStep


class TestAIScaffolding:
    """Test AI scaffolding functionality."""
    
    def test_get_next_step(self):
        """Test getting next step in scaffolding process."""
        service = EnhancedAIScaffoldingService()
        
        # Create a session at step 0
        session = ScaffoldingSession(
            session_id="test-session",
            user_id="test-user",
            project_name="Test Project",
            current_step=0,
            answers={},
            completed=False,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        next_step = service.get_next_step(session)
        assert next_step is not None
        assert next_step.step_id == "project_overview"
        assert next_step.question == "What's the main goal of your project?"
        
        # Test when session is complete
        session.current_step = len(service.scaffolding_steps)
        next_step = service.get_next_step(session)
        assert next_step is None
    
    def test_process_answer_continue(self):
        """Test processing answer and continuing to next step."""
        service = EnhancedAIScaffoldingService()
        
        session = ScaffoldingSession(
            session_id="test-session",
            user_id="test-user",
            project_name="Test Project",
            current_step=0,
            answers={},
            completed=False,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        result = service.process_answer(session, "Build a web application")
        
        assert result["status"] == "continue"
        assert result["next_step"] is not None
        assert result["next_step"].step_id == "team_size"
        assert result["progress"] == "1/8"
        assert session.answers["project_overview"] == "Build a web application"
        assert session.current_step == 1
    
    @patch('app.api.ai.requests.post')
    def test_generate_project_structure_success(self, mock_post):
        """Test successful project structure generation."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [{
                "message": {
                    "content": '{"phases": [{"name": "Planning", "description": "Setup phase", "status": "pending", "order": 1, "estimated_duration": "1 week", "subPhases": [{"name": "Requirements", "description": "Gather requirements", "status": "pending", "order": 1, "estimated_duration": "2 days", "tasks": [{"title": "Define scope", "description": "Define project scope", "status": "pending", "priority": "high", "effort": "medium", "estimated_hours": 4}]}]}], "recommendations": {"team_structure": "Small team", "risks": ["Scope creep"], "success_metrics": ["On-time delivery"], "timeline_notes": "Consider buffer time"}}}'
                }
            }]
        }
        mock_post.return_value = mock_response
        
        service = EnhancedAIScaffoldingService()
        service.api_key = "test-key"
        
        session = ScaffoldingSession(
            session_id="test-session",
            user_id="test-user",
            project_name="Test Project",
            current_step=7,  # Last step
            answers={
                "project_overview": "Build a web app",
                "team_size": 3,
                "timeline": "1 month",
                "complexity": "Moderate",
                "methodology": "Agile/Scrum",
                "industry": "Technology",
                "key_features": "User management",
                "constraints": "Budget limited"
            },
            completed=False,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        result = service.generate_project_structure(session)
        
        assert result["status"] == "completed"
        assert "project_structure" in result
        assert result["project_structure"]["phases"][0]["name"] == "Planning"
    
    @patch('app.api.ai.requests.post')
    def test_generate_project_structure_fallback(self, mock_post):
        """Test project structure generation with fallback."""
        mock_post.side_effect = Exception("API Error")
        
        service = EnhancedAIScaffoldingService()
        service.api_key = "test-key"
        
        session = ScaffoldingSession(
            session_id="test-session",
            user_id="test-user",
            project_name="Test Project",
            current_step=7,  # Last step
            answers={
                "project_overview": "Build a web app",
                "team_size": 3,
                "timeline": "1 month",
                "complexity": "Moderate",
                "methodology": "Agile/Scrum",
                "industry": "Technology",
                "key_features": "User management",
                "constraints": "Budget limited"
            },
            completed=False,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        result = service.generate_project_structure(session)
        
        assert result["status"] == "completed"
        assert "project_structure" in result
        assert result["fallback"] is True
    
    def test_build_comprehensive_prompt(self):
        """Test building comprehensive prompt from session answers."""
        service = EnhancedAIScaffoldingService()
        
        session = ScaffoldingSession(
            session_id="test-session",
            user_id="test-user",
            project_name="Test Project",
            current_step=7,
            answers={
                "project_overview": "Build a web app",
                "team_size": 3,
                "timeline": "1 month",
                "complexity": "Moderate",
                "methodology": "Agile/Scrum",
                "industry": "Technology",
                "key_features": "User management",
                "constraints": "Budget limited"
            },
            completed=False,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        prompt = service._build_comprehensive_prompt(session)
        
        assert "Test Project" in prompt
        assert "Build a web app" in prompt
        assert "3" in prompt
        assert "1 month" in prompt
        assert "Moderate" in prompt
        assert "Agile/Scrum" in prompt
        assert "Technology" in prompt
        assert "User management" in prompt
        assert "Budget limited" in prompt
    
    def test_parse_ai_response_success(self):
        """Test successful AI response parsing."""
        service = EnhancedAIScaffoldingService()
        
        content = '{"phases": [{"name": "Planning", "description": "Setup phase"}]}'
        result = service._parse_ai_response(content)
        
        assert "phases" in result
        assert result["phases"][0]["name"] == "Planning"
    
    def test_parse_ai_response_invalid_json(self):
        """Test AI response parsing with invalid JSON."""
        service = EnhancedAIScaffoldingService()
        
        content = "Invalid JSON content"
        
        with pytest.raises(Exception):
            service._parse_ai_response(content)
    
    def test_fix_json_string(self):
        """Test JSON string fixing."""
        service = EnhancedAIScaffoldingService()
        
        # Test unclosed brackets
        json_str = '{"phases": [{"name": "Planning"'
        fixed = service._fix_json_string(json_str)
        assert fixed.count("{") == fixed.count("}")
        assert fixed.count("[") == fixed.count("]")
        
        # Test trailing commas
        json_str = '{"phases": [{"name": "Planning",},],}'
        fixed = service._fix_json_string(json_str)
        assert fixed.count("{") == fixed.count("}")
        assert fixed.count("[") == fixed.count("]")
    
    def test_generate_fallback_structure(self):
        """Test fallback structure generation."""
        service = EnhancedAIScaffoldingService()
        
        session = ScaffoldingSession(
            session_id="test-session",
            user_id="test-user",
            project_name="Test Project",
            current_step=7,
            answers={
                "timeline": "2-3 months"
            },
            completed=False,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        result = service._generate_fallback_structure(session)
        
        assert "phases" in result
        assert len(result["phases"]) == 4  # Based on 2-3 months timeline
        assert "recommendations" in result
        assert "team_structure" in result["recommendations"]
        assert "risks" in result["recommendations"]
        assert "success_metrics" in result["recommendations"]
        assert "timeline_notes" in result["recommendations"]


class TestAIAssistant:
    """Test AI assistant functionality."""
    
    @patch('app.api.ai_assist.get_ai_response')
    def test_ai_assistant_ask(self, mock_ai_response, client: TestClient, db_session: Session, auth_headers):
        """Test AI assistant ask endpoint."""
        mock_ai_response.return_value = {
            "response": "Here's how to improve your project...",
            "suggestions": ["Add more tests", "Improve documentation"]
        }
        
        # Create a project
        project = Project(
            name="Test Project",
            description="Test description",
            status=ProjectStatus.active,
            owner_id=uuid.uuid4()
        )
        db_session.add(project)
        db_session.commit()
        
        question_data = {
            "question": "How can I improve my project?",
            "context": "I'm working on a web application"
        }
        
        response = client.post(
            f"/api/projects/{project.id}/assistant/ask",
            json=question_data,
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "response" in data
        assert "suggestions" in data
    
    def test_ai_assistant_validation(self, client: TestClient, db_session: Session, auth_headers):
        """Test AI assistant input validation."""
        # Create a project
        project = Project(
            name="Test Project",
            description="Test description",
            status=ProjectStatus.active,
            owner_id=uuid.uuid4()
        )
        db_session.add(project)
        db_session.commit()
        
        # Test empty question
        response = client.post(
            f"/api/projects/{project.id}/assistant/ask",
            json={"question": "", "context": "Test context"},
            headers=auth_headers
        )
        
        assert response.status_code == 422  # Validation error
        
        # Test missing question
        response = client.post(
            f"/api/projects/{project.id}/assistant/ask",
            json={"context": "Test context"},
            headers=auth_headers
        )
        
        assert response.status_code == 422  # Validation error


class TestAIRoutes:
    """Test AI-related API routes."""
    
    @patch('app.api.ai.run_ai_scaffolding')
    def test_ai_scaffold_endpoint(self, mock_scaffold, client: TestClient, auth_headers):
        """Test AI scaffold endpoint."""
        mock_scaffold.return_value = {
            "phases": [
                {
                    "name": "Planning",
                    "description": "Project planning",
                    "status": "pending",
                    "subPhases": [
                        {
                            "name": "Requirements",
                            "description": "Gather requirements",
                            "status": "pending",
                            "tasks": [
                                {
                                    "title": "Define scope",
                                    "description": "Define project scope",
                                    "status": "pending"
                                }
                            ]
                        }
                    ]
                }
            ]
        }
        
        input_data = {
            "project_name": "Test Project",
            "description": "A test project",
            "mode": "scaffolding"
        }
        
        response = client.post(
            "/ai/scaffold",
            json=input_data,
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "phases" in data
        assert len(data["phases"]) > 0
    
    def test_ai_scaffold_validation(self, client: TestClient, auth_headers):
        """Test AI scaffold input validation."""
        # Test missing project_name
        input_data = {
            "description": "A test project",
            "mode": "scaffolding"
        }
        
        response = client.post(
            "/ai/scaffold",
            json=input_data,
            headers=auth_headers
        )
        
        assert response.status_code == 422  # Validation error
        
        # Test invalid mode
        input_data = {
            "project_name": "Test Project",
            "description": "A test project",
            "mode": "invalid_mode"
        }
        
        response = client.post(
            "/ai/scaffold",
            json=input_data,
            headers=auth_headers
        )
        
        assert response.status_code == 422  # Validation error
    
    @patch('app.api.ai.ai_scaffolding_service')
    def test_start_scaffolding_session(self, mock_service, client: TestClient, auth_headers):
        """Test starting scaffolding session."""
        mock_service.get_next_step.return_value = ScaffoldingStep(
            step_id="project_overview",
            question="What's the main goal of your project?",
            type="text",
            help_text="Describe the primary objective"
        )
        
        session_data = {
            "project_name": "Test Project"
        }
        
        response = client.post(
            "/ai/scaffolding/start",
            json=session_data,
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "continue"
        assert data["next_step"] is not None
        assert data["progress"] == "1/8"
    
    @patch('app.api.ai.ai_scaffolding_service')
    def test_process_scaffolding_answer(self, mock_service, client: TestClient, auth_headers):
        """Test processing scaffolding answer."""
        mock_service.process_answer.return_value = {
            "status": "continue",
            "next_step": ScaffoldingStep(
                step_id="team_size",
                question="How many team members?",
                type="number",
                help_text="Include all roles"
            ),
            "progress": "2/8",
            "session": ScaffoldingSession(
                session_id="test-session",
                user_id="test-user",
                project_name="Test Project",
                current_step=1,
                answers={"project_overview": "Build a web app"},
                completed=False,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
        }
        
        answer_data = {
            "answer": "Build a web application"
        }
        
        response = client.post(
            "/ai/scaffolding/test-session/answer",
            json=answer_data,
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "continue"
        assert data["next_step"] is not None
        assert data["progress"] == "2/8"
    
    @patch('app.api.ai.requests.post')
    def test_generate_project_info(self, mock_post, client: TestClient, auth_headers):
        """Test generating project info from user input."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [{
                "message": {
                    "content": '{"project_name": "Fitness Tracker Pro", "project_description": "A mobile application for tracking fitness goals and workouts."}'
                }
            }]
        }
        mock_post.return_value = mock_response
        
        request_data = {
            "user_input": "I want to build a fitness tracking app"
        }
        
        response = client.post(
            "/ai/generate-project-info",
            json=request_data,
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["project_name"] == "Fitness Tracker Pro"
        assert "fitness" in data["project_description"].lower()


class TestAISchemas:
    """Test AI-related Pydantic schemas."""
    
    def test_ai_scaffold_input(self):
        """Test AIScaffoldInput schema."""
        from app.api.ai import AIScaffoldInput
        
        data = {
            "project_name": "Test Project",
            "description": "A test project",
            "mode": "scaffolding"
        }
        
        scaffold_input = AIScaffoldInput(**data)
        assert scaffold_input.project_name == "Test Project"
        assert scaffold_input.description == "A test project"
        assert scaffold_input.mode == "scaffolding"
    
    def test_scaffolding_step(self):
        """Test ScaffoldingStep schema."""
        from app.api.ai import ScaffoldingStep
        
        data = {
            "step_id": "test_step",
            "question": "What is your goal?",
            "type": "text",
            "options": None,
            "required": True,
            "help_text": "Describe your goal"
        }
        
        step = ScaffoldingStep(**data)
        assert step.step_id == "test_step"
        assert step.question == "What is your goal?"
        assert step.type == "text"
        assert step.required is True
    
    def test_scaffolding_session(self):
        """Test ScaffoldingSession schema."""
        from app.api.ai import ScaffoldingSession
        
        now = datetime.utcnow()
        data = {
            "session_id": "test-session",
            "user_id": "test-user",
            "project_name": "Test Project",
            "current_step": 0,
            "answers": {},
            "completed": False,
            "created_at": now,
            "updated_at": now
        }
        
        session = ScaffoldingSession(**data)
        assert session.session_id == "test-session"
        assert session.user_id == "test-user"
        assert session.project_name == "Test Project"
        assert session.current_step == 0
        assert session.completed is False
    
    def test_scaffolding_answer(self):
        """Test ScaffoldingAnswer schema."""
        from app.api.ai import ScaffoldingAnswer
        
        data = {
            "answer": "Build a web application"
        }
        
        answer = ScaffoldingAnswer(**data)
        assert answer.answer == "Build a web application"
    
    def test_scaffolding_response(self):
        """Test ScaffoldingResponse schema."""
        from app.api.ai import ScaffoldingResponse, ScaffoldingSession, ScaffoldingStep
        
        now = datetime.utcnow()
        session = ScaffoldingSession(
            session_id="test-session",
            user_id="test-user",
            project_name="Test Project",
            current_step=0,
            answers={},
            completed=False,
            created_at=now,
            updated_at=now
        )
        
        next_step = ScaffoldingStep(
            step_id="project_overview",
            question="What's your goal?",
            type="text"
        )
        
        data = {
            "status": "continue",
            "next_step": next_step,
            "progress": "1/8",
            "project_structure": None,
            "session": session,
            "fallback": False
        }
        
        response = ScaffoldingResponse(**data)
        assert response.status == "continue"
        assert response.next_step is not None
        assert response.progress == "1/8"
        assert response.fallback is False
    
    def test_project_info_request(self):
        """Test ProjectInfoRequest schema."""
        from app.api.ai import ProjectInfoRequest
        
        data = {
            "user_input": "I want to build a mobile app"
        }
        
        request = ProjectInfoRequest(**data)
        assert request.user_input == "I want to build a mobile app"
    
    def test_project_info_response(self):
        """Test ProjectInfoResponse schema."""
        from app.api.ai import ProjectInfoResponse
        
        data = {
            "project_name": "Mobile App",
            "project_description": "A mobile application"
        }
        
        response = ProjectInfoResponse(**data)
        assert response.project_name == "Mobile App"
        assert response.project_description == "A mobile application"


# Fixtures
@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


@pytest.fixture
def auth_headers(db_session: Session):
    """Create authenticated user and return auth headers."""
    # Create test user
    user = User(
        email="test@example.com",
        name="Test User",
        hashed_password="hashed_password",
        role=UserRole.member
    )
    db_session.add(user)
    db_session.commit()
    
    # Create access token
    token = create_access_token(data={"sub": str(user.id)})
    
    return {"Authorization": f"Bearer {token}"}
