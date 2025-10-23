"""
User authentication and profile Pydantic schemas.

This module contains all Pydantic schemas for user authentication,
registration, login, and basic user management operations.
"""

import re
from typing import Optional
from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, EmailStr, Field, field_validator
from pydantic import ConfigDict


class UserBase(BaseModel):
    """
    Base user schema with common fields.
    
    Contains the core user information that's shared across
    different user operations.
    """
    email: EmailStr = Field(
        ...,
        description="User's email address",
        examples=["user@example.com"]
    )
    mobile: str = Field(
        ...,
        min_length=10,
        max_length=15,
        description="User's mobile number (10-15 digits)",
        examples=["+919876543210", "9876543210"]
    )
    full_name: str = Field(
        ...,
        min_length=2,
        max_length=255,
        description="User's full name",
        examples=["John Doe", "Priya Sharma"]
    )

    @field_validator("mobile")
    @classmethod
    def validate_mobile(cls, v: str) -> str:
        """
        Validate mobile number format.
        
        Accepts Indian mobile numbers with or without country code.
        """
        # Remove any spaces, hyphens, or other non-digit characters
        cleaned = re.sub(r'[^\d+]', '', v)
        
        # Check for valid Indian mobile number patterns
        patterns = [
            r'^\+91[6-9]\d{9}$',  # +91 followed by 10 digits starting with 6-9
            r'^91[6-9]\d{9}$',    # 91 followed by 10 digits starting with 6-9
            r'^[6-9]\d{9}$'       # 10 digits starting with 6-9
        ]
        
        if not any(re.match(pattern, cleaned) for pattern in patterns):
            raise ValueError(
                "Mobile number must be a valid Indian mobile number "
                "(10 digits starting with 6-9, optionally prefixed with +91 or 91)"
            )
        
        return cleaned

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, v: str) -> str:
        """Validate full name contains only letters, spaces, and common punctuation."""
        if not re.match(r'^[a-zA-Z\s\.\-\']+$', v.strip()):
            raise ValueError(
                "Full name can only contain letters, spaces, periods, hyphens, and apostrophes"
            )
        return v.strip()


class UserCreate(UserBase):
    """
    Schema for user registration.
    
    Extends UserBase with password fields and validation
    for creating new user accounts.
    """
    password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="User's password (min 8 chars, must contain uppercase, lowercase, digit, special char)",
        examples=["SecurePass123!"]
    )
    confirm_password: str = Field(
        ...,
        description="Password confirmation (must match password)",
        examples=["SecurePass123!"]
    )

    @field_validator("password")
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
        """Validate that password and confirm_password match."""
        if 'password' in info.data and v != info.data['password']:
            raise ValueError("Passwords do not match")
        return v

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "user@example.com",
                "mobile": "+919876543210",
                "full_name": "John Doe",
                "password": "SecurePass123!",
                "confirm_password": "SecurePass123!"
            }
        }
    )


class UserUpdate(BaseModel):
    """
    Schema for updating user information.
    
    All fields are optional to allow partial updates.
    """
    full_name: Optional[str] = Field(
        None,
        min_length=2,
        max_length=255,
        description="Updated full name",
        examples=["John Smith"]
    )
    email: Optional[EmailStr] = Field(
        None,
        description="Updated email address",
        examples=["newemail@example.com"]
    )
    mobile: Optional[str] = Field(
        None,
        min_length=10,
        max_length=15,
        description="Updated mobile number",
        examples=["+919876543210"]
    )

    @field_validator("mobile")
    @classmethod
    def validate_mobile(cls, v: Optional[str]) -> Optional[str]:
        """Validate mobile number format if provided."""
        if v is None:
            return v
        
        # Use the same validation as UserBase
        cleaned = re.sub(r'[^\d+]', '', v)
        patterns = [
            r'^\+91[6-9]\d{9}$',
            r'^91[6-9]\d{9}$',
            r'^[6-9]\d{9}$'
        ]
        
        if not any(re.match(pattern, cleaned) for pattern in patterns):
            raise ValueError(
                "Mobile number must be a valid Indian mobile number"
            )
        
        return cleaned

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, v: Optional[str]) -> Optional[str]:
        """Validate full name if provided."""
        if v is None:
            return v
        
        if not re.match(r'^[a-zA-Z\s\.\-\']+$', v.strip()):
            raise ValueError(
                "Full name can only contain letters, spaces, periods, hyphens, and apostrophes"
            )
        return v.strip()

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "full_name": "John Smith",
                "email": "newemail@example.com",
                "mobile": "+919876543210"
            }
        }
    )


class UserLogin(BaseModel):
    """
    Schema for user login credentials.
    
    Accepts either email or mobile number as login identifier.
    """
    email_or_mobile: str = Field(
        ...,
        description="User's email or mobile number",
        examples=["user@example.com", "+919876543210"]
    )
    password: str = Field(
        ...,
        description="User's password",
        examples=["SecurePass123!"]
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email_or_mobile": "user@example.com",
                "password": "SecurePass123!"
            }
        }
    )


class UserResponse(UserBase):
    """
    Schema for user data in API responses.
    
    Contains all user information returned to clients,
    excluding sensitive data like passwords.
    """
    id: UUID = Field(
        ...,
        description="User's unique identifier",
        examples=["123e4567-e89b-12d3-a456-426614174000"]
    )
    is_active: bool = Field(
        ...,
        description="Whether the user account is active",
        examples=[True]
    )
    is_verified: bool = Field(
        ...,
        description="Whether the user has verified their account",
        examples=[True]
    )
    created_at: datetime = Field(
        ...,
        description="When the user account was created",
        examples=["2023-01-01T12:00:00Z"]
    )
    last_login: Optional[datetime] = Field(
        None,
        description="When the user last logged in",
        examples=["2023-01-01T12:00:00Z"]
    )

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "123e4567-e89b-12d3-a456-426614174000",
                "email": "user@example.com",
                "mobile": "+919876543210",
                "full_name": "John Doe",
                "is_active": True,
                "is_verified": True,
                "created_at": "2023-01-01T12:00:00Z",
                "last_login": "2023-01-01T12:00:00Z"
            }
        }
    )


class UserListResponse(BaseModel):
    """
    Schema for paginated user list responses.
    """
    users: list[UserResponse] = Field(
        ...,
        description="List of users"
    )
    total: int = Field(
        ...,
        description="Total number of users",
        examples=[100]
    )
    page: int = Field(
        ...,
        description="Current page number",
        examples=[1]
    )
    size: int = Field(
        ...,
        description="Number of items per page",
        examples=[10]
    )
    pages: int = Field(
        ...,
        description="Total number of pages",
        examples=[10]
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "users": [
                    {
                        "id": "123e4567-e89b-12d3-a456-426614174000",
                        "email": "user@example.com",
                        "mobile": "+919876543210",
                        "full_name": "John Doe",
                        "is_active": True,
                        "is_verified": True,
                        "created_at": "2023-01-01T12:00:00Z",
                        "last_login": "2023-01-01T12:00:00Z"
                    }
                ],
                "total": 100,
                "page": 1,
                "size": 10,
                "pages": 10
            }
        }
    )
