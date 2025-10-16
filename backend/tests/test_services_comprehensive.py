"""
Comprehensive tests for services.

This module tests all service classes and their methods to achieve high coverage.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from sqlalchemy.orm import Session
import uuid
from datetime import datetime, timedelta
from fastapi import HTTPException

from app.services.base import BaseService
from app.services.user_service import UserService
from app.services.project_service import ProjectService
from app.services.task_service import TaskService
from app.services.file_service import FileService
from app.services.notification_service import NotificationService
from app.services.websocket_chat import ConnectionManager
from app.models import (
    User, UserRole, Project, ProjectStatus, ProjectTeamRole,
    Task, TaskStatus, Priority, TimeEntry, Notification, NotificationType,
    ChatMessage, MessageType
)


class TestBaseService:
    """Test BaseService class."""
    
    def test_base_service_init(self, db_session: Session):
        """Test BaseService initialization."""
        service = BaseService(db_session)
        assert service.db == db_session
    
    def test_base_service_get_by_id(self, db_session: Session):
        """Test get_by_id method."""
        # Create a test user
        user = User(
            email="test@example.com",
            name="Test User",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(user)
        db_session.commit()
        
        service = BaseService(db_session)
        result = service.get_by_id(User, user.id)
        
        assert result is not None
        assert result.id == user.id
        assert result.email == user.email
    
    def test_base_service_get_by_id_not_found(self, db_session: Session):
        """Test get_by_id method with non-existent ID."""
        service = BaseService(db_session)
        result = service.get_by_id(User, uuid.uuid4())
        
        assert result is None
    
    def test_base_service_get_all(self, db_session: Session):
        """Test get_all method."""
        # Create test users
        user1 = User(
            email="user1@example.com",
            name="User 1",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        user2 = User(
            email="user2@example.com",
            name="User 2",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add_all([user1, user2])
        db_session.commit()
        
        service = BaseService(db_session)
        results = service.get_all(User)
        
        assert len(results) >= 2
        assert any(u.email == "user1@example.com" for u in results)
        assert any(u.email == "user2@example.com" for u in results)
    
    def test_base_service_create(self, db_session: Session):
        """Test create method."""
        service = BaseService(db_session)
        
        user_data = {
            "email": "new@example.com",
            "name": "New User",
            "hashed_password": "hashed_password",
            "role": UserRole.member
        }
        
        user = User(**user_data)
        result = service.create(user)
        
        assert result.id is not None
        assert result.email == user_data["email"]
        assert result.name == user_data["name"]
    
    def test_base_service_update(self, db_session: Session):
        """Test update method."""
        # Create a test user
        user = User(
            email="test@example.com",
            name="Test User",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(user)
        db_session.commit()
        
        service = BaseService(db_session)
        
        # Update user
        user.name = "Updated Name"
        result = service.update(user)
        
        assert result.name == "Updated Name"
    
    def test_base_service_delete(self, db_session: Session):
        """Test delete method."""
        # Create a test user
        user = User(
            email="test@example.com",
            name="Test User",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(user)
        db_session.commit()
        
        user_id = user.id
        
        service = BaseService(db_session)
        service.delete(user)
        
        # Verify user is deleted
        deleted_user = db_session.get(User, user_id)
        assert deleted_user is None


class TestUserService:
    """Test UserService class."""
    
    def test_user_service_init(self, db_session: Session):
        """Test UserService initialization."""
        service = UserService(db_session)
        assert service.db == db_session
    
    def test_get_user_by_email(self, db_session: Session):
        """Test get_user_by_email method."""
        # Create a test user
        user = User(
            email="test@example.com",
            name="Test User",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(user)
        db_session.commit()
        
        service = UserService(db_session)
        result = service.get_user_by_email("test@example.com")
        
        assert result is not None
        assert result.email == "test@example.com"
    
    def test_get_user_by_email_not_found(self, db_session: Session):
        """Test get_user_by_email with non-existent email."""
        service = UserService(db_session)
        result = service.get_user_by_email("nonexistent@example.com")
        
        assert result is None
    
    def test_create_user(self, db_session: Session):
        """Test create_user method."""
        from app.schemas import UserCreate
        
        service = UserService(db_session)
        
        user_data = UserCreate(
            email="new@example.com",
            name="New User",
            password="TestPass123"
        )
        
        result = service.create_user(user_data)
        
        assert result.email == user_data.email
        assert result.name == user_data.name
        assert result.hashed_password is not None
        assert result.hashed_password != user_data.password  # Should be hashed
    
    def test_authenticate_user(self, db_session: Session):
        """Test authenticate_user method."""
        from app.core.security import get_password_hash
        
        # Create user with known password
        hashed_password = get_password_hash("TestPass123")
        user = User(
            email="test@example.com",
            name="Test User",
            hashed_password=hashed_password,
            role=UserRole.member
        )
        db_session.add(user)
        db_session.commit()
        
        service = UserService(db_session)
        
        # Test valid authentication
        result = service.authenticate_user("test@example.com", "TestPass123")
        assert result is not None
        assert result.email == "test@example.com"
        
        # Test invalid password
        result = service.authenticate_user("test@example.com", "WrongPassword")
        assert result is None
        
        # Test non-existent user
        result = service.authenticate_user("nonexistent@example.com", "TestPass123")
        assert result is None
    
    def test_update_user_profile(self, db_session: Session):
        """Test update_user_profile method."""
        # Create a test user
        user = User(
            email="test@example.com",
            name="Test User",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(user)
        db_session.commit()
        
        service = UserService(db_session)
        
        update_data = {
            "name": "Updated Name",
            "bio": "Updated bio"
        }
        
        result = service.update_user_profile(user.id, update_data)
        
        assert result.name == "Updated Name"
        assert result.bio == "Updated bio"
    
    def test_get_user_projects(self, db_session: Session):
        """Test get_user_projects method."""
        # Create user and projects
        user = User(
            email="test@example.com",
            name="Test User",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(user)
        
        project1 = Project(
            name="Project 1",
            description="Test project 1",
            status=ProjectStatus.active,
            owner_id=user.id
        )
        project2 = Project(
            name="Project 2",
            description="Test project 2",
            status=ProjectStatus.active,
            owner_id=user.id
        )
        db_session.add_all([project1, project2])
        db_session.commit()
        
        service = UserService(db_session)
        results = service.get_user_projects(user.id)
        
        assert len(results) == 2
        assert any(p.name == "Project 1" for p in results)
        assert any(p.name == "Project 2" for p in results)


class TestProjectService:
    """Test ProjectService class."""
    
    def test_project_service_init(self, db_session: Session):
        """Test ProjectService initialization."""
        service = ProjectService(db_session)
        assert service.db == db_session
    
    def test_create_project(self, db_session: Session):
        """Test create_project method."""
        from app.schemas import ProjectCreate
        
        # Create owner user
        owner = User(
            email="owner@example.com",
            name="Owner",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(owner)
        db_session.commit()
        
        service = ProjectService(db_session)
        
        project_data = ProjectCreate(
            name="Test Project",
            description="Test description",
            status="active"
        )
        
        result = service.create_project(project_data, owner.id)
        
        assert result.name == project_data.name
        assert result.description == project_data.description
        assert result.owner_id == owner.id
    
    def test_get_user_projects(self, db_session: Session):
        """Test get_user_projects method."""
        # Create user and projects
        user = User(
            email="test@example.com",
            name="Test User",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(user)
        
        project1 = Project(
            name="Project 1",
            description="Test project 1",
            status=ProjectStatus.active,
            owner_id=user.id
        )
        project2 = Project(
            name="Project 2",
            description="Test project 2",
            status=ProjectStatus.completed,
            owner_id=user.id
        )
        db_session.add_all([project1, project2])
        db_session.commit()
        
        service = ProjectService(db_session)
        results = service.get_user_projects(user.id)
        
        assert len(results) == 2
    
    def test_get_project_by_id(self, db_session: Session):
        """Test get_project_by_id method."""
        # Create a project
        project = Project(
            name="Test Project",
            description="Test description",
            status=ProjectStatus.active,
            owner_id=uuid.uuid4()
        )
        db_session.add(project)
        db_session.commit()
        
        service = ProjectService(db_session)
        result = service.get_project_by_id(project.id)
        
        assert result is not None
        assert result.id == project.id
        assert result.name == project.name
    
    def test_update_project(self, db_session: Session):
        """Test update_project method."""
        # Create a project
        project = Project(
            name="Original Name",
            description="Original description",
            status=ProjectStatus.active,
            owner_id=uuid.uuid4()
        )
        db_session.add(project)
        db_session.commit()
        
        service = ProjectService(db_session)
        
        update_data = {
            "name": "Updated Name",
            "description": "Updated description"
        }
        
        result = service.update_project(project.id, update_data)
        
        assert result.name == "Updated Name"
        assert result.description == "Updated description"
    
    def test_delete_project(self, db_session: Session):
        """Test delete_project method."""
        # Create a project
        project = Project(
            name="Test Project",
            description="Test description",
            status=ProjectStatus.active,
            owner_id=uuid.uuid4()
        )
        db_session.add(project)
        db_session.commit()
        
        project_id = project.id
        
        service = ProjectService(db_session)
        service.delete_project(project_id)
        
        # Verify project is deleted
        deleted_project = db_session.get(Project, project_id)
        assert deleted_project is None
    
    def test_add_user_to_project(self, db_session: Session):
        """Test add_user_to_project method."""
        # Create project and user
        project = Project(
            name="Test Project",
            description="Test description",
            status=ProjectStatus.active,
            owner_id=uuid.uuid4()
        )
        db_session.add(project)
        
        user = User(
            email="member@example.com",
            name="Team Member",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(user)
        db_session.commit()
        
        service = ProjectService(db_session)
        result = service.add_user_to_project(project.id, user.id, ProjectTeamRole.member)
        
        assert result is not None
        assert result.project_id == project.id
        assert result.user_id == user.id
        assert result.role == ProjectTeamRole.member
    
    def test_get_project_team(self, db_session: Session):
        """Test get_project_team method."""
        # Create project and team members
        project = Project(
            name="Test Project",
            description="Test description",
            status=ProjectStatus.active,
            owner_id=uuid.uuid4()
        )
        db_session.add(project)
        
        user1 = User(
            email="member1@example.com",
            name="Member 1",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        user2 = User(
            email="member2@example.com",
            name="Member 2",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add_all([user1, user2])
        db_session.commit()
        
        # Add users to project team
        from app.models import project_team
        db_session.execute(
            project_team.insert().values(
                project_id=project.id,
                user_id=user1.id,
                role=ProjectTeamRole.member
            )
        )
        db_session.execute(
            project_team.insert().values(
                project_id=project.id,
                user_id=user2.id,
                role=ProjectTeamRole.team_lead
            )
        )
        db_session.commit()
        
        service = ProjectService(db_session)
        results = service.get_project_team(project.id)
        
        assert len(results) == 2


class TestTaskService:
    """Test TaskService class."""
    
    def test_task_service_init(self, db_session: Session):
        """Test TaskService initialization."""
        service = TaskService(db_session)
        assert service.db == db_session
    
    def test_create_task(self, db_session: Session):
        """Test create_task method."""
        from app.schemas import TaskCreate
        
        # Create a project
        project = Project(
            name="Test Project",
            description="Test description",
            status=ProjectStatus.active,
            owner_id=uuid.uuid4()
        )
        db_session.add(project)
        db_session.commit()
        
        service = TaskService(db_session)
        
        task_data = TaskCreate(
            title="Test Task",
            description="Test task description",
            priority="medium",
            status="todo"
        )
        
        result = service.create_task(project.id, task_data)
        
        assert result.title == task_data.title
        assert result.description == task_data.description
        assert result.project_id == project.id
    
    def test_get_project_tasks(self, db_session: Session):
        """Test get_project_tasks method."""
        # Create project and tasks
        project = Project(
            name="Test Project",
            description="Test description",
            status=ProjectStatus.active,
            owner_id=uuid.uuid4()
        )
        db_session.add(project)
        
        task1 = Task(
            title="Task 1",
            description="Task 1 description",
            priority=Priority.medium,
            status=TaskStatus.todo,
            project_id=project.id
        )
        task2 = Task(
            title="Task 2",
            description="Task 2 description",
            priority=Priority.high,
            status=TaskStatus.in_progress,
            project_id=project.id
        )
        db_session.add_all([task1, task2])
        db_session.commit()
        
        service = TaskService(db_session)
        results = service.get_project_tasks(project.id)
        
        assert len(results) == 2
        assert any(t.title == "Task 1" for t in results)
        assert any(t.title == "Task 2" for t in results)
    
    def test_update_task(self, db_session: Session):
        """Test update_task method."""
        # Create a task
        task = Task(
            title="Original Title",
            description="Original description",
            priority=Priority.medium,
            status=TaskStatus.todo,
            project_id=uuid.uuid4()
        )
        db_session.add(task)
        db_session.commit()
        
        service = TaskService(db_session)
        
        update_data = {
            "title": "Updated Title",
            "status": "in_progress"
        }
        
        result = service.update_task(task.id, update_data)
        
        assert result.title == "Updated Title"
        assert result.status == TaskStatus.in_progress
    
    def test_delete_task(self, db_session: Session):
        """Test delete_task method."""
        # Create a task
        task = Task(
            title="Test Task",
            description="Test description",
            priority=Priority.medium,
            status=TaskStatus.todo,
            project_id=uuid.uuid4()
        )
        db_session.add(task)
        db_session.commit()
        
        task_id = task.id
        
        service = TaskService(db_session)
        service.delete_task(task_id)
        
        # Verify task is deleted
        deleted_task = db_session.get(Task, task_id)
        assert deleted_task is None
    
    def test_assign_task(self, db_session: Session):
        """Test assign_task method."""
        # Create task and user
        task = Task(
            title="Test Task",
            description="Test description",
            priority=Priority.medium,
            status=TaskStatus.todo,
            project_id=uuid.uuid4()
        )
        db_session.add(task)
        
        user = User(
            email="assignee@example.com",
            name="Assignee",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(user)
        db_session.commit()
        
        service = TaskService(db_session)
        result = service.assign_task(task.id, user.id)
        
        assert result.assigned_to_id == user.id
    
    def test_get_user_tasks(self, db_session: Session):
        """Test get_user_tasks method."""
        # Create user and tasks
        user = User(
            email="test@example.com",
            name="Test User",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(user)
        
        task1 = Task(
            title="Task 1",
            description="Task 1 description",
            priority=Priority.medium,
            status=TaskStatus.todo,
            project_id=uuid.uuid4(),
            assigned_to_id=user.id
        )
        task2 = Task(
            title="Task 2",
            description="Task 2 description",
            priority=Priority.high,
            status=TaskStatus.in_progress,
            project_id=uuid.uuid4(),
            assigned_to_id=user.id
        )
        db_session.add_all([task1, task2])
        db_session.commit()
        
        service = TaskService(db_session)
        results = service.get_user_tasks(user.id)
        
        assert len(results) == 2
        assert all(t.assigned_to_id == user.id for t in results)


class TestFileService:
    """Test FileService class."""
    
    def test_file_service_init(self, db_session: Session):
        """Test FileService initialization."""
        service = FileService(db_session)
        assert service.db == db_session
    
    @patch('app.services.file_service.os.path.exists')
    @patch('app.services.file_service.os.makedirs')
    def test_upload_file(self, mock_makedirs, mock_exists, db_session: Session):
        """Test upload_file method."""
        mock_exists.return_value = False
        
        service = FileService(db_session)
        
        # Mock file content
        file_content = b"test file content"
        filename = "test.txt"
        project_id = uuid.uuid4()
        
        result = service.upload_file(file_content, filename, project_id)
        
        assert result is not None
        assert "filename" in result
        assert "size" in result
        assert result["filename"] == filename
        assert result["size"] == len(file_content)
    
    @patch('app.services.file_service.os.path.exists')
    def test_get_file_path(self, mock_exists, db_session: Session):
        """Test get_file_path method."""
        mock_exists.return_value = True
        
        service = FileService(db_session)
        
        filename = "test.txt"
        project_id = uuid.uuid4()
        
        result = service.get_file_path(filename, project_id)
        
        assert result is not None
        assert filename in result
        assert str(project_id) in result
    
    def test_validate_file_extension(self, db_session: Session):
        """Test validate_file_extension method."""
        service = FileService(db_session)
        
        # Test valid extension
        result = service.validate_file_extension("test.txt", [".txt", ".pdf"])
        assert result is True
        
        # Test invalid extension
        result = service.validate_file_extension("test.exe", [".txt", ".pdf"])
        assert result is False
    
    def test_validate_file_size(self, db_session: Session):
        """Test validate_file_size method."""
        service = FileService(db_session)
        
        # Test valid size
        result = service.validate_file_size(1024, 10)  # 1KB, max 10MB
        assert result is True
        
        # Test invalid size
        result = service.validate_file_size(11 * 1024 * 1024, 10)  # 11MB, max 10MB
        assert result is False


class TestNotificationService:
    """Test NotificationService class."""
    
    def test_notification_service_init(self, db_session: Session):
        """Test NotificationService initialization."""
        service = NotificationService(db_session)
        assert service.db == db_session
    
    def test_create_notification(self, db_session: Session):
        """Test create_notification method."""
        # Create a user
        user = User(
            email="test@example.com",
            name="Test User",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(user)
        db_session.commit()
        
        service = NotificationService(db_session)
        
        result = service.create_notification(
            user_id=user.id,
            type=NotificationType.task_assigned,
            title="Task Assigned",
            message="You have been assigned a new task"
        )
        
        assert result.user_id == user.id
        assert result.type == NotificationType.task_assigned
        assert result.title == "Task Assigned"
        assert result.message == "You have been assigned a new task"
    
    def test_get_user_notifications(self, db_session: Session):
        """Test get_user_notifications method."""
        # Create user and notifications
        user = User(
            email="test@example.com",
            name="Test User",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(user)
        
        notification1 = Notification(
            user_id=user.id,
            type=NotificationType.task_assigned,
            title="Task 1",
            message="Message 1"
        )
        notification2 = Notification(
            user_id=user.id,
            type=NotificationType.project_update,
            title="Task 2",
            message="Message 2"
        )
        db_session.add_all([notification1, notification2])
        db_session.commit()
        
        service = NotificationService(db_session)
        results = service.get_user_notifications(user.id)
        
        assert len(results) == 2
        assert all(n.user_id == user.id for n in results)
    
    def test_mark_notification_read(self, db_session: Session):
        """Test mark_notification_read method."""
        # Create user and notification
        user = User(
            email="test@example.com",
            name="Test User",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(user)
        
        notification = Notification(
            user_id=user.id,
            type=NotificationType.task_assigned,
            title="Test Notification",
            message="Test message"
        )
        db_session.add(notification)
        db_session.commit()
        
        service = NotificationService(db_session)
        result = service.mark_notification_read(notification.id)
        
        assert result.is_read is True
        assert result.read_at is not None
    
    def test_delete_notification(self, db_session: Session):
        """Test delete_notification method."""
        # Create user and notification
        user = User(
            email="test@example.com",
            name="Test User",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(user)
        
        notification = Notification(
            user_id=user.id,
            type=NotificationType.task_assigned,
            title="Test Notification",
            message="Test message"
        )
        db_session.add(notification)
        db_session.commit()
        
        notification_id = notification.id
        
        service = NotificationService(db_session)
        service.delete_notification(notification_id)
        
        # Verify notification is deleted
        deleted_notification = db_session.get(Notification, notification_id)
        assert deleted_notification is None


class TestWebSocketChat:
    """Test WebSocket chat functionality."""
    
    def test_connection_manager_init(self):
        """Test ConnectionManager initialization."""
        manager = ConnectionManager()
        assert manager.active_connections == []
    
    def test_connect_disconnect(self):
        """Test connect and disconnect methods."""
        manager = ConnectionManager()
        
        # Mock WebSocket connection
        mock_websocket = Mock()
        
        # Test connect
        manager.connect(mock_websocket)
        assert mock_websocket in manager.active_connections
        
        # Test disconnect
        manager.disconnect(mock_websocket)
        assert mock_websocket not in manager.active_connections
    
    @patch('app.services.websocket_chat.ConnectionManager.broadcast')
    async def test_send_personal_message(self, mock_broadcast):
        """Test send_personal_message method."""
        manager = ConnectionManager()
        
        # Mock WebSocket connection
        mock_websocket = Mock()
        mock_websocket.send_text = AsyncMock()
        
        manager.connect(mock_websocket)
        
        message = "Test message"
        await manager.send_personal_message(message, mock_websocket)
        
        mock_websocket.send_text.assert_called_once_with(message)
    
    @patch('app.services.websocket_chat.ConnectionManager.broadcast')
    async def test_broadcast(self, mock_broadcast):
        """Test broadcast method."""
        manager = ConnectionManager()
        
        # Mock WebSocket connections
        mock_websocket1 = Mock()
        mock_websocket1.send_text = AsyncMock()
        mock_websocket2 = Mock()
        mock_websocket2.send_text = AsyncMock()
        
        manager.connect(mock_websocket1)
        manager.connect(mock_websocket2)
        
        message = "Broadcast message"
        await manager.broadcast(message)
        
        mock_websocket1.send_text.assert_called_once_with(message)
        mock_websocket2.send_text.assert_called_once_with(message)
    
    def test_save_chat_message(self, db_session: Session):
        """Test save_chat_message method."""
        # Create user and project
        user = User(
            email="test@example.com",
            name="Test User",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(user)
        
        project = Project(
            name="Test Project",
            description="Test description",
            status=ProjectStatus.active,
            owner_id=user.id
        )
        db_session.add(project)
        db_session.commit()
        
        from app.services.websocket_chat import save_chat_message
        
        result = save_chat_message(
            db_session,
            project_id=project.id,
            user_id=user.id,
            message="Test chat message",
            message_type=MessageType.text
        )
        
        assert result.project_id == project.id
        assert result.user_id == user.id
        assert result.content == "Test chat message"
        assert result.message_type == MessageType.text
    
    def test_get_project_messages(self, db_session: Session):
        """Test get_project_messages method."""
        # Create user and project
        user = User(
            email="test@example.com",
            name="Test User",
            hashed_password="hashed_password",
            role=UserRole.member
        )
        db_session.add(user)
        
        project = Project(
            name="Test Project",
            description="Test description",
            status=ProjectStatus.active,
            owner_id=user.id
        )
        db_session.add(project)
        db_session.commit()
        
        # Create chat messages
        message1 = ChatMessage(
            project_id=project.id,
            user_id=user.id,
            content="Message 1",
            message_type=MessageType.text
        )
        message2 = ChatMessage(
            project_id=project.id,
            user_id=user.id,
            content="Message 2",
            message_type=MessageType.text
        )
        db_session.add_all([message1, message2])
        db_session.commit()
        
        from app.services.websocket_chat import get_project_messages
        
        results = get_project_messages(db_session, project.id)
        
        assert len(results) == 2
        assert all(m.project_id == project.id for m in results)
