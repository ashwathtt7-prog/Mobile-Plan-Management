"""
Custom exception classes for the mobile plan management application.

This module defines custom exceptions for different types of errors
that can occur in the application.
"""

from typing import Any, Dict, Optional


class MobilePlanException(Exception):
    """Base exception class for mobile plan application."""
    
    def __init__(
        self,
        message: str,
        status_code: int = 500,
        detail: Optional[Dict[str, Any]] = None
    ):
        self.message = message
        self.status_code = status_code
        self.detail = detail or {}
        super().__init__(self.message)


class ValidationException(MobilePlanException):
    """Exception raised for validation errors."""
    
    def __init__(
        self,
        message: str = "Validation error",
        detail: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, status_code=422, detail=detail)


class AuthenticationException(MobilePlanException):
    """Exception raised for authentication errors."""
    
    def __init__(
        self,
        message: str = "Authentication failed",
        detail: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, status_code=401, detail=detail)


class AuthorizationException(MobilePlanException):
    """Exception raised for authorization errors."""
    
    def __init__(
        self,
        message: str = "Access denied",
        detail: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, status_code=403, detail=detail)


class NotFoundException(MobilePlanException):
    """Exception raised when a resource is not found."""
    
    def __init__(
        self,
        message: str = "Resource not found",
        detail: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, status_code=404, detail=detail)


class ConflictException(MobilePlanException):
    """Exception raised for resource conflicts."""
    
    def __init__(
        self,
        message: str = "Resource conflict",
        detail: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, status_code=409, detail=detail)


class DatabaseException(MobilePlanException):
    """Exception raised for database errors."""
    
    def __init__(
        self,
        message: str = "Database error",
        detail: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, status_code=500, detail=detail)


class ExternalServiceException(MobilePlanException):
    """Exception raised for external service errors."""
    
    def __init__(
        self,
        message: str = "External service error",
        detail: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, status_code=502, detail=detail)


class RateLimitException(MobilePlanException):
    """Exception raised when rate limit is exceeded."""
    
    def __init__(
        self,
        message: str = "Rate limit exceeded",
        detail: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, status_code=429, detail=detail)


# Authentication and Authorization specific exceptions
class InvalidCredentialsException(AuthenticationException):
    """Exception raised for invalid login credentials."""
    
    def __init__(
        self,
        message: str = "Invalid email or password",
        detail: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, detail)


class UserNotFoundException(NotFoundException):
    """Exception raised when user is not found."""
    
    def __init__(
        self,
        message: str = "User not found",
        detail: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, detail)


class UserAlreadyExistsException(ConflictException):
    """Exception raised when user already exists."""
    
    def __init__(
        self,
        message: str = "User with this email or mobile already exists",
        detail: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, detail)


class InvalidOTPException(ValidationException):
    """Exception raised for invalid OTP."""
    
    def __init__(
        self,
        message: str = "Invalid OTP code",
        detail: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, detail)


class ExpiredOTPException(ValidationException):
    """Exception raised for expired OTP."""
    
    def __init__(
        self,
        message: str = "OTP has expired. Please request a new one",
        detail: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, detail)


class InactiveUserException(AuthorizationException):
    """Exception raised when user account is inactive."""
    
    def __init__(
        self,
        message: str = "User account is deactivated",
        detail: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, detail)


class InvalidTokenException(AuthenticationException):
    """Exception raised for invalid or expired JWT tokens."""
    
    def __init__(
        self,
        message: str = "Invalid or expired token",
        detail: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, detail)


class PasswordTooWeakException(ValidationException):
    """Exception raised for weak passwords."""
    
    def __init__(
        self,
        message: str = "Password does not meet security requirements",
        detail: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, detail)


class EmailNotVerifiedException(AuthorizationException):
    """Exception raised when email is not verified."""
    
    def __init__(
        self,
        message: str = "Email address is not verified",
        detail: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, detail)


class MobileNotVerifiedException(AuthorizationException):
    """Exception raised when mobile number is not verified."""
    
    def __init__(
        self,
        message: str = "Mobile number is not verified",
        detail: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, detail)


class TooManyAttemptsException(RateLimitException):
    """Exception raised for too many failed attempts."""
    
    def __init__(
        self,
        message: str = "Too many failed attempts. Please try again later",
        detail: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, detail)


# Additional exceptions for authentication system
class TokenExpiredException(AuthenticationException):
    """Exception raised when JWT token has expired."""
    
    def __init__(
        self,
        message: str = "Token has expired",
        detail: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, detail)


class InsufficientPrivilegesException(AuthorizationException):
    """Exception raised when user lacks required privileges."""
    
    def __init__(
        self,
        message: str = "Insufficient privileges to perform this action",
        detail: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, detail)


class UserInactiveException(AuthorizationException):
    """Exception raised when user account is inactive."""
    
    def __init__(
        self,
        message: str = "User account is inactive",
        detail: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, detail)


class RateLimitExceededException(RateLimitException):
    """Exception raised when rate limit is exceeded."""
    
    def __init__(
        self,
        message: str = "Rate limit exceeded. Please try again later",
        detail: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, detail)


class EmailSendException(ExternalServiceException):
    """Exception raised when email sending fails."""
    
    def __init__(
        self,
        message: str = "Failed to send email",
        detail: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, detail)


class SMSSendException(ExternalServiceException):
    """Exception raised when SMS sending fails."""
    
    def __init__(
        self,
        message: str = "Failed to send SMS",
        detail: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, detail)
