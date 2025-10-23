"""
Logging middleware for FastAPI application.

This middleware logs all incoming requests and outgoing responses,
including request details, response times, and error tracking.
"""

import logging
import time
import uuid
from typing import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response as StarletteResponse

logger = logging.getLogger(__name__)


class LoggingMiddleware(BaseHTTPMiddleware):
    """
    Middleware to log all HTTP requests and responses.
    
    Logs:
    - Request method, path, and client IP
    - Request headers (excluding sensitive data)
    - Response status code and processing time
    - Error details with full traceback
    """
    
    def __init__(self, app, name: str = "LoggingMiddleware"):
        super().__init__(app)
        self.name = name
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        Process request and log details.
        """
        # Generate unique request ID
        request_id = str(uuid.uuid4())
        
        # Add request ID to request state
        request.state.request_id = request_id
        
        # Get client IP
        client_ip = self._get_client_ip(request)
        
        # Start timing
        start_time = time.time()
        
        # Log incoming request
        logger.info(
            f"Request [{request_id}] {request.method} {request.url.path} "
            f"from {client_ip}"
        )
        
        # Log query parameters if present
        if request.url.query:
            logger.debug(f"Request [{request_id}] Query params: {request.url.query}")
        
        # Log request headers (excluding sensitive ones)
        headers_to_log = self._filter_headers(dict(request.headers))
        if headers_to_log:
            logger.debug(f"Request [{request_id}] Headers: {headers_to_log}")
        
        try:
            # Process the request
            response: StarletteResponse = await call_next(request)
            
            # Calculate processing time
            process_time = time.time() - start_time
            
            # Add request ID and processing time to response headers
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Process-Time"] = f"{process_time:.3f}"
            
            # Log successful response
            logger.info(
                f"Response [{request_id}] {response.status_code} "
                f"in {process_time:.3f}s"
            )
            
            # Log response headers in debug mode
            if logger.isEnabledFor(logging.DEBUG):
                response_headers = dict(response.headers)
                logger.debug(f"Response [{request_id}] Headers: {response_headers}")
            
            return response
            
        except Exception as e:
            # Calculate processing time for error case
            process_time = time.time() - start_time
            
            # Log error with full traceback
            logger.error(
                f"Request [{request_id}] ERROR after {process_time:.3f}s: {str(e)}",
                exc_info=True
            )
            
            # Re-raise the exception to be handled by exception handlers
            raise
    
    def _get_client_ip(self, request: Request) -> str:
        """
        Extract client IP address from request.
        
        Checks X-Forwarded-For header first (for proxy/load balancer scenarios),
        then falls back to direct client IP.
        """
        # Check for forwarded IP (from proxy/load balancer)
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            # Take the first IP in case of multiple proxies
            return forwarded_for.split(",")[0].strip()
        
        # Check for real IP header
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip
        
        # Fall back to direct client IP
        if request.client:
            return request.client.host
        
        return "unknown"
    
    def _filter_headers(self, headers: dict) -> dict:
        """
        Filter out sensitive headers from logging.
        
        Removes or masks sensitive information like authorization tokens,
        API keys, and other potentially sensitive data.
        """
        sensitive_headers = {
            "authorization",
            "cookie",
            "x-api-key",
            "x-auth-token",
            "authentication"
        }
        
        filtered = {}
        
        for key, value in headers.items():
            key_lower = key.lower()
            
            if key_lower in sensitive_headers:
                # Mask sensitive headers
                if key_lower == "authorization" and value.startswith("Bearer "):
                    filtered[key] = "Bearer ***"
                else:
                    filtered[key] = "***"
            else:
                filtered[key] = value
        
        return filtered


class RequestContextMiddleware(BaseHTTPMiddleware):
    """
    Middleware to add request context information.
    
    Adds request ID and other context to the request state
    that can be used throughout the request lifecycle.
    """
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        Add context information to request.
        """
        # Generate request ID if not already set
        if not hasattr(request.state, 'request_id'):
            request.state.request_id = str(uuid.uuid4())
        
        # Add timestamp
        request.state.start_time = time.time()
        
        # Add client information
        request.state.client_ip = self._get_client_ip(request)
        
        # Process request
        response = await call_next(request)
        
        return response
    
    def _get_client_ip(self, request: Request) -> str:
        """Extract client IP address from request."""
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip
        
        if request.client:
            return request.client.host
        
        return "unknown"


def get_request_id(request: Request) -> str:
    """
    Helper function to get request ID from request state.
    
    Args:
        request: FastAPI request object
    
    Returns:
        Request ID string, or "unknown" if not found
    """
    if hasattr(request.state, 'request_id'):
        return request.state.request_id
    return "unknown"


def get_client_ip(request: Request) -> str:
    """
    Helper function to get client IP from request state.
    
    Args:
        request: FastAPI request object
    
    Returns:
        Client IP string, or "unknown" if not found
    """
    if hasattr(request.state, 'client_ip'):
        return request.state.client_ip
    return "unknown"
