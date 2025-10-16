"""
Rate Limiting Module for API Protection

This module implements a simple but effective rate limiting system to prevent
API abuse and ensure fair usage of resources. It tracks user requests within
configurable time windows and limits the number of requests per user.

The rate limiter uses an in-memory sliding window approach with thread-safe
operations to track request timestamps and enforce limits. It's particularly
useful for protecting AI endpoints and other resource-intensive operations.

Note: This is a simple in-memory implementation. For production use with
multiple server instances, consider using Redis or a similar distributed
cache for rate limiting state.
"""

from datetime import datetime, timedelta
from typing import Dict, Tuple
import threading

class SimpleRateLimiter:
    """
    Simple in-memory rate limiter with sliding window implementation.
    
    This class tracks user requests within a configurable time window and
    enforces rate limits to prevent API abuse. It uses a sliding window
    approach where old requests outside the window are automatically removed.
    
    The rate limiter is thread-safe and can be used across multiple
    concurrent requests without race conditions.
    """
    
    def __init__(self, max_requests: int = 10, window_seconds: int = 60):
        """
        Initialize the rate limiter with configuration parameters.
        
        Args:
            max_requests: Maximum number of requests allowed per user within the window
            window_seconds: Time window in seconds for rate limiting (sliding window)
            
        Note:
            Default settings allow 10 requests per minute per user.
            These settings are suitable for most API endpoints but can be
            adjusted based on specific endpoint requirements.
        """
        self.max_requests = max_requests          # Maximum requests allowed per window
        self.window_seconds = window_seconds      # Time window in seconds
        self.requests: Dict[str, list] = {}       # User request history: {user_id: [timestamps]}
        self.lock = threading.Lock()              # Thread safety lock for concurrent access
    
    def is_allowed(self, user_id: str) -> bool:
        """
        Check if a user is allowed to make a request based on rate limits.
        
        This method implements the core rate limiting logic using a sliding window.
        It removes old requests outside the time window and checks if the user
        has exceeded their request limit.
        
        Args:
            user_id: Unique identifier for the user making the request
            
        Returns:
            bool: True if request is allowed, False if rate limit exceeded
            
        Note:
            This method is thread-safe and can be called concurrently from
            multiple threads without race conditions. It automatically
            cleans up old request timestamps to prevent memory leaks.
        """
        with self.lock:  # Ensure thread safety for concurrent access
            now = datetime.utcnow()  # Current timestamp in UTC
            window_start = now - timedelta(seconds=self.window_seconds)  # Window start time
            
            # Initialize user's request history if not exists
            if user_id not in self.requests:
                self.requests[user_id] = []
            
            # Remove old requests outside the sliding window
            # This keeps the request history clean and prevents memory leaks
            self.requests[user_id] = [
                req_time for req_time in self.requests[user_id] 
                if req_time > window_start  # Keep only requests within the window
            ]
            
            # Check if user has exceeded the rate limit
            if len(self.requests[user_id]) >= self.max_requests:
                return False  # Rate limit exceeded
            
            # Add current request timestamp to user's history
            self.requests[user_id].append(now)
            return True  # Request allowed
    
    def get_remaining_requests(self, user_id: str) -> int:
        """
        Get the number of remaining requests for a user within the current window.
        
        This method provides information about how many requests a user can
        still make before hitting the rate limit. It's useful for providing
        feedback to users about their current usage.
        
        Args:
            user_id: Unique identifier for the user
            
        Returns:
            int: Number of remaining requests (0 if limit exceeded)
            
        Note:
            This method also performs cleanup of old requests, so it's safe
            to call frequently without performance concerns.
        """
        with self.lock:  # Ensure thread safety
            now = datetime.utcnow()  # Current timestamp in UTC
            window_start = now - timedelta(seconds=self.window_seconds)  # Window start time
            
            # If user has no request history, they have full quota available
            if user_id not in self.requests:
                return self.max_requests
            
            # Remove old requests outside the sliding window
            self.requests[user_id] = [
                req_time for req_time in self.requests[user_id] 
                if req_time > window_start  # Keep only requests within the window
            ]
            
            # Calculate remaining requests (cannot be negative)
            return max(0, self.max_requests - len(self.requests[user_id]))

# Global rate limiter instance for AI endpoints
# This instance is shared across the application and provides rate limiting
# for AI-related operations which are typically more resource-intensive
ai_rate_limiter = SimpleRateLimiter(max_requests=10, window_seconds=60)

def rate_limit(user_id: str) -> bool:
    """
    Simple rate limiting function for API endpoints.
    
    Args:
        user_id: User identifier for rate limiting
        
    Returns:
        bool: True if request is allowed, False if rate limited
    """
    return ai_rate_limiter.is_allowed(user_id)
