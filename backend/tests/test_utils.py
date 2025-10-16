"""
Tests for utility functions.

This module tests the utility functions used across the application
for formatting, validation, and common data transformations.
"""

import pytest
from datetime import datetime, timedelta
from unittest.mock import patch
import uuid

from app.utils.helpers import (
    generate_uuid,
    format_duration,
    format_time_ago,
    validate_email,
    validate_password,
    sanitize_filename,
    truncate_text,
    parse_duration_string,
    get_week_range,
    safe_get
)
from app.utils.validators import (
    is_valid_uuid,
    is_valid_date,
    is_valid_datetime,
    validate_project_name,
    validate_task_title,
    validate_time_duration,
    validate_hourly_rate,
    validate_priority,
    validate_status,
    validate_role,
    validate_file_size,
    validate_file_extension,
    sanitize_html,
    validate_json_structure
)


class TestHelpers:
    """Test helper utility functions."""
    
    def test_generate_uuid(self):
        """Test UUID generation."""
        uuid1 = generate_uuid()
        uuid2 = generate_uuid()
        
        assert isinstance(uuid1, str)
        assert isinstance(uuid2, str)
        assert uuid1 != uuid2
        assert is_valid_uuid(uuid1)
        assert is_valid_uuid(uuid2)
    
    @pytest.mark.parametrize("minutes,expected", [
        (0, "0m"),
        (30, "30m"),
        (60, "1h"),
        (90, "1h 30m"),
        (120, "2h"),
        (150, "2h 30m"),
        (0.5, "30s"),
        (0.1, "6s"),
        (None, "0m"),
        (-5, "0m"),
    ])
    def test_format_duration(self, minutes, expected):
        """Test duration formatting."""
        result = format_duration(minutes)
        assert result == expected
    
    def test_format_time_ago(self):
        """Test time ago formatting."""
        now = datetime.utcnow()
        
        # Test just now
        assert format_time_ago(now) == "Just now"
        
        # Test minutes ago
        minutes_ago = now - timedelta(minutes=5)
        assert "5 minute" in format_time_ago(minutes_ago)
        
        # Test hours ago
        hours_ago = now - timedelta(hours=2)
        assert "2 hour" in format_time_ago(hours_ago)
        
        # Test days ago
        days_ago = now - timedelta(days=3)
        assert "3 day" in format_time_ago(days_ago)
        
        # Test singular forms
        hour_ago = now - timedelta(hours=1)
        assert "1 hour ago" in format_time_ago(hour_ago)
        
        day_ago = now - timedelta(days=1)
        assert "1 day ago" in format_time_ago(day_ago)
        
        # Test invalid input
        assert format_time_ago(None) == "Unknown"
        assert format_time_ago("invalid") == "Unknown"
    
    @pytest.mark.parametrize("email,expected", [
        ("test@example.com", True),
        ("user.name@domain.co.uk", True),
        ("invalid-email", False),
        ("@domain.com", False),
        ("user@", False),
        ("", False),
        (None, False),
    ])
    def test_validate_email(self, email, expected):
        """Test email validation."""
        result = validate_email(email)
        assert result == expected
    
    @pytest.mark.parametrize("password,expected_valid,expected_message", [
        ("ValidPass123", True, "Password is valid"),
        ("", False, "Password is required"),
        (None, False, "Password is required"),
        ("short", False, "Password must be at least 8 characters long"),
        ("nouppercase123", False, "Password must contain at least one uppercase letter"),
        ("NOLOWERCASE123", False, "Password must contain at least one lowercase letter"),
        ("NoNumbers", False, "Password must contain at least one number"),
    ])
    def test_validate_password(self, password, expected_valid, expected_message):
        """Test password validation."""
        is_valid, message = validate_password(password)
        assert is_valid == expected_valid
        assert message == expected_message
    
    @pytest.mark.parametrize("filename,expected", [
        ("normal_file.txt", "normal_file.txt"),
        ("file with spaces.pdf", "file with spaces.pdf"),
        ("file<with>invalid:chars", "file_with_invalid_chars"),
        ("file/with\\path|separators", "file_with_path_separators"),
        ("", "file"),
        (None, "file"),
        ("   .   ", "file"),
        ("   file.txt   ", "file.txt"),
    ])
    def test_sanitize_filename(self, filename, expected):
        """Test filename sanitization."""
        result = sanitize_filename(filename)
        assert result == expected
    
    @pytest.mark.parametrize("text,max_length,suffix,expected", [
        ("Short text", 100, "...", "Short text"),
        ("Very long text that should be truncated", 20, "...", "Very long text th..."),
        ("", 10, "...", ""),
        (None, 10, "...", None),
        ("Exact length text", 15, "...", "Exact length..."),
    ])
    def test_truncate_text(self, text, max_length, suffix, expected):
        """Test text truncation."""
        result = truncate_text(text, max_length, suffix)
        assert result == expected
    
    @pytest.mark.parametrize("duration_str,expected", [
        ("2h 30m", 150),
        ("90m", 90),
        ("1h", 60),
        ("30m", 30),
        ("45s", 0),  # Less than 1 minute
        ("", None),
        (None, None),
        ("invalid", None),
        ("2h 30m 45s", 150),  # Only hours and minutes are parsed
    ])
    def test_parse_duration_string(self, duration_str, expected):
        """Test duration string parsing."""
        result = parse_duration_string(duration_str)
        assert result == expected
    
    def test_get_week_range(self):
        """Test week range calculation."""
        # Test with specific date
        test_date = datetime(2023, 1, 15)  # Sunday
        week_start, week_end = get_week_range(test_date)
        
        expected_start = datetime(2023, 1, 9, 0, 0, 0, 0)  # Monday
        expected_end = datetime(2023, 1, 15, 23, 59, 59, 0)  # Sunday
        
        assert week_start == expected_start
        assert week_end == expected_end
        
        # Test with None (current date)
        with patch('app.utils.helpers.datetime') as mock_datetime:
            mock_now = datetime(2023, 1, 15)
            mock_datetime.utcnow.return_value = mock_now
            
            week_start, week_end = get_week_range(None)
            
            # Should use current date
            assert week_start.weekday() == 0  # Monday
            assert week_end.weekday() == 6    # Sunday
    
    @pytest.mark.parametrize("obj,keys,default,expected", [
        ({"a": {"b": {"c": 1}}}, ["a", "b", "c"], None, 1),
        ({"a": {"b": {"c": 1}}}, ["a", "b"], None, {"c": 1}),
        ({"a": {"b": {"c": 1}}}, ["a", "b", "d"], "default", "default"),
        ({"a": {"b": {"c": 1}}}, ["a", "x"], "default", "default"),
        ({"a": {"b": {"c": 1}}}, ["x"], "default", "default"),
        (None, ["a"], "default", "default"),
        ([1, 2, 3], [0], None, 1),
        ([1, 2, 3], [5], "default", "default"),
    ])
    def test_safe_get(self, obj, keys, default, expected):
        """Test safe dictionary access."""
        result = safe_get(obj, *keys, default=default)
        assert result == expected


