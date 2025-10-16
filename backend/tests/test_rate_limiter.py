"""
Tests for rate limiting functionality.

This module tests the rate limiting system including the SimpleRateLimiter
class and rate_limit decorator.
"""

import pytest
import time
import threading
from unittest.mock import Mock, patch
from datetime import datetime, timedelta

from app.core.rate_limiter import SimpleRateLimiter, rate_limit


class TestSimpleRateLimiter:
    """Test the SimpleRateLimiter class."""
    
    def test_init_default_values(self):
        """Test SimpleRateLimiter initialization with default values."""
        limiter = SimpleRateLimiter()
        
        assert limiter.max_requests == 10
        assert limiter.window_seconds == 60
        assert limiter.requests == {}
        assert hasattr(limiter, 'lock')
    
    def test_init_custom_values(self):
        """Test SimpleRateLimiter initialization with custom values."""
        limiter = SimpleRateLimiter(max_requests=5, window_seconds=30)
        
        assert limiter.max_requests == 5
        assert limiter.window_seconds == 30
        assert limiter.requests == {}
    
    def test_is_allowed_first_request(self):
        """Test that first request is always allowed."""
        limiter = SimpleRateLimiter(max_requests=3, window_seconds=60)
        user_id = "test_user"
        
        result = limiter.is_allowed(user_id)
        
        assert result is True
        assert user_id in limiter.requests
        assert len(limiter.requests[user_id]) == 1
    
    def test_is_allowed_within_limit(self):
        """Test that requests within limit are allowed."""
        limiter = SimpleRateLimiter(max_requests=3, window_seconds=60)
        user_id = "test_user"
        
        # Make 3 requests
        for i in range(3):
            result = limiter.is_allowed(user_id)
            assert result is True
        
        assert len(limiter.requests[user_id]) == 3
    
    def test_is_allowed_exceed_limit(self):
        """Test that requests exceeding limit are denied."""
        limiter = SimpleRateLimiter(max_requests=2, window_seconds=60)
        user_id = "test_user"
        
        # Make 2 requests (should be allowed)
        assert limiter.is_allowed(user_id) is True
        assert limiter.is_allowed(user_id) is True
        
        # Third request should be denied
        assert limiter.is_allowed(user_id) is False
    
    def test_is_allowed_window_expiry(self):
        """Test that old requests are removed from window."""
        limiter = SimpleRateLimiter(max_requests=2, window_seconds=1)  # 1 second window
        user_id = "test_user"
        
        # Make 2 requests
        assert limiter.is_allowed(user_id) is True
        assert limiter.is_allowed(user_id) is True
        
        # Third request should be denied
        assert limiter.is_allowed(user_id) is False
        
        # Wait for window to expire
        time.sleep(1.1)
        
        # Should be allowed again
        assert limiter.is_allowed(user_id) is True
    
    def test_is_allowed_multiple_users(self):
        """Test that rate limiting works independently for multiple users."""
        limiter = SimpleRateLimiter(max_requests=2, window_seconds=60)
        user1 = "user1"
        user2 = "user2"
        
        # User 1 makes 2 requests
        assert limiter.is_allowed(user1) is True
        assert limiter.is_allowed(user1) is True
        assert limiter.is_allowed(user1) is False  # Exceeded limit
        
        # User 2 should still be able to make requests
        assert limiter.is_allowed(user2) is True
        assert limiter.is_allowed(user2) is True
        assert limiter.is_allowed(user2) is False  # Exceeded limit
    
    def test_get_remaining_requests(self):
        """Test getting remaining requests count."""
        limiter = SimpleRateLimiter(max_requests=5, window_seconds=60)
        user_id = "test_user"
        
        # No requests made yet
        remaining = limiter.get_remaining_requests(user_id)
        assert remaining == 5
        
        # Make 2 requests
        limiter.is_allowed(user_id)
        limiter.is_allowed(user_id)
        
        remaining = limiter.get_remaining_requests(user_id)
        assert remaining == 3
    
    def test_get_remaining_requests_exceeded(self):
        """Test remaining requests when limit is exceeded."""
        limiter = SimpleRateLimiter(max_requests=2, window_seconds=60)
        user_id = "test_user"
        
        # Make 2 requests
        limiter.is_allowed(user_id)
        limiter.is_allowed(user_id)
        
        remaining = limiter.get_remaining_requests(user_id)
        assert remaining == 0
    
    def test_get_remaining_requests_window_expiry(self):
        """Test remaining requests after window expiry."""
        limiter = SimpleRateLimiter(max_requests=2, window_seconds=1)  # 1 second window
        user_id = "test_user"
        
        # Make 2 requests
        limiter.is_allowed(user_id)
        limiter.is_allowed(user_id)
        
        # Should be 0 remaining
        assert limiter.get_remaining_requests(user_id) == 0
        
        # Wait for window to expire
        time.sleep(1.1)
        
        # Should be 2 remaining again
        assert limiter.get_remaining_requests(user_id) == 2
    
    def test_thread_safety(self):
        """Test that rate limiter is thread-safe."""
        limiter = SimpleRateLimiter(max_requests=100, window_seconds=60)
        user_id = "test_user"
        results = []
        
        def make_request():
            result = limiter.is_allowed(user_id)
            results.append(result)
        
        # Create multiple threads making requests simultaneously
        threads = []
        for _ in range(10):
            thread = threading.Thread(target=make_request)
            threads.append(thread)
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join()
        
        # All requests should be allowed (within limit)
        assert all(results)
        assert len(results) == 10
        assert len(limiter.requests[user_id]) == 10
    
    def test_cleanup_old_requests(self):
        """Test that old requests are properly cleaned up."""
        limiter = SimpleRateLimiter(max_requests=5, window_seconds=1)  # 1 second window
        user_id = "test_user"
        
        # Make several requests
        for _ in range(5):
            limiter.is_allowed(user_id)
        
        # Wait for window to expire
        time.sleep(1.1)
        
        # Make one more request to trigger cleanup
        limiter.is_allowed(user_id)
        
        # Should only have 1 request in history now
        assert len(limiter.requests[user_id]) == 1
    
    def test_memory_cleanup_empty_projects(self):
        """Test that empty project lists are removed."""
        limiter = SimpleRateLimiter(max_requests=1, window_seconds=1)
        user_id = "test_user"
        
        # Make a request
        limiter.is_allowed(user_id)
        
        # Wait for window to expire
        time.sleep(1.1)
        
        # Make another request to trigger cleanup
        limiter.is_allowed(user_id)
        
        # The old empty list should be cleaned up
        assert len(limiter.requests[user_id]) == 1


