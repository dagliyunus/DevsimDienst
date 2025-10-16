"""
Helper utility functions for common operations.

This module contains utility functions used across the application
for formatting, validation, and common data transformations.
"""

import uuid
from datetime import datetime, timedelta
from typing import Optional, Union, Any
import re

def generate_uuid() -> str:
    """
    Generate a new UUID string.
    
    Returns:
        String representation of a new UUID
    """
    return str(uuid.uuid4())

def format_duration(minutes: Union[int, float]) -> str:
    """
    Format duration in minutes to human-readable string.
    
    Args:
        minutes: Duration in minutes
        
    Returns:
        Formatted duration string (e.g., "2h 30m", "45m", "30s")
    """
    if not minutes or minutes <= 0:
        return "0m"
    
    if minutes < 1:
        seconds = int(minutes * 60)
        return f"{seconds}s"
    
    hours = int(minutes // 60)
    remaining_minutes = int(minutes % 60)
    
    if hours > 0:
        return f"{hours}h {remaining_minutes}m" if remaining_minutes > 0 else f"{hours}h"
    else:
        return f"{remaining_minutes}m"

def format_time_ago(timestamp: datetime) -> str:
    """
    Format timestamp to relative time string.
    
    Args:
        timestamp: Datetime to format
        
    Returns:
        Relative time string (e.g., "2 hours ago", "3 days ago")
    """
    if not timestamp:
        return "Unknown"
    
    try:
        now = datetime.utcnow()
        diff = now - timestamp
        
        if diff.days > 0:
            return f"{diff.days} day{'s' if diff.days != 1 else ''} ago"
        elif diff.seconds >= 3600:
            hours = diff.seconds // 3600
            return f"{hours} hour{'s' if hours != 1 else ''} ago"
        elif diff.seconds >= 60:
            minutes = diff.seconds // 60
            return f"{minutes} minute{'s' if minutes != 1 else ''} ago"
        else:
            return "Just now"
    except (TypeError, ValueError):
        return "Unknown"

def validate_email(email: str) -> bool:
    """
    Validate email address format.
    
    Args:
        email: Email address to validate
        
    Returns:
        True if valid email format, False otherwise
    """
    if not email:
        return False
    
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))

def validate_password(password: str) -> tuple[bool, str]:
    """
    Validate password strength.
    
    Args:
        password: Password to validate
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not password:
        return False, "Password is required"
    
    if len(password) < 8:
        return False, "Password must be at least 8 characters long"
    
    if not re.search(r'[A-Z]', password):
        return False, "Password must contain at least one uppercase letter"
    
    if not re.search(r'[a-z]', password):
        return False, "Password must contain at least one lowercase letter"
    
    if not re.search(r'\d', password):
        return False, "Password must contain at least one number"
    
    return True, "Password is valid"

def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename for safe storage.
    
    Args:
        filename: Original filename
        
    Returns:
        Sanitized filename
    """
    if not filename:
        return "file"
    
    # Remove or replace unsafe characters
    sanitized = re.sub(r'[<>:"/\\|?*]', '_', filename)
    
    # Remove leading/trailing spaces and dots
    sanitized = sanitized.strip('. ')
    
    # Ensure filename is not empty
    if not sanitized:
        return "file"
    
    return sanitized

def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """
    Truncate text to specified length.
    
    Args:
        text: Text to truncate
        max_length: Maximum length
        suffix: Suffix to add if truncated
        
    Returns:
        Truncated text
    """
    if not text or len(text) <= max_length:
        return text
    
    return text[:max_length - len(suffix)] + suffix

def parse_duration_string(duration_str: str) -> Optional[int]:
    """
    Parse duration string to minutes.
    
    Args:
        duration_str: Duration string (e.g., "2h 30m", "90m")
        
    Returns:
        Duration in minutes or None if invalid
    """
    if not duration_str:
        return None
    
    try:
        total_minutes = 0
        
        # Parse hours
        hour_match = re.search(r'(\d+)h', duration_str)
        if hour_match:
            total_minutes += int(hour_match.group(1)) * 60
        
        # Parse minutes
        minute_match = re.search(r'(\d+)m', duration_str)
        if minute_match:
            total_minutes += int(minute_match.group(1))
        
        # Parse seconds
        second_match = re.search(r'(\d+)s', duration_str)
        if second_match:
            total_minutes += int(second_match.group(1)) / 60
        
        return int(total_minutes) if total_minutes > 0 else None
    except (ValueError, TypeError):
        return None

def get_week_range(date: Optional[datetime] = None) -> tuple[datetime, datetime]:
    """
    Get start and end of week for a given date.
    
    Args:
        date: Date to get week for (defaults to current date)
        
    Returns:
        Tuple of (week_start, week_end)
    """
    if not date:
        date = datetime.utcnow()
    
    week_start = date - timedelta(days=date.weekday())
    week_start = week_start.replace(hour=0, minute=0, second=0, microsecond=0)
    
    week_end = week_start + timedelta(days=6, hours=23, minutes=59, seconds=59)
    
    return week_start, week_end

def safe_get(obj: Any, *keys, default=None) -> Any:
    """
    Safely get nested dictionary values.
    
    Args:
        obj: Object to get value from
        *keys: Keys to traverse
        default: Default value if key not found
        
    Returns:
        Value or default
    """
    try:
        for key in keys:
            obj = obj[key]
        return obj
    except (KeyError, TypeError, IndexError):
        return default
