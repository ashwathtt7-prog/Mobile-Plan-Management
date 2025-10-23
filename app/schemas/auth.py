"""
Authentication Pydantic schemas.

This module contains schemas for authentication operations including
JWT tokens, OTP verification, and password reset functionality.
"""

import re
from typing import Optional, Literal
from uuid import UUID
from pydantic import BaseModel, Field, field_validator
from pydantic import ConfigDict


class Token(BaseModel):
    """
    Schema for JWT access token response.
    
    Contains token information returned after successful authentication.
    """
    access_token: str = Field(
        ...,
        description="JWT access token",
        examples=["eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."]
    )
    token_type: str = Field(
        "bearer",
        description="Token type (always 'bearer' for JWT)",
        examples=["bearer"]
    )
    expires_in: int = Field(
        ...,
        description="Token expiration time in seconds",
        examples=[3600]
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiaWF0IjoxNTE2MjM5MDIyfQ.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c",
                "token_type": "bearer",
                "expires_in": 3600
            }
        }
    )


class TokenData(BaseModel):
    """
    Schema for JWT token payload data.
    
    Contains the decoded token information used for authentication.
    """
    user_id: Optional[UUID] = Field(
        None,
        description="User ID from the token",
        examples=["123e4567-e89b-12d3-a456-426614174000"]
    )
    email: Optional[str] = Field(
        None,
        description="User email from the token",
        examples=["user@example.com"]
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "user_id": "123e4567-e89b-12d3-a456-426614174000",
                "email": "user@example.com"
            }
        }
    )


class OTPRequest(BaseModel):
    """
    Schema for requesting OTP generation.
    
    Used for various OTP operations like registration, login, and password reset.
    """
    email_or_mobile: str = Field(
        ...,
        description="User's email or mobile number",
        examples=["user@example.com", "+919876543210"]
    )
    otp_type: Literal['registration', 'login', 'password_reset', 'email_verification', 'mobile_verification'] = Field(
        ...,
        description="Type of OTP being requested",
        examples=["registration"]
    )

    @field_validator("email_or_mobile")
    @classmethod
    def validate_email_or_mobile(cls, v: str) -> str:
        """
        Validate that the input is either a valid email or mobile number.
        """
        v = v.strip()
        
        # Check if it's an email (contains @ symbol)
        if "@" in v:
            # Basic email validation
            if not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', v):
                raise ValueError("Invalid email format")
            return v
        
        # Check if it's a mobile number
        cleaned = re.sub(r'[^\d+]', '', v)
        patterns = [
            r'^\+91[6-9]\d{9}$',  # +91 followed by 10 digits starting with 6-9
            r'^91[6-9]\d{9}$',    # 91 followed by 10 digits starting with 6-9
            r'^[6-9]\d{9}$'       # 10 digits starting with 6-9
        ]
        
        if not any(re.match(pattern, cleaned) for pattern in patterns):
            raise ValueError("Must be a valid email address or Indian mobile number")
        
        return cleaned

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email_or_mobile": "user@example.com",
                "otp_type": "registration"
            }
        }
    )


class OTPVerify(BaseModel):
    """
    Schema for OTP verification.
    
    Used to verify OTP codes for various authentication operations.
    """
    email_or_mobile: str = Field(
        ...,
        description="User's email or mobile number",
        examples=["user@example.com", "+919876543210"]
    )
    otp_code: str = Field(
        ...,
        min_length=6,
        max_length=6,
        description="6-digit OTP code",
        examples=["123456"]
    )
    otp_type: str = Field(
        ...,
        description="Type of OTP being verified",
        examples=["registration", "login", "password_reset"]
    )

    @field_validator("otp_code")
    @classmethod
    def validate_otp_code(cls, v: str) -> str:
        """
        Validate OTP code format.
        
        Must be exactly 6 digits.
        """
        # Remove any spaces or special characters
        cleaned = re.sub(r'[^\d]', '', v)
        
        if not re.match(r'^\d{6}$', cleaned):
            raise ValueError("OTP code must be exactly 6 digits")
        
        return cleaned

    @field_validator("email_or_mobile")
    @classmethod
    def validate_email_or_mobile(cls, v: str) -> str:
        """Validate email or mobile format."""
        v = v.strip()
        
        # Check if it's an email
        if "@" in v:
            if not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', v):
                raise ValueError("Invalid email format")
            return v
        
        # Check if it's a mobile number
        cleaned = re.sub(r'[^\d+]', '', v)
        patterns = [
            r'^\+91[6-9]\d{9}$',
            r'^91[6-9]\d{9}$',
            r'^[6-9]\d{9}$'
        ]
        
        if not any(re.match(pattern, cleaned) for pattern in patterns):
            raise ValueError("Must be a valid email address or Indian mobile number")
        
        return cleaned

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email_or_mobile": "user@example.com",
                "otp_code": "123456",
                "otp_type": "registration"
            }
        }
    )


