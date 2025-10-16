"""
Data validation utilities.

This module contains validation functions for various data types
and business rules used across the application.
"""

import re
from typing import Optional, Union, Any
from datetime import datetime, date
import uuid

def is_valid_uuid(uuid_string: str) -> bool:
    """
    Validate if string is a valid UUID.
    
    Args:
        uuid_string: String to validate
        
    Returns:
        True if valid UUID, False otherwise
    """
    try:
        uuid.UUID(uuid_string)
        return True
    except (ValueError, TypeError):
        return False

def is_valid_date(date_string: str, format: str = "%Y-%m-%d") -> bool:
    """
    Validate if string is a valid date.
    
    Args:
        date_string: String to validate
        format: Expected date format
        
    Returns:
        True if valid date, False otherwise
    """
    try:
        datetime.strptime(date_string, format)
        return True
    except (ValueError, TypeError):
        return False

def is_valid_datetime(datetime_string: str, format: str = "%Y-%m-%dT%H:%M:%S") -> bool:
    """
    Validate if string is a valid datetime.
    
    Args:
        datetime_string: String to validate
        format: Expected datetime format
        
    Returns:
        True if valid datetime, False otherwise
    """
    try:
        datetime.strptime(datetime_string, format)
        return True
    except (ValueError, TypeError):
        return False

def validate_project_name(name: str) -> tuple[bool, str]:
    """
    Validate project name.
    
    Args:
        name: Project name to validate
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not name or not name.strip():
        return False, "Project name is required"
    
    if len(name.strip()) < 3:
        return False, "Project name must be at least 3 characters long"
    
    if len(name.strip()) > 100:
        return False, "Project name must be less than 100 characters"
    
    return True, "Project name is valid"

def validate_task_title(title: str) -> tuple[bool, str]:
    """
    Validate task title.
    
    Args:
        title: Task title to validate
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not title or not title.strip():
        return False, "Task title is required"
    
    if len(title.strip()) < 3:
        return False, "Task title must be at least 3 characters long"
    
    if len(title.strip()) > 200:
        return False, "Task title must be less than 200 characters"
    
    return True, "Task title is valid"

def validate_time_duration(minutes: Union[int, float]) -> tuple[bool, str]:
    """
    Validate time duration in minutes.
    
    Args:
        minutes: Duration in minutes
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if minutes is None:
        return False, "Duration is required"
    
    if not isinstance(minutes, (int, float)):
        return False, "Duration must be a number"
    
    if minutes < 0:
        return False, "Duration cannot be negative"
    
    if minutes > 1440:  # 24 hours
        return False, "Duration cannot exceed 24 hours"
    
    return True, "Duration is valid"

def validate_hourly_rate(rate: Union[int, float]) -> tuple[bool, str]:
    """
    Validate hourly rate.
    
    Args:
        rate: Hourly rate to validate
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if rate is None:
        return True, "Hourly rate is optional"
    
    if not isinstance(rate, (int, float)):
        return False, "Hourly rate must be a number"
    
    if rate < 0:
        return False, "Hourly rate cannot be negative"
    
    if rate > 10000:  # Reasonable maximum
        return False, "Hourly rate seems too high"
    
    return True, "Hourly rate is valid"

def validate_priority(priority: str) -> tuple[bool, str]:
    """
    Validate task priority.
    
    Args:
        priority: Priority to validate
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    valid_priorities = ["low", "medium", "high", "urgent"]
    
    if not priority:
        return False, "Priority is required"
    
    if priority.lower() not in valid_priorities:
        return False, f"Priority must be one of: {', '.join(valid_priorities)}"
    
    return True, "Priority is valid"

def validate_status(status: str) -> tuple[bool, str]:
    """
    Validate task status.
    
    Args:
        status: Status to validate
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    valid_statuses = ["todo", "in_progress", "review", "done", "cancelled"]
    
    if not status:
        return False, "Status is required"
    
    if status.lower() not in valid_statuses:
        return False, f"Status must be one of: {', '.join(valid_statuses)}"
    
    return True, "Status is valid"

def validate_role(role: str) -> tuple[bool, str]:
    """
    Validate user role.
    
    Args:
        role: Role to validate
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    valid_roles = ["owner", "project_manager", "team_lead", "member"]
    
    if not role:
        return False, "Role is required"
    
    if role.lower() not in valid_roles:
        return False, f"Role must be one of: {', '.join(valid_roles)}"
    
    return True, "Role is valid"

def validate_file_size(size_bytes: int, max_mb: int = 10) -> tuple[bool, str]:
    """
    Validate file size.
    
    Args:
        size_bytes: File size in bytes
        max_mb: Maximum size in MB
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    max_bytes = max_mb * 1024 * 1024
    
    if size_bytes <= 0:
        return False, "File size must be greater than 0"
    
    if size_bytes > max_bytes:
        return False, f"File size must be less than {max_mb}MB"
    
    return True, "File size is valid"

def validate_file_extension(filename: str, allowed_extensions: list[str]) -> tuple[bool, str]:
    """
    Validate file extension.
    
    Args:
        filename: Filename to validate
        allowed_extensions: List of allowed extensions (e.g., ['.jpg', '.png'])
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not filename:
        return False, "Filename is required"
    
    file_extension = filename.lower().split('.')[-1] if '.' in filename else ''
    
    if not file_extension:
        return False, "File must have an extension"
    
    if f'.{file_extension}' not in [ext.lower() for ext in allowed_extensions]:
        return False, f"File extension must be one of: {', '.join(allowed_extensions)}"
    
    return True, "File extension is valid"

def sanitize_html(text: str) -> str:
    """
    Basic HTML sanitization.
    
    Args:
        text: Text to sanitize
        
    Returns:
        Sanitized text
    """
    if not text:
        return ""
    
    # Remove script tags and their content
    text = re.sub(r'<script[^>]*>.*?</script>', '', text, flags=re.IGNORECASE | re.DOTALL)
    
    # Remove other potentially dangerous tags
    dangerous_tags = ['iframe', 'object', 'embed', 'form', 'input', 'button']
    for tag in dangerous_tags:
        text = re.sub(rf'<{tag}[^>]*>.*?</{tag}>', '', text, flags=re.IGNORECASE | re.DOTALL)
        text = re.sub(rf'<{tag}[^>]*/?>', '', text, flags=re.IGNORECASE)
    
    # Remove onclick, onload, etc. attributes
    text = re.sub(r'\s+on\w+\s*=\s*["\'][^"\']*["\']', '', text, flags=re.IGNORECASE)
    
    return text.strip()

def validate_json_structure(data: Any, required_keys: list[str]) -> tuple[bool, str]:
    """
    Validate JSON structure has required keys.
    
    Args:
        data: Data to validate
        required_keys: List of required keys
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not isinstance(data, dict):
        return False, "Data must be a dictionary"
    
    missing_keys = [key for key in required_keys if key not in data]
    
    if missing_keys:
        return False, f"Missing required keys: {', '.join(missing_keys)}"
    
    return True, "JSON structure is valid"
