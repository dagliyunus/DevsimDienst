"""
WebSocket Chat System for Real-Time Project Communication

This module implements a real-time chat system using WebSockets for project teams.
It provides instant messaging capabilities with features like user mentions,
file attachments, and system notifications for user join/leave events.

The system includes authentication, project membership validation, and
persistent message storage with notification support for mentioned users.
"""

from fastapi import WebSocket, WebSocketDisconnect, HTTPException
from sqlalchemy.orm import Session
from .. import models
from ..core.database import SessionLocal
from ..core.security import require_membership
from .notification_service import notification_service
from typing import Dict, List
import json
import uuid
import re
from datetime import datetime

class ConnectionManager:
    """
    Manages WebSocket connections for real-time chat functionality.
    
    This class handles the lifecycle of WebSocket connections, including
    connection establishment, message broadcasting, and cleanup of
    disconnected clients. It organizes connections by project to enable
    project-specific chat rooms.
    """
    
    def __init__(self):
        """
        Initialize the connection manager.
        
        Sets up the data structure to track active WebSocket connections
        organized by project ID for multi-project chat support.
        """
        # Store active connections by project_id for project-specific chat rooms
        self.active_connections: Dict[str, List[WebSocket]] = {}
    
    async def connect(self, websocket: WebSocket, project_id: str):
        """
        Accept a new WebSocket connection and add it to the project's chat room.
        
        Args:
            websocket: The WebSocket connection to accept
            project_id: Project identifier for organizing connections
            
        Note:
            This method accepts the WebSocket connection and adds it to the
            appropriate project's connection list for message broadcasting.
        """
        await websocket.accept()  # Accept the WebSocket connection
        if project_id not in self.active_connections:
            self.active_connections[project_id] = []
        self.active_connections[project_id].append(websocket)
    
    def disconnect(self, websocket: WebSocket, project_id: str):
        """
        Remove a WebSocket connection from the project's chat room.
        
        Args:
            websocket: The WebSocket connection to remove
            project_id: Project identifier for the connection
            
        Note:
            This method cleans up disconnected connections and removes empty
            project chat rooms to prevent memory leaks.
        """
        if project_id in self.active_connections:
            if websocket in self.active_connections[project_id]:
                self.active_connections[project_id].remove(websocket)
            # Remove empty project chat rooms
            if not self.active_connections[project_id]:
                del self.active_connections[project_id]
    
    async def send_personal_message(self, message: str, websocket: WebSocket):
        """
        Send a message to a specific WebSocket connection.
        
        Args:
            message: JSON string message to send
            websocket: Target WebSocket connection
            
        Note:
            This method is used for sending messages to individual users,
            such as recent message history when they join the chat.
        """
        await websocket.send_text(message)
    
    async def broadcast_to_project(self, message: str, project_id: str, exclude_websocket: WebSocket = None):
        """
        Broadcast a message to all connections in a project's chat room.
        
        Args:
            message: JSON string message to broadcast
            project_id: Project identifier for the chat room
            exclude_websocket: Optional WebSocket to exclude from broadcasting
            
        Note:
            This method sends messages to all connected users in a project
            while handling broken connections gracefully. It automatically
            removes connections that fail to receive messages.
        """
        if project_id in self.active_connections:
            for connection in self.active_connections[project_id]:
                if connection != exclude_websocket:
                    try:
                        await connection.send_text(message)
                    except:
                        # Remove broken connections to prevent errors
                        self.active_connections[project_id].remove(connection)

# Global connection manager instance
# This instance is shared across the application for managing all WebSocket connections
manager = ConnectionManager()