class PasswordReset(BaseModel):
    """
    Schema for password reset using OTP.
    
    Allows users to reset their password after OTP verification.
    """
    email_or_mobile: str = Field(
        ...,
        description="User's email or mobile number",
        examples=["user@example.com", "+919876543210"]
    )
    otp_code: str = Field(
        ...,
        min_length=6,
        max_length=6,
        description="6-digit OTP code",
        examples=["123456"]
    )
    new_password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="New password (min 8 chars, must contain uppercase, lowercase, digit, special char)",
        examples=["NewSecurePass123!"]
    )
    confirm_password: str = Field(
        ...,
        description="Password confirmation (must match new_password)",
        examples=["NewSecurePass123!"]
    )

    @field_validator("otp_code")
    @classmethod
    def validate_otp_code(cls, v: str) -> str:
        """Validate OTP code format."""
        cleaned = re.sub(r'[^\d]', '', v)
        
        if not re.match(r'^\d{6}$', cleaned):
            raise ValueError("OTP code must be exactly 6 digits")
        
        return cleaned

    @field_validator("email_or_mobile")
    @classmethod
    def validate_email_or_mobile(cls, v: str) -> str:
        """Validate email or mobile format."""
        v = v.strip()
        
        if "@" in v:
            if not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', v):
                raise ValueError("Invalid email format")
            return v
        
        cleaned = re.sub(r'[^\d+]', '', v)
        patterns = [
            r'^\+91[6-9]\d{9}$',
            r'^91[6-9]\d{9}$',
            r'^[6-9]\d{9}$'
        ]
        
        if not any(re.match(pattern, cleaned) for pattern in patterns):
            raise ValueError("Must be a valid email address or Indian mobile number")
        
        return cleaned

    @field_validator("new_password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        """
        Validate password strength requirements.
        
        Password must contain:
        - At least 8 characters
        - At least one uppercase letter
        - At least one lowercase letter
        - At least one digit
        - At least one special character
        """
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters long")
        
        if not re.search(r'[A-Z]', v):
            raise ValueError("Password must contain at least one uppercase letter")
        
        if not re.search(r'[a-z]', v):
            raise ValueError("Password must contain at least one lowercase letter")
        
        if not re.search(r'\d', v):
            raise ValueError("Password must contain at least one digit")
        
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', v):
            raise ValueError("Password must contain at least one special character")
        
        return v

    @field_validator("confirm_password")
    @classmethod
    def validate_passwords_match(cls, v: str, info) -> str:
        """Validate that new_password and confirm_password match."""
        if 'new_password' in info.data and v != info.data['new_password']:
            raise ValueError("Passwords do not match")
        return v

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email_or_mobile": "user@example.com",
                "otp_code": "123456",
                "new_password": "NewSecurePass123!",
                "confirm_password": "NewSecurePass123!"
            }
        }
    )


class ChangePassword(BaseModel):
    """
    Schema for changing password with current password verification.
    
    Allows authenticated users to change their password.
    """
    current_password: str = Field(
        ...,
        description="User's current password",
        examples=["CurrentPass123!"]
    )
    new_password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="New password (min 8 chars, must contain uppercase, lowercase, digit, special char)",
        examples=["NewSecurePass123!"]
    )
    confirm_password: str = Field(
        ...,
        description="Password confirmation (must match new_password)",
        examples=["NewSecurePass123!"]
    )

    @field_validator("new_password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        """Validate password strength requirements."""
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters long")
        
        if not re.search(r'[A-Z]', v):
            raise ValueError("Password must contain at least one uppercase letter")
        
        if not re.search(r'[a-z]', v):
            raise ValueError("Password must contain at least one lowercase letter")
        
        if not re.search(r'\d', v):
            raise ValueError("Password must contain at least one digit")
        
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', v):
            raise ValueError("Password must contain at least one special character")
        
        return v

    @field_validator("confirm_password")
    @classmethod
    def validate_passwords_match(cls, v: str, info) -> str:
        """Validate that new_password and confirm_password match."""
        if 'new_password' in info.data and v != info.data['new_password']:
            raise ValueError("Passwords do not match")
        return v

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "current_password": "CurrentPass123!",
                "new_password": "NewSecurePass123!",
                "confirm_password": "NewSecurePass123!"
            }
        }
    )


class LoginResponse(BaseModel):
    """
    Schema for login response with token and user information.
    """
    access_token: str = Field(
        ...,
        description="JWT access token"
    )
    token_type: str = Field(
        "bearer",
        description="Token type"
    )
    expires_in: int = Field(
        ...,
        description="Token expiration in seconds"
    )
    user: dict = Field(
        ...,
        description="User information"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "token_type": "bearer",
                "expires_in": 3600,
                "user": {
                    "id": "123e4567-e89b-12d3-a456-426614174000",
                    "email": "user@example.com",
                    "mobile": "+919876543210",
                    "full_name": "John Doe",
                    "is_active": True,
                    "is_verified": True
                }
            }
        }
    )
