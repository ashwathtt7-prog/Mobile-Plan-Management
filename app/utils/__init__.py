"""
Utility functions and helpers for the mobile plan management application.

This package provides comprehensive utilities for:
- Security and authentication (password hashing, JWT tokens, OTP)
- Input validation and sanitization
- Email and SMS communication (mock implementations)
- FastAPI dependencies for authentication and authorization
- Custom exceptions for error handling
"""

# Security utilities
from .security import (
    get_password_hash,
    verify_password,
    create_access_token,
    decode_access_token,
    generate_otp,
    hash_otp,
    verify_otp_hash,
)

# Validation utilities
from .validators import (
    validate_email,
    validate_mobile,
    validate_password_strength,
    validate_pincode,
    sanitize_input,
    normalize_mobile,
    normalize_email,
)

# FastAPI dependencies
from .dependencies import (
    get_current_user,
    get_current_active_user,
    verify_admin,
    verify_admin_or_self,
    get_optional_user,
    oauth2_scheme,
    CurrentUser,
    CurrentActiveUser,
    AdminUser,
    OptionalUser,
    DatabaseSession,
)

# Communication utilities
from .email import (
    send_otp_email,
    send_welcome_email,
    send_password_reset_email,
    send_notification_email,
    generate_otp_email_template,
    generate_welcome_email_template,
)

from .sms import (
    send_otp_sms,
    send_notification_sms,
    send_welcome_sms,
    send_password_reset_sms,
    send_plan_alert_sms,
    send_usage_alert_sms,
    format_indian_mobile,
    validate_sms_content,
)

# Custom exceptions
from .exceptions import (
    MobilePlanException,
    ValidationException,
    AuthenticationException,
    AuthorizationException,
    NotFoundException,
    ConflictException,
    DatabaseException,
    ExternalServiceException,
    RateLimitException,
    InvalidCredentialsException,
    UserNotFoundException,
    UserAlreadyExistsException,
    InvalidOTPException,
    ExpiredOTPException,
    InactiveUserException,
    InvalidTokenException,
    PasswordTooWeakException,
    EmailNotVerifiedException,
    MobileNotVerifiedException,
    TooManyAttemptsException,
)

# Logging utilities (existing)
from .logging import *
from .exception_handlers import *


__all__ = [
    # Security
    "get_password_hash",
    "verify_password", 
    "create_access_token",
    "decode_access_token",
    "generate_otp",
    "hash_otp",
    "verify_otp_hash",
    
    # Validation
    "validate_email",
    "validate_mobile",
    "validate_password_strength",
    "validate_pincode",
    "sanitize_input",
    "normalize_mobile",
    "normalize_email",
    
    # Dependencies
    "get_current_user",
    "get_current_active_user",
    "verify_admin",
    "verify_admin_or_self",
    "get_optional_user",
    "oauth2_scheme",
    "CurrentUser",
    "CurrentActiveUser", 
    "AdminUser",
    "OptionalUser",
    "DatabaseSession",
    
    # Communication
    "send_otp_email",
    "send_welcome_email",
    "send_password_reset_email",
    "send_notification_email",
    "send_otp_sms",
    "send_notification_sms",
    "send_welcome_sms",
    "send_password_reset_sms",
    "send_plan_alert_sms",
    "send_usage_alert_sms",
    "format_indian_mobile",
    "validate_sms_content",
    
    # Exceptions
    "MobilePlanException",
    "ValidationException",
    "AuthenticationException", 
    "AuthorizationException",
    "NotFoundException",
    "ConflictException",
    "DatabaseException",
    "ExternalServiceException",
    "RateLimitException",
    "InvalidCredentialsException",
    "UserNotFoundException",
    "UserAlreadyExistsException",
    "InvalidOTPException",
    "ExpiredOTPException", 
    "InactiveUserException",
    "InvalidTokenException",
    "PasswordTooWeakException",
    "EmailNotVerifiedException",
    "MobileNotVerifiedException",
    "TooManyAttemptsException",
]