def get_db():
    """
    Database session dependency for WebSocket operations.
    
    Creates a new database session for WebSocket operations and ensures
    proper cleanup when the session is no longer needed.
    
    Yields:
        Session: A SQLAlchemy database session for WebSocket operations
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def parse_mentions(content: str, project_id: str, db: Session) -> List[str]:
    """
    Parse @mentions from message content and return list of mentioned user IDs.
    
    This function scans message content for @mentions and matches them against
    project team members to identify which users were mentioned in the message.
    
    Args:
        content: Message content to scan for mentions
        project_id: Project identifier for team member lookup
        db: Database session for user queries
        
    Returns:
        List[str]: List of user IDs that were mentioned in the message
        
    Note:
        Mentions are matched against both user names and email usernames
        (part before @) for flexible mention detection.
    """
    mentioned_user_ids = []
    
    # Find all @mentions in the content using regex
    mention_pattern = r'@(\w+)'  # Matches @ followed by word characters
    mentions = re.findall(mention_pattern, content)
    
    if mentions:
        # Get all project team members for mention matching
        team_members = db.query(models.User).join(
            models.project_team
        ).filter(
            models.project_team.c.project_id == project_id
        ).all()
        
        # Match mentions to team members
        for mention in mentions:
            for member in team_members:
                # Check if mention matches username or name (case-insensitive)
                if (mention.lower() in member.name.lower() or 
                    mention.lower() in member.email.split('@')[0].lower()):
                    mentioned_user_ids.append(str(member.id))
                    break  # Stop after first match for each mention
    
    return mentioned_user_ids

def send_mention_notifications(mentioned_user_ids: List[str], message_id: str, project_id: str, sender_name: str, db: Session):
    """
    Send notifications to users who were mentioned in a chat message.
    
    This function creates notifications for all mentioned users to alert them
    that they were referenced in a project chat message.
    
    Args:
        mentioned_user_ids: List of user IDs who were mentioned
        message_id: ID of the chat message containing the mentions
        project_id: Project identifier for the notification context
        sender_name: Name of the user who sent the message
        db: Database session for notification creation
        
    Note:
        This function uses the task_assignment notification type for mentions
        as it's the most appropriate existing type for user mentions.
        Error handling ensures that notification failures don't break the chat.
    """
    for user_id in mentioned_user_ids:
        try:
            notification_service.create_notification(
                db=db,
                user_id=user_id,
                project_id=project_id,
                type=models.NotificationType.task_assignment,  # Using task_assignment for mentions
                title=f"You were mentioned in a chat message",
                message=f"{sender_name} mentioned you in a project chat message"
            )
        except Exception as e:
            print(f"Failed to send mention notification to user {user_id}: {e}")

async def websocket_endpoint(websocket: WebSocket, project_id: str, token: str):
    """
    Main WebSocket endpoint for real-time project chat.
    
    This function handles the complete WebSocket lifecycle including authentication,
    connection management, message processing, and cleanup. It provides real-time
    messaging with features like user mentions, file attachments, and system notifications.
    
    Args:
        websocket: WebSocket connection object
        project_id: Project identifier for the chat room
        token: JWT authentication token for user validation
        
    Note:
        This endpoint implements a complete chat system with:
        - User authentication and project membership validation
        - Real-time message broadcasting
        - Message persistence in database
        - User mention detection and notifications
        - System messages for user join/leave events
        - Recent message history for new users
    """
    db = SessionLocal()
    try:
        # Validate JWT token and get authenticated user
        from ..core.auth import get_current_user_from_token
        try:
            current_user = get_current_user_from_token(token, db)
        except:
            await websocket.close(code=4001, reason="Invalid token")
            return
        
        # Verify user is a member of the project
        try:
            require_membership(db, project_id, current_user)
        except HTTPException:
            await websocket.close(code=4003, reason="Not a project member")
            return
        
        # Connect to the project's chat room
        await manager.connect(websocket, project_id)
        
        # Send recent message history to the new user
        # This provides context for users joining an active conversation
        recent_messages = db.query(models.ChatMessage).filter(
            models.ChatMessage.project_id == project_id
        ).order_by(models.ChatMessage.timestamp.desc()).limit(50).all()  # Last 50 messages
        
        # Send messages in chronological order (oldest first)
        for message in reversed(recent_messages):
            message_data = {
                "type": "message",
                "id": str(message.id),
                "content": message.content,
                "user": {
                    "id": str(message.user.id),
                    "name": message.user.name,
                    "avatar": message.user.avatar
                },
                "timestamp": message.timestamp.isoformat(),
                "mentions": json.loads(message.mentions) if message.mentions else [],
                "attachments": json.loads(message.attachments) if message.attachments else []
            }
            await manager.send_personal_message(json.dumps(message_data), websocket)
        
        # Send system message to notify other users that someone joined
        join_message = {
            "type": "system",
            "content": f"{current_user.name} joined the chat",
            "timestamp": datetime.utcnow().isoformat()
        }
        await manager.broadcast_to_project(json.dumps(join_message), project_id, websocket)
        
        # Main message processing loop
        try:
            while True:
                # Receive message from client
                data = await websocket.receive_text()
                message_data = json.loads(data)
                
                # Validate message content
                if not message_data.get("content") or len(message_data["content"].strip()) == 0:
                    continue  # Skip empty messages
                
                # Parse @mentions in the message
                mentioned_user_ids = parse_mentions(message_data["content"], project_id, db)
                
                # Save message to database for persistence
                db_message = models.ChatMessage(
                    project_id=project_id,
                    user_id=current_user.id,
                    content=message_data["content"].strip(),
                    timestamp=datetime.utcnow(),
                    mentions=json.dumps(mentioned_user_ids) if mentioned_user_ids else None,
                    attachments=message_data.get("attachments")  # JSON array of attachment IDs
                )
                db.add(db_message)
                db.commit()
                db.refresh(db_message)
                
                # Send notifications to mentioned users
                if mentioned_user_ids:
                    send_mention_notifications(
                        mentioned_user_ids, 
                        str(db_message.id), 
                        project_id, 
                        current_user.name, 
                        db
                    )
                
                # Broadcast message to all project members
                broadcast_data = {
                    "type": "message",
                    "id": str(db_message.id),
                    "content": db_message.content,
                    "user": {
                        "id": str(current_user.id),
                        "name": current_user.name,
                        "avatar": current_user.avatar
                    },
                    "timestamp": db_message.timestamp.isoformat(),
                    "mentions": mentioned_user_ids,
                    "attachments": json.loads(db_message.attachments) if db_message.attachments else []
                }
                
                await manager.broadcast_to_project(json.dumps(broadcast_data), project_id)
                
        except WebSocketDisconnect:
            # Handle user disconnection gracefully
            # Send system message to notify other users that someone left
            leave_message = {
                "type": "system",
                "content": f"{current_user.name} left the chat",
                "timestamp": datetime.utcnow().isoformat()
            }
            await manager.broadcast_to_project(json.dumps(leave_message), project_id)
            manager.disconnect(websocket, project_id)
            
    except Exception as e:
        # Handle unexpected errors
        print(f"WebSocket error: {e}")
        try:
            await websocket.close(code=4000, reason="Internal error")
        except:
            pass  # Ignore errors during cleanup
    finally:
        # Ensure database session is always closed
        db.close()
