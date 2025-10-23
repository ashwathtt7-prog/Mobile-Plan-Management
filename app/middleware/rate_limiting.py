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
        self.default_limit = default_limit
        self.default_window = default_window
        
        # Storage for rate limit data (in production, use Redis)
        self.request_counts: Dict[str, deque] = defaultdict(deque)
        self.last_cleanup = time.time()
        self.cleanup_interval = 300  # 5 minutes
        
        # Endpoint-specific rate limits
        self.endpoint_limits = {
            # Authentication endpoints (more restrictive)
            "/api/v1/auth/register": (10, 3600),  # 10 registrations per hour
            "/api/v1/auth/login": (20, 3600),     # 20 login attempts per hour
            "/api/v1/auth/verify-otp": (15, 3600), # 15 OTP verifications per hour
            "/api/v1/auth/request-otp": (10, 3600), # 10 OTP requests per hour
            "/api/v1/auth/reset-password": (5, 3600), # 5 password resets per hour
            "/api/v1/auth/refresh-token": (50, 3600), # 50 token refreshes per hour
            
            # Profile endpoints (moderate limits)
            "/api/v1/profile": (100, 3600),       # 100 profile requests per hour
            "/api/v1/profile/notifications": (50, 3600), # 50 notification updates per hour
            "/api/v1/profile/payment-methods": (30, 3600), # 30 payment method operations per hour
            
            # Health check (very permissive)
            "/api/v1/health": (1000, 3600),      # 1000 health checks per hour
        }
    
    async def dispatch(self, request: Request, call_next):
        """
        Process the request and apply rate limiting.
        
        Args:
            request: The incoming request
            call_next: The next middleware or endpoint
            
        Returns:
            Response: The response with rate limit headers
            
        Raises:
            HTTPException: 429 if rate limit exceeded
        """
        # Get client identifier
        client_id = self._get_client_id(request)
        
        # Get endpoint and its limits
        endpoint = self._normalize_endpoint(request.url.path)
        limit, window = self._get_limits_for_endpoint(endpoint)
        
        # Check rate limit
        try:
            self._check_rate_limit(client_id, endpoint, limit, window)
        except RateLimitExceededException as e:
            logger.warning(f"Rate limit exceeded for {client_id} on {endpoint}: {e.message}")
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=str(e),
                headers=self._get_rate_limit_headers(client_id, endpoint, limit, window)
            )
        
        # Process the request
        response = await call_next(request)
        
        # Add rate limit headers to response
        headers = self._get_rate_limit_headers(client_id, endpoint, limit, window)
        for key, value in headers.items():
            response.headers[key] = value
        
        # Periodic cleanup
        self._cleanup_old_requests()
        
        return response
    
    def _get_client_id(self, request: Request) -> str:
        """
        Get client identifier for rate limiting.
        
        Uses user ID if authenticated, otherwise falls back to IP address.
        
        Args:
            request: The incoming request
            
        Returns:
            str: Client identifier
        """
        # Try to get user ID from token (if authenticated)
        try:
            # Check if there's an Authorization header
            auth_header = request.headers.get("Authorization")
            if auth_header and auth_header.startswith("Bearer "):
                # In a real implementation, you would decode the JWT token here
                # For now, we'll use a simple approach
                token = auth_header.split(" ")[1]
                # This is a simplified approach - in production, decode JWT to get user_id
                return f"user_{hash(token) % 10000}"
        except Exception:
            pass
        
        # Fall back to IP address
        client_ip = request.client.host
        x_forwarded_for = request.headers.get("X-Forwarded-For")
        if x_forwarded_for:
            client_ip = x_forwarded_for.split(",")[0].strip()
        
        return f"ip_{client_ip}"
    
    def _normalize_endpoint(self, path: str) -> str:
        """
        Normalize endpoint path for consistent rate limiting.
        
        Args:
            path: The request path
            
        Returns:
            str: Normalized endpoint path
        """
        # Remove query parameters
        if "?" in path:
            path = path.split("?")[0]
        
        # Remove trailing slash
        if path.endswith("/") and path != "/":
            path = path[:-1]
        
        # Handle dynamic path parameters (e.g., /profile/payment-methods/{id})
        path_parts = path.split("/")
        normalized_parts = []
        
        for part in path_parts:
            # Check if part looks like a UUID or ID
            if self._is_dynamic_segment(part):
                normalized_parts.append("{id}")
            else:
                normalized_parts.append(part)
        
        return "/".join(normalized_parts)
    
    def _is_dynamic_segment(self, segment: str) -> bool:
        """
        Check if a path segment is likely a dynamic parameter.
        
        Args:
            segment: Path segment to check
            
        Returns:
            bool: True if segment appears to be dynamic
        """
        # Check for UUID pattern
        if len(segment) == 36 and segment.count("-") == 4:
            return True
        
        # Check for numeric ID
        if segment.isdigit():
            return True
        
        # Check for other common ID patterns
        if len(segment) > 10 and all(c.isalnum() or c == "-" for c in segment):
            return True
        
        return False
    
    def _get_limits_for_endpoint(self, endpoint: str) -> Tuple[int, int]:
        """
        Get rate limits for a specific endpoint.
        
        Args:
            endpoint: The normalized endpoint path
            
        Returns:
            Tuple[int, int]: (limit, window) for the endpoint
        """
        # Check for exact match first
        if endpoint in self.endpoint_limits:
            return self.endpoint_limits[endpoint]
        
        # Check for pattern matches
        for pattern, limits in self.endpoint_limits.items():
            if self._endpoint_matches_pattern(endpoint, pattern):
                return limits
        
        # Return default limits
        return self.default_limit, self.default_window
    
    def _endpoint_matches_pattern(self, endpoint: str, pattern: str) -> bool:
        """
        Check if an endpoint matches a pattern.
        
        Args:
            endpoint: The actual endpoint
            pattern: The pattern to match against
            
        Returns:
            bool: True if endpoint matches pattern
        """
        endpoint_parts = endpoint.split("/")
        pattern_parts = pattern.split("/")
        
        if len(endpoint_parts) != len(pattern_parts):
            return False
        
        for ep, pp in zip(endpoint_parts, pattern_parts):
            if pp != "{id}" and ep != pp:
                return False
        
        return True
    
    def _check_rate_limit(self, client_id: str, endpoint: str, limit: int, window: int):
        """
        Check if the request exceeds rate limits.
        
        Args:
            client_id: Client identifier
            endpoint: Endpoint being accessed
            limit: Request limit
            window: Time window in seconds
            
        Raises:
            RateLimitExceededException: If rate limit is exceeded
        """
        current_time = time.time()
        key = f"{client_id}:{endpoint}"
        
        # Get or create request queue for this client/endpoint
        request_queue = self.request_counts[key]
        
        # Remove old requests outside the window
        cutoff_time = current_time - window
        while request_queue and request_queue[0] < cutoff_time:
            request_queue.popleft()
        
        # Check if limit is exceeded
        if len(request_queue) >= limit:
            oldest_request = request_queue[0]
            retry_after = int(oldest_request + window - current_time)
            raise RateLimitExceededException(
                f"Rate limit exceeded. Try again in {retry_after} seconds."
            )
        
        # Add current request to queue
        request_queue.append(current_time)
    
    def _get_rate_limit_headers(self, client_id: str, endpoint: str, limit: int, window: int) -> Dict[str, str]:
        """
        Generate rate limit headers for the response.
        
        Args:
            client_id: Client identifier
            endpoint: Endpoint being accessed
            limit: Request limit
            window: Time window in seconds
            
        Returns:
            Dict[str, str]: Headers to add to response
        """
        key = f"{client_id}:{endpoint}"
        request_queue = self.request_counts.get(key, deque())
        
        current_time = time.time()
        cutoff_time = current_time - window
        
        # Count valid requests in current window
        valid_requests = sum(1 for req_time in request_queue if req_time >= cutoff_time)
        remaining = max(0, limit - valid_requests)
        
        # Calculate reset time
        if request_queue:
            oldest_valid = next((req_time for req_time in request_queue if req_time >= cutoff_time), None)
            if oldest_valid:
                reset_time = int(oldest_valid + window)
            else:
                reset_time = int(current_time + window)
        else:
            reset_time = int(current_time + window)
        
        return {
            "X-RateLimit-Limit": str(limit),
            "X-RateLimit-Remaining": str(remaining),
            "X-RateLimit-Reset": str(reset_time),
            "X-RateLimit-Window": str(window)
        }
    
    def _cleanup_old_requests(self):
        """
        Periodically clean up old request data to prevent memory leaks.
        """
        current_time = time.time()
        
        # Only cleanup every 5 minutes
        if current_time - self.last_cleanup < self.cleanup_interval:
            return
        
        self.last_cleanup = current_time
        
        # Clean up old request queues
        keys_to_remove = []
        for key, request_queue in self.request_counts.items():
            # Remove requests older than 2 hours (conservative cleanup)
            cutoff_time = current_time - 7200
            while request_queue and request_queue[0] < cutoff_time:
                request_queue.popleft()
            
            # Remove empty queues
            if not request_queue:
                keys_to_remove.append(key)
        
        for key in keys_to_remove:
            del self.request_counts[key]
        
        logger.info(f"Rate limit cleanup completed. Active keys: {len(self.request_counts)}")