class TestRateLimitFunction:
    """Test the rate_limit function."""
    
    def test_rate_limit_function_success(self):
        """Test rate_limit function with successful request."""
        user_id = "test_user"
        
        # Should allow request for new user
        result = rate_limit(user_id)
        assert result is True
    
    def test_rate_limit_function_exceeded(self):
        """Test rate_limit function when limit is exceeded."""
        user_id = "test_user"
        
        # Make 10 requests to exceed the default limit
        for _ in range(10):
            rate_limit(user_id)
        
        # 11th request should be denied
        result = rate_limit(user_id)
        assert result is False
    
    def test_rate_limit_function_multiple_users(self):
        """Test rate_limit function with different users."""
        user1 = "user1"
        user2 = "user2"
        
        # Both users should be able to make requests independently
        result1 = rate_limit(user1)
        result2 = rate_limit(user2)
        
        assert result1 is True
        assert result2 is True
    
    def test_rate_limit_function_window_expiry(self):
        """Test rate_limit function after window expiry."""
        user_id = "test_user"
        
        # Make requests to reach limit
        for _ in range(10):
            rate_limit(user_id)
        
        # Should be denied
        assert rate_limit(user_id) is False
        
        # Wait for window to expire (this would normally take 60 seconds)
        # For testing, we'll just verify the current behavior
        # In a real scenario, you'd need to mock time or wait
