"""
Rate limiting middleware for Mobile Plan Management API.

This module provides rate limiting functionality to protect the API from abuse
and ensure fair usage across all users with in-memory tracking.
"""

import logging
import time
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from collections import defaultdict

from fastapi import Request, Response, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)


class RateLimitStore:
    """
    In-memory store for rate limiting data.
    
    Tracks requests per IP address and per email/mobile for OTP endpoints.
    """
    
    def __init__(self):
        # General rate limiting: IP -> [timestamps]
        self.ip_requests: Dict[str, List[float]] = defaultdict(list)
        
        # OTP rate limiting: email/mobile -> [timestamps]  
        self.otp_requests: Dict[str, List[float]] = defaultdict(list)
        
        # Login attempt tracking: IP -> [timestamps]
        self.login_attempts: Dict[str, List[float]] = defaultdict(list)
        
        # Failed login tracking: IP -> [timestamps]
        self.failed_logins: Dict[str, List[float]] = defaultdict(list)
    
    def cleanup_old_entries(self, window_seconds: int = 3600):
        """Remove entries older than the specified window."""
        current_time = time.time()
        cutoff_time = current_time - window_seconds
        
        # Clean general requests
        for ip in list(self.ip_requests.keys()):
            self.ip_requests[ip] = [t for t in self.ip_requests[ip] if t > cutoff_time]
            if not self.ip_requests[ip]:
                del self.ip_requests[ip]
        
        # Clean OTP requests
        for key in list(self.otp_requests.keys()):
            self.otp_requests[key] = [t for t in self.otp_requests[key] if t > cutoff_time]
            if not self.otp_requests[key]:
                del self.otp_requests[key]
        
        # Clean login attempts
        for ip in list(self.login_attempts.keys()):
            self.login_attempts[ip] = [t for t in self.login_attempts[ip] if t > cutoff_time]
            if not self.login_attempts[ip]:
                del self.login_attempts[ip]
        
        # Clean failed logins
        for ip in list(self.failed_logins.keys()):
            self.failed_logins[ip] = [t for t in self.failed_logins[ip] if t > cutoff_time]
            if not self.failed_logins[ip]:
                del self.failed_logins[ip]


