"""
Pydantic schemas for request/response models.

This module provides comprehensive data validation and serialization
schemas for the mobile plan management API.
"""

# User schemas
from .user import (
    UserBase,
    UserCreate,
    UserUpdate,
    UserLogin,
    UserResponse,
    UserListResponse
)

# Profile schemas
from .profile import (
    UserProfileBase,
    UserProfileCreate,
    UserProfileUpdate,
    UserProfileResponse,
    NotificationPreferencesUpdate,
    AddressUpdate
)

# Authentication schemas
from .auth import (
    Token,
    TokenData,
    OTPRequest,
    OTPVerify,
    PasswordReset,
    ChangePassword,
    LoginResponse
)

# Payment schemas
from .payment import (
    PaymentMethodBase,
    PaymentMethodCreate,
    PaymentMethodUpdate,
    PaymentMethodResponse,
    PaymentMethodListResponse,
    SetDefaultPaymentMethod,
    PaymentMethodValidation
)

__all__ = [
    # User schemas
    "UserBase",
    "UserCreate", 
    "UserUpdate",
    "UserLogin",
    "UserResponse",
    "UserListResponse",
    
    # Profile schemas
    "UserProfileBase",
    "UserProfileCreate",
    "UserProfileUpdate", 
    "UserProfileResponse",
    "NotificationPreferencesUpdate",
    "AddressUpdate",
    
    # Authentication schemas
    "Token",
    "TokenData",
    "OTPRequest",
    "OTPVerify",
    "PasswordReset",
    "ChangePassword",
    "LoginResponse",
    
    # Payment schemas
    "PaymentMethodBase",
    "PaymentMethodCreate",
    "PaymentMethodUpdate",
    "PaymentMethodResponse",
    "PaymentMethodListResponse",
    "SetDefaultPaymentMethod",
    "PaymentMethodValidation"
]