# Rate limiting configuration for different environments
class RateLimitConfig:
    """Configuration class for rate limiting settings."""
    
    # Development settings (more permissive)
    DEVELOPMENT = {
        "default_limit": 1000,
        "default_window": 3600,
        "endpoint_limits": {
            "/api/v1/auth/register": (100, 3600),
            "/api/v1/auth/login": (200, 3600),
            "/api/v1/auth/verify-otp": (150, 3600),
            "/api/v1/auth/request-otp": (100, 3600),
            "/api/v1/auth/reset-password": (50, 3600),
        }
    }
    
    # Production settings (more restrictive)
    PRODUCTION = {
        "default_limit": 100,
        "default_window": 3600,
        "endpoint_limits": {
            "/api/v1/auth/register": (10, 3600),
            "/api/v1/auth/login": (20, 3600),
            "/api/v1/auth/verify-otp": (15, 3600),
            "/api/v1/auth/request-otp": (10, 3600),
            "/api/v1/auth/reset-password": (5, 3600),
        }
    }
    
    # Testing settings (very permissive)
    TESTING = {
        "default_limit": 10000,
        "default_window": 3600,
        "endpoint_limits": {}
    }


def create_rate_limit_middleware(environment: str = "development") -> RateLimitMiddleware:
    """
    Factory function to create rate limiting middleware with environment-specific settings.
    
    Args:
        environment: Environment name ("development", "production", or "testing")
        
    Returns:
        RateLimitMiddleware: Configured middleware instance
    """
    config_map = {
        "development": RateLimitConfig.DEVELOPMENT,
        "production": RateLimitConfig.PRODUCTION,
        "testing": RateLimitConfig.TESTING
    }
    
    config = config_map.get(environment, RateLimitConfig.DEVELOPMENT)
    
    def middleware_factory(app):
        middleware = RateLimitMiddleware(
            app,
            default_limit=config["default_limit"],
            default_window=config["default_window"]
        )
        # Update endpoint-specific limits
        middleware.endpoint_limits.update(config["endpoint_limits"])
        return middleware
    
    return middleware_factory