# Global rate limit store
rate_limit_store = RateLimitStore()


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Rate limiting middleware using in-memory storage.
    """
    
    def __init__(self, app):
        super().__init__(app)
        self.last_cleanup = time.time()
    
    async def dispatch(self, request: Request, call_next):
        """Process request with rate limiting."""
        
        # Cleanup old entries every 5 minutes
        current_time = time.time()
        if current_time - self.last_cleanup > 300:  # 5 minutes
            rate_limit_store.cleanup_old_entries()
            self.last_cleanup = current_time
        
        # Get client IP
        client_ip = self._get_client_ip(request)
        
        # Check rate limits based on endpoint
        path = request.url.path
        method = request.method
        
        try:
            # Check general rate limits
            if not self._check_general_rate_limit(client_ip):
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Too many requests. Please try again later."
                )
            
            # Check specific endpoint limits
            if "/auth/send-otp" in path or "/auth/verify-otp" in path:
                email_or_mobile = await self._extract_email_or_mobile(request)
                if email_or_mobile and not self._check_otp_rate_limit(email_or_mobile):
                    raise HTTPException(
                        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                        detail="Too many OTP requests. Please try again in an hour."
                    )
            
            elif "/auth/login" in path and method == "POST":
                if not self._check_login_rate_limit(client_ip):
                    raise HTTPException(
                        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                        detail="Too many login attempts. Please try again later."
                    )
            
            # Process the request
            response = await call_next(request)
            
            # Record successful request
            rate_limit_store.ip_requests[client_ip].append(current_time)
            
            # Handle login success/failure tracking
            if "/auth/login" in path and method == "POST":
                if response.status_code == 200:
                    # Clear failed login attempts on successful login
                    if client_ip in rate_limit_store.failed_logins:
                        del rate_limit_store.failed_logins[client_ip]
                else:
                    # Record failed login attempt
                    rate_limit_store.failed_logins[client_ip].append(current_time)
            
            # Add rate limit headers
            remaining = self._get_remaining_requests(client_ip)
            response.headers["X-RateLimit-Limit"] = "100"
            response.headers["X-RateLimit-Remaining"] = str(remaining)
            response.headers["X-RateLimit-Reset"] = str(int(current_time + 900))  # 15 minutes
            
            return response
            
        except HTTPException:
            # Record the rate limit violation
            rate_limit_store.ip_requests[client_ip].append(current_time)
            raise
    
    def _get_client_ip(self, request: Request) -> str:
        """Extract client IP address."""
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip
        
        if request.client:
            return request.client.host
        
        return "unknown"
    
    async def _extract_email_or_mobile(self, request: Request) -> Optional[str]:
        """Extract email or mobile from request body for OTP rate limiting."""
        try:
            # This is a simplified extraction - in practice you might need to parse JSON
            # For now, return None to disable OTP-specific rate limiting
            return None
        except Exception:
            return None
    
    def _check_general_rate_limit(self, client_ip: str) -> bool:
        """Check general rate limit: 100 requests per 15 minutes."""
        current_time = time.time()
        window_start = current_time - 900  # 15 minutes
        
        # Count requests in the current window
        recent_requests = [t for t in rate_limit_store.ip_requests[client_ip] if t > window_start]
        rate_limit_store.ip_requests[client_ip] = recent_requests
        
        return len(recent_requests) < 100
    
    def _check_otp_rate_limit(self, email_or_mobile: str) -> bool:
        """Check OTP rate limit: 3 requests per hour."""
        current_time = time.time()
        window_start = current_time - 3600  # 1 hour
        
        # Count OTP requests in the current window
        recent_requests = [t for t in rate_limit_store.otp_requests[email_or_mobile] if t > window_start]
        rate_limit_store.otp_requests[email_or_mobile] = recent_requests
        
        if len(recent_requests) >= 3:
            return False
        
        # Record this OTP request
        rate_limit_store.otp_requests[email_or_mobile].append(current_time)
        return True
    
    def _check_login_rate_limit(self, client_ip: str) -> bool:
        """Check login rate limit: 5 failed attempts per 15 minutes."""
        current_time = time.time()
        window_start = current_time - 900  # 15 minutes
        
        # Count failed login attempts in the current window
        recent_failures = [t for t in rate_limit_store.failed_logins[client_ip] if t > window_start]
        rate_limit_store.failed_logins[client_ip] = recent_failures
        
        return len(recent_failures) < 5
    
    def _get_remaining_requests(self, client_ip: str) -> int:
        """Get remaining requests for the current window."""
        current_time = time.time()
        window_start = current_time - 900  # 15 minutes
        
        recent_requests = [t for t in rate_limit_store.ip_requests[client_ip] if t > window_start]
        return max(0, 100 - len(recent_requests))


# Utility functions for manual rate limiting checks
def limit_requests(client_ip: str, limit: int = 100, window_minutes: int = 15) -> bool:
    """
    Check if IP is within rate limit.
    
    Args:
        client_ip: IP address to check
        limit: Maximum requests allowed
        window_minutes: Time window in minutes
    
    Returns:
        True if within limit, False if exceeded
    """
    current_time = time.time()
    window_start = current_time - (window_minutes * 60)
    
    recent_requests = [t for t in rate_limit_store.ip_requests[client_ip] if t > window_start]
    rate_limit_store.ip_requests[client_ip] = recent_requests
    
    if len(recent_requests) >= limit:
        return False
    
    rate_limit_store.ip_requests[client_ip].append(current_time)
    return True


def limit_otp_requests(email_or_mobile: str, limit: int = 3, window_hours: int = 1) -> bool:
    """
    Check OTP request rate limit.
    
    Args:
        email_or_mobile: Email or mobile number
        limit: Maximum OTP requests allowed
        window_hours: Time window in hours
    
    Returns:
        True if within limit, False if exceeded
    """
    current_time = time.time()
    window_start = current_time - (window_hours * 3600)
    
    recent_requests = [t for t in rate_limit_store.otp_requests[email_or_mobile] if t > window_start]
    rate_limit_store.otp_requests[email_or_mobile] = recent_requests
    
    if len(recent_requests) >= limit:
        return False
    
    rate_limit_store.otp_requests[email_or_mobile].append(current_time)
    return True


def limit_login_attempts(client_ip: str, limit: int = 5, window_minutes: int = 15) -> bool:
    """
    Check login attempt rate limit.
    
    Args:
        client_ip: IP address to check
        limit: Maximum failed attempts allowed
        window_minutes: Time window in minutes
    
    Returns:
        True if within limit, False if exceeded
    """
    current_time = time.time()
    window_start = current_time - (window_minutes * 60)
    
    recent_failures = [t for t in rate_limit_store.failed_logins[client_ip] if t > window_start]
    rate_limit_store.failed_logins[client_ip] = recent_failures
    
    return len(recent_failures) < limit


def clear_failed_login_attempts(client_ip: str):
    """Clear failed login attempts for an IP (called on successful login)."""
    if client_ip in rate_limit_store.failed_logins:
        del rate_limit_store.failed_logins[client_ip]


def record_failed_login(client_ip: str):
    """Record a failed login attempt."""
    current_time = time.time()
    rate_limit_store.failed_logins[client_ip].append(current_time)
