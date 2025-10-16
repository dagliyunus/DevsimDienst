"""
Notification Service for User Communication

This module provides comprehensive notification functionality for the project
management system, including in-app notifications and email notifications.
It handles various types of notifications such as task assignments, project
updates, and team invitations.

The service integrates with the Resend API for email delivery and provides
HTML email templates for professional-looking notifications. It respects
user notification preferences and provides flexible notification creation.
"""

import os
import requests
from typing import List, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from .. import models, schemas
import logging

# Configure logging for notification service
logger = logging.getLogger(__name__)

class NotificationService:
    """
    Comprehensive notification service for user communication.
    
    This class handles both in-app notifications and email notifications,
    providing a unified interface for all notification types in the system.
    It integrates with external email services and respects user preferences.
    """
    
    def __init__(self):
        """
        Initialize the notification service with configuration.
        
        Sets up the service with API keys and default email settings
        for sending notifications to users.
        """
        self.resend_api_key = os.getenv("RESEND_API_KEY")  # Email service API key
        self.from_email = os.getenv("FROM_EMAIL", "noreply@devsimdienst.com")  # Sender email address
    
    def send_email_notification(self, to_email: str, subject: str, html_content: str) -> bool:
        """
        Send email notification using the Resend API.
        
        This method sends HTML emails to users using the Resend email service.
        It handles API communication and provides error handling for failed
        email deliveries.
        
        Args:
            to_email: Recipient email address
            subject: Email subject line
            html_content: HTML content for the email body
            
        Returns:
            bool: True if email was sent successfully, False otherwise
            
        Note:
            If RESEND_API_KEY is not configured, this method will log a warning
            and return False without attempting to send the email.
        """
        # Check if email service is configured
        if not self.resend_api_key:
            logger.warning("RESEND_API_KEY not configured, skipping email notification")
            return False
        
        try:
            # Prepare API request to Resend service
            url = "https://api.resend.com/emails"
            headers = {
                "Authorization": f"Bearer {self.resend_api_key}",
                "Content-Type": "application/json"
            }
            data = {
                "from": self.from_email,
                "to": [to_email],
                "subject": subject,
                "html": html_content
            }
            
            # Send email via Resend API
            response = requests.post(url, headers=headers, json=data)
            response.raise_for_status()  # Raise exception for HTTP errors
            
            logger.info(f"Email sent successfully to {to_email}")
            return True
            
        except Exception as e:
            # Log error and return False for failed email delivery
            logger.error(f"Failed to send email to {to_email}: {str(e)}")
            return False
    
    def create_notification(
        self, 
        db: Session, 
        user_id: str, 
        notification_type: str, 
        title: str, 
        message: str, 
        project_id: Optional[str] = None,
        send_email: bool = True
    ) -> models.Notification:
        """
        Create a notification and optionally send email notification.
        
        This method creates an in-app notification record and optionally
        sends an email notification based on user preferences and the
        send_email parameter.
        
        Args:
            db: Database session for notification storage
            user_id: ID of the user to notify
            notification_type: Type of notification (e.g., 'task_assignment')
            title: Notification title
            message: Notification message content
            project_id: Optional project ID for project-related notifications
            send_email: Whether to attempt email delivery
            
        Returns:
            models.Notification: The created notification object
            
        Note:
            This method checks user notification settings before sending emails
            and updates the notification record with email delivery status.
        """
        
        # Check user notification settings to respect preferences
        settings = db.query(models.UserNotificationSettings).filter(
            models.UserNotificationSettings.user_id == user_id
        ).first()
        
        # Create in-app notification record
        notification = models.Notification(
            user_id=user_id,
            project_id=project_id,
            type=notification_type,
            title=title,
            message=message
        )
        db.add(notification)
        db.commit()
        db.refresh(notification)
        
        # Send email notification if enabled and requested
        if send_email and settings and settings.email_notifications:
            user = db.query(models.User).filter(models.User.id == user_id).first()
            if user:
                # Attempt to send email and update notification record
                email_sent = self.send_email_notification(
                    user.email,
                    title,
                    self._create_email_html(title, message, notification_type)
                )
                notification.is_email_sent = email_sent
                db.commit()
        
        return notification
    
    def _create_email_html(self, title: str, message: str, notification_type: str) -> str:
        """
        Create HTML email template for notifications.
        
        This method generates a professional HTML email template with
        consistent styling and branding for all notification emails.
        
        Args:
            title: Email subject/title
            message: Email message content
            notification_type: Type of notification for styling
            
        Returns:
            str: Complete HTML email content
            
        Note:
            The template includes responsive design, branding, and a call-to-action
            button to encourage users to visit the dashboard.
        """
        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>{title}</title>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 20px; border-radius: 8px 8px 0 0; }}
                .content {{ background: #f9f9f9; padding: 20px; border-radius: 0 0 8px 8px; }}
                .button {{ display: inline-block; padding: 12px 24px; background: #667eea; color: white; text-decoration: none; border-radius: 6px; margin-top: 20px; }}
                .footer {{ text-align: center; margin-top: 20px; color: #666; font-size: 12px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>DevSimDienst</h1>
                    <p>Project Management Notification</p>
                </div>
                <div class="content">
                    <h2>{title}</h2>
                    <p>{message}</p>
                    <a href="http://localhost:8080/dashboard" class="button">View Dashboard</a>
                </div>
                <div class="footer">
                    <p>This is an automated notification from DevSimDienst</p>
                    <p>You can manage your notification preferences in your project settings.</p>
                </div>
            </div>
        </body>
        </html>
        """
    
    def notify_task_assignment(
        self, 
        db: Session, 
        user_id: str, 
        task_title: str, 
        project_name: str,
        project_id: str
    ):
        """
        Send task assignment notification to a user.
        
        This method creates a notification when a user is assigned a new task.
        It checks user preferences and creates both in-app and email notifications
        if the user has enabled task assignment notifications.
        
        Args:
            db: Database session
            user_id: ID of the user being assigned the task
            task_title: Title of the assigned task
            project_name: Name of the project containing the task
            project_id: ID of the project
            
        Note:
            This method respects user notification preferences and only sends
            notifications if the user has enabled task assignment notifications.
        """
        # Check user notification settings for task assignments
        settings = db.query(models.UserNotificationSettings).filter(
            models.UserNotificationSettings.user_id == user_id
        ).first()
        
        # Only proceed if user has enabled task assignment notifications
        if not settings or not settings.task_assignments:
            return
        
        # Create notification content
        title = f"New Task Assigned: {task_title}"
        message = f"You have been assigned a new task '{task_title}' in project '{project_name}'."
        
        # Create the notification
        self.create_notification(
            db, user_id, "task_assignment", title, message, project_id
        )
    
    def notify_project_update(
        self, 
        db: Session, 
        project_id: str, 
        update_type: str, 
        update_message: str
    ):
        """
        Send project update notification to all team members.
        
        This method notifies all team members of a project when there's an update.
        It respects individual user preferences and only sends notifications to
        users who have enabled project update notifications.
        
        Args:
            db: Database session
            project_id: ID of the project being updated
            update_type: Type of update (e.g., 'status_change', 'milestone_reached')
            update_message: Description of the update
            
        Note:
            This method queries all team members and checks their individual
            notification preferences before sending notifications.
        """
        # Get all team members for the project
        team_members = db.execute(
            models.project_team.select().where(
                models.project_team.c.project_id == project_id
            )
        ).fetchall()
        
        # Get project information for notification content
        project = db.query(models.Project).filter(models.Project.id == project_id).first()
        if not project:
            return
        
        # Create notification content
        title = f"Project Update: {project.name}"
        message = f"{update_message}"
        
        # Send notifications to each team member based on their preferences
        for member in team_members:
            settings = db.query(models.UserNotificationSettings).filter(
                models.UserNotificationSettings.user_id == member.user_id
            ).first()
            
            # Only send notification if user has enabled project updates
            if settings and settings.project_updates:
                self.create_notification(
                    db, member.user_id, "project_update", title, message, project_id
                )
    
    def notify_team_invitation(
        self, 
        db: Session, 
        user_id: str, 
        project_name: str, 
        inviter_name: str,
        project_id: str
    ):
        """
        Send team invitation notification to a user.
        
        This method creates a notification when a user is invited to join
        a project team. It sends both in-app and email notifications.
        
        Args:
            db: Database session
            user_id: ID of the user being invited
            project_name: Name of the project they're being invited to
            inviter_name: Name of the user sending the invitation
            project_id: ID of the project
            
        Note:
            Team invitations are important notifications that are typically
            sent regardless of user preferences to ensure users don't miss
            important collaboration opportunities.
        """
        # Create invitation notification content
        title = f"Team Invitation: {project_name}"
        message = f"{inviter_name} has invited you to join the project '{project_name}'."
        
        # Create the notification (team invitations are always sent)
        self.create_notification(
            db, user_id, "team_invitation", title, message, project_id
        )

# Global notification service instance
# This instance is shared across the application for consistent notification handling
notification_service = NotificationService()