class TestValidators:
    """Test validation utility functions."""
    
    @pytest.mark.parametrize("uuid_string,expected", [
        ("123e4567-e89b-12d3-a456-426614174000", True),
        ("invalid-uuid", False),
        ("", False),
        (None, False),
    ])
    def test_is_valid_uuid(self, uuid_string, expected):
        """Test UUID validation."""
        result = is_valid_uuid(uuid_string)
        assert result == expected
    
    @pytest.mark.parametrize("date_string,format,expected", [
        ("2023-01-15", "%Y-%m-%d", True),
        ("15/01/2023", "%d/%m/%Y", True),
        ("invalid-date", "%Y-%m-%d", False),
        ("", "%Y-%m-%d", False),
        (None, "%Y-%m-%d", False),
    ])
    def test_is_valid_date(self, date_string, format, expected):
        """Test date validation."""
        result = is_valid_date(date_string, format)
        assert result == expected
    
    @pytest.mark.parametrize("datetime_string,format,expected", [
        ("2023-01-15T10:30:00", "%Y-%m-%dT%H:%M:%S", True),
        ("2023-01-15 10:30:00", "%Y-%m-%d %H:%M:%S", True),
        ("invalid-datetime", "%Y-%m-%dT%H:%M:%S", False),
        ("", "%Y-%m-%dT%H:%M:%S", False),
        (None, "%Y-%m-%dT%H:%M:%S", False),
    ])
    def test_is_valid_datetime(self, datetime_string, format, expected):
        """Test datetime validation."""
        result = is_valid_datetime(datetime_string, format)
        assert result == expected
    
    @pytest.mark.parametrize("name,expected_valid,expected_message", [
        ("Valid Project", True, "Project name is valid"),
        ("", False, "Project name is required"),
        ("   ", False, "Project name is required"),
        ("ab", False, "Project name must be at least 3 characters long"),
        ("a" * 101, False, "Project name must be less than 100 characters"),
        ("Valid Name", True, "Project name is valid"),
    ])
    def test_validate_project_name(self, name, expected_valid, expected_message):
        """Test project name validation."""
        is_valid, message = validate_project_name(name)
        assert is_valid == expected_valid
        assert message == expected_message
    
    @pytest.mark.parametrize("title,expected_valid,expected_message", [
        ("Valid Task Title", True, "Task title is valid"),
        ("", False, "Task title is required"),
        ("   ", False, "Task title is required"),
        ("ab", False, "Task title must be at least 3 characters long"),
        ("a" * 201, False, "Task title must be less than 200 characters"),
        ("Valid Title", True, "Task title is valid"),
    ])
    def test_validate_task_title(self, title, expected_valid, expected_message):
        """Test task title validation."""
        is_valid, message = validate_task_title(title)
        assert is_valid == expected_valid
        assert message == expected_message
    
    @pytest.mark.parametrize("minutes,expected_valid,expected_message", [
        (30, True, "Duration is valid"),
        (0, True, "Duration is valid"),
        (1440, True, "Duration is valid"),
        (None, False, "Duration is required"),
        (-5, False, "Duration cannot be negative"),
        (1500, False, "Duration cannot exceed 24 hours"),
        ("invalid", False, "Duration must be a number"),
    ])
    def test_validate_time_duration(self, minutes, expected_valid, expected_message):
        """Test time duration validation."""
        is_valid, message = validate_time_duration(minutes)
        assert is_valid == expected_valid
        assert message == expected_message
    
    @pytest.mark.parametrize("rate,expected_valid,expected_message", [
        (25.50, True, "Hourly rate is valid"),
        (0, True, "Hourly rate is valid"),
        (10000, True, "Hourly rate is valid"),
        (None, True, "Hourly rate is optional"),
        (-5, False, "Hourly rate cannot be negative"),
        (15000, False, "Hourly rate seems too high"),
        ("invalid", False, "Hourly rate must be a number"),
    ])
    def test_validate_hourly_rate(self, rate, expected_valid, expected_message):
        """Test hourly rate validation."""
        is_valid, message = validate_hourly_rate(rate)
        assert is_valid == expected_valid
        assert message == expected_message
    
    @pytest.mark.parametrize("priority,expected_valid,expected_message", [
        ("low", True, "Priority is valid"),
        ("medium", True, "Priority is valid"),
        ("high", True, "Priority is valid"),
        ("urgent", True, "Priority is valid"),
        ("LOW", True, "Priority is valid"),
        ("", False, "Priority is required"),
        ("invalid", False, "Priority must be one of: low, medium, high, urgent"),
    ])
    def test_validate_priority(self, priority, expected_valid, expected_message):
        """Test priority validation."""
        is_valid, message = validate_priority(priority)
        assert is_valid == expected_valid
        assert message == expected_message
    
    @pytest.mark.parametrize("status,expected_valid,expected_message", [
        ("todo", True, "Status is valid"),
        ("in_progress", True, "Status is valid"),
        ("review", True, "Status is valid"),
        ("done", True, "Status is valid"),
        ("cancelled", True, "Status is valid"),
        ("TODO", True, "Status is valid"),
        ("", False, "Status is required"),
        ("invalid", False, "Status must be one of: todo, in_progress, review, done, cancelled"),
    ])
    def test_validate_status(self, status, expected_valid, expected_message):
        """Test status validation."""
        is_valid, message = validate_status(status)
        assert is_valid == expected_valid
        assert message == expected_message
    
    @pytest.mark.parametrize("role,expected_valid,expected_message", [
        ("owner", True, "Role is valid"),
        ("project_manager", True, "Role is valid"),
        ("team_lead", True, "Role is valid"),
        ("member", True, "Role is valid"),
        ("OWNER", True, "Role is valid"),
        ("", False, "Role is required"),
        ("invalid", False, "Role must be one of: owner, project_manager, team_lead, member"),
    ])
    def test_validate_role(self, role, expected_valid, expected_message):
        """Test role validation."""
        is_valid, message = validate_role(role)
        assert is_valid == expected_valid
        assert message == expected_message
    
    @pytest.mark.parametrize("size_bytes,max_mb,expected_valid,expected_message", [
        (1024, 10, True, "File size is valid"),
        (10 * 1024 * 1024, 10, True, "File size is valid"),
        (0, 10, False, "File size must be greater than 0"),
        (-1024, 10, False, "File size must be greater than 0"),
        (11 * 1024 * 1024, 10, False, "File size must be less than 10MB"),
    ])
    def test_validate_file_size(self, size_bytes, max_mb, expected_valid, expected_message):
        """Test file size validation."""
        is_valid, message = validate_file_size(size_bytes, max_mb)
        assert is_valid == expected_valid
        assert message == expected_message
    
    @pytest.mark.parametrize("filename,allowed_extensions,expected_valid,expected_message", [
        ("file.jpg", [".jpg", ".png"], True, "File extension is valid"),
        ("file.PNG", [".jpg", ".png"], True, "File extension is valid"),
        ("", [".jpg", ".png"], False, "Filename is required"),
        ("file", [".jpg", ".png"], False, "File must have an extension"),
        ("file.txt", [".jpg", ".png"], False, "File extension must be one of: .jpg, .png"),
    ])
    def test_validate_file_extension(self, filename, allowed_extensions, expected_valid, expected_message):
        """Test file extension validation."""
        is_valid, message = validate_file_extension(filename, allowed_extensions)
        assert is_valid == expected_valid
        assert message == expected_message
    
    @pytest.mark.parametrize("text,expected", [
        ("<p>Safe text</p>", "<p>Safe text</p>"),
        ("<script>alert('xss')</script>", ""),
        ("<iframe src='malicious'></iframe>", ""),
        ("<div onclick='alert()'>Click me</div>", "<div>Click me</div>"),
        ("<img onload='alert()' src='test.jpg'>", "<img src='test.jpg'>"),
        ("", ""),
        (None, ""),
    ])
    def test_sanitize_html(self, text, expected):
        """Test HTML sanitization."""
        result = sanitize_html(text)
        assert result == expected
    
    @pytest.mark.parametrize("data,required_keys,expected_valid,expected_message", [
        ({"a": 1, "b": 2}, ["a", "b"], True, "JSON structure is valid"),
        ({"a": 1}, ["a", "b"], False, "Missing required keys: b"),
        ({"a": 1}, ["a"], True, "JSON structure is valid"),
        (None, ["a"], False, "Data must be a dictionary"),
        ("string", ["a"], False, "Data must be a dictionary"),
        ([], ["a"], False, "Data must be a dictionary"),
    ])
    def test_validate_json_structure(self, data, required_keys, expected_valid, expected_message):
        """Test JSON structure validation."""
        is_valid, message = validate_json_structure(data, required_keys)
        assert is_valid == expected_valid
        assert message == expected_message
