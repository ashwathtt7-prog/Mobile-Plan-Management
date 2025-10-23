"""
User profile Pydantic schemas.

This module contains schemas for user profile management,
including address information and notification preferences.
"""

import re
from typing import Optional, Dict, Any
from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, Field, field_validator
from pydantic import ConfigDict


class UserProfileBase(BaseModel):
    """
    Base user profile schema with common fields.
    
    Contains address and preference information that's shared
    across different profile operations.
    """
    address: Optional[str] = Field(
        None,
        max_length=500,
        description="User's street address",
        examples=["123 Main Street, Apartment 4B"]
    )
    city: Optional[str] = Field(
        None,
        max_length=100,
        description="User's city",
        examples=["Mumbai", "Delhi", "Bangalore"]
    )
    state: Optional[str] = Field(
        None,
        max_length=100,
        description="User's state",
        examples=["Maharashtra", "Delhi", "Karnataka"]
    )
    pincode: Optional[str] = Field(
        None,
        min_length=6,
        max_length=6,
        description="User's postal code (6 digits)",
        examples=["400001", "110001", "560001"]
    )
    preferred_language: Optional[str] = Field(
        "en",
        max_length=10,
        description="User's preferred language code",
        examples=["en", "hi", "mr", "ta", "te"]
    )

    @field_validator("pincode")
    @classmethod
    def validate_pincode(cls, v: Optional[str]) -> Optional[str]:
        """
        Validate Indian postal code format.
        
        Must be exactly 6 digits.
        """
        if v is None:
            return v
        
        # Remove any spaces or special characters
        cleaned = re.sub(r'[^\d]', '', v)
        
        if not re.match(r'^\d{6}$', cleaned):
            raise ValueError("Pincode must be exactly 6 digits")
        
        return cleaned

    @field_validator("city", "state")
    @classmethod
    def validate_text_fields(cls, v: Optional[str]) -> Optional[str]:
        """Validate text fields contain only letters, spaces, and common punctuation."""
        if v is None:
            return v
        
        if not re.match(r'^[a-zA-Z\s\.\-\']+$', v.strip()):
            raise ValueError(
                "Field can only contain letters, spaces, periods, hyphens, and apostrophes"
            )
        return v.strip()

    @field_validator("preferred_language")
    @classmethod
    def validate_language_code(cls, v: Optional[str]) -> Optional[str]:
        """Validate language code format."""
        if v is None:
            return "en"  # Default to English
        
        # List of common Indian language codes
        valid_languages = {
            "en", "hi", "mr", "ta", "te", "kn", "gu", "bn", "pa", "or", "as", "ml"
        }
        
        if v.lower() not in valid_languages:
            raise ValueError(
                f"Language code must be one of: {', '.join(sorted(valid_languages))}"
            )
        
        return v.lower()


class UserProfileCreate(UserProfileBase):
    """
    Schema for creating user profiles.
    
    Includes user_id to link the profile to a user account.
    """
    user_id: UUID = Field(
        ...,
        description="ID of the user this profile belongs to",
        examples=["123e4567-e89b-12d3-a456-426614174000"]
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "user_id": "123e4567-e89b-12d3-a456-426614174000",
                "address": "123 Main Street, Apartment 4B",
                "city": "Mumbai",
                "state": "Maharashtra",
                "pincode": "400001",
                "preferred_language": "en"
            }
        }
    )


class UserProfileUpdate(UserProfileBase):
    """
    Schema for updating user profiles.
    
    All fields are optional to allow partial updates.
    Includes notification preferences management.
    """
    notification_preferences: Optional[Dict[str, Any]] = Field(
        None,
        description="User's notification preferences",
        examples=[{
            "email_notifications": True,
            "sms_notifications": True,
            "push_notifications": True,
            "marketing_emails": False,
            "account_updates": True,
            "billing_alerts": True,
            "data_usage_alerts": True,
            "plan_expiry_alerts": True
        }]
    )

    @field_validator("notification_preferences")
    @classmethod
    def validate_notification_preferences(cls, v: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """
        Validate notification preferences structure.
        
        Ensures all required preference keys are boolean values.
        """
        if v is None:
            return v
        
        required_keys = {
            "email_notifications",
            "sms_notifications", 
            "push_notifications",
            "marketing_emails",
            "account_updates",
            "billing_alerts",
            "data_usage_alerts",
            "plan_expiry_alerts"
        }
        
        # Check if all required keys are present
        missing_keys = required_keys - set(v.keys())
        if missing_keys:
            raise ValueError(f"Missing required notification preference keys: {missing_keys}")
        
        # Check if all values are boolean
        for key, value in v.items():
            if key in required_keys and not isinstance(value, bool):
                raise ValueError(f"Notification preference '{key}' must be a boolean value")
        
        return v

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "address": "456 New Street, Floor 2",
                "city": "Delhi",
                "state": "Delhi",
                "pincode": "110001",
                "preferred_language": "hi",
                "notification_preferences": {
                    "email_notifications": True,
                    "sms_notifications": True,
                    "push_notifications": True,
                    "marketing_emails": False,
                    "account_updates": True,
                    "billing_alerts": True,
                    "data_usage_alerts": True,
                    "plan_expiry_alerts": True
                }
            }
        }
    )


class UserProfileResponse(UserProfileBase):
    """
    Schema for user profile data in API responses.
    
    Contains all profile information returned to clients.
    """
    id: UUID = Field(
        ...,
        description="Profile's unique identifier",
        examples=["123e4567-e89b-12d3-a456-426614174000"]
    )
    user_id: UUID = Field(
        ...,
        description="ID of the user this profile belongs to",
        examples=["123e4567-e89b-12d3-a456-426614174000"]
    )
    notification_preferences: Dict[str, Any] = Field(
        ...,
        description="User's notification preferences",
        examples=[{
            "email_notifications": True,
            "sms_notifications": True,
            "push_notifications": True,
            "marketing_emails": False,
            "account_updates": True,
            "billing_alerts": True,
            "data_usage_alerts": True,
            "plan_expiry_alerts": True
        }]
    )
    created_at: datetime = Field(
        ...,
        description="When the profile was created",
        examples=["2023-01-01T12:00:00Z"]
    )
    updated_at: datetime = Field(
        ...,
        description="When the profile was last updated",
        examples=["2023-01-01T12:00:00Z"]
    )

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "123e4567-e89b-12d3-a456-426614174000",
                "user_id": "123e4567-e89b-12d3-a456-426614174000",
                "address": "123 Main Street, Apartment 4B",
                "city": "Mumbai",
                "state": "Maharashtra",
                "pincode": "400001",
                "preferred_language": "en",
                "notification_preferences": {
                    "email_notifications": True,
                    "sms_notifications": True,
                    "push_notifications": True,
                    "marketing_emails": False,
                    "account_updates": True,
                    "billing_alerts": True,
                    "data_usage_alerts": True,
                    "plan_expiry_alerts": True
                },
                "created_at": "2023-01-01T12:00:00Z",
                "updated_at": "2023-01-01T12:00:00Z"
            }
        }
    )


class NotificationPreferencesUpdate(BaseModel):
    """
    Schema for updating only notification preferences.
    
    Allows users to update just their notification settings
    without affecting other profile data.
    """
    email_notifications: Optional[bool] = Field(
        None,
        description="Enable/disable email notifications"
    )
    sms_notifications: Optional[bool] = Field(
        None,
        description="Enable/disable SMS notifications"
    )
    push_notifications: Optional[bool] = Field(
        None,
        description="Enable/disable push notifications"
    )
    marketing_emails: Optional[bool] = Field(
        None,
        description="Enable/disable marketing emails"
    )
    account_updates: Optional[bool] = Field(
        None,
        description="Enable/disable account update notifications"
    )
    billing_alerts: Optional[bool] = Field(
        None,
        description="Enable/disable billing alerts"
    )
    data_usage_alerts: Optional[bool] = Field(
        None,
        description="Enable/disable data usage alerts"
    )
    plan_expiry_alerts: Optional[bool] = Field(
        None,
        description="Enable/disable plan expiry alerts"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email_notifications": True,
                "sms_notifications": False,
                "push_notifications": True,
                "marketing_emails": False
            }
        }
    )


class AddressUpdate(BaseModel):
    """
    Schema for updating only address information.
    
    Allows users to update just their address details
    without affecting other profile data.
    """
    address: Optional[str] = Field(
        None,
        max_length=500,
        description="Updated street address"
    )
    city: Optional[str] = Field(
        None,
        max_length=100,
        description="Updated city"
    )
    state: Optional[str] = Field(
        None,
        max_length=100,
        description="Updated state"
    )
    pincode: Optional[str] = Field(
        None,
        min_length=6,
        max_length=6,
        description="Updated postal code"
    )

    @field_validator("pincode")
    @classmethod
    def validate_pincode(cls, v: Optional[str]) -> Optional[str]:
        """Validate postal code format if provided."""
        if v is None:
            return v
        
        cleaned = re.sub(r'[^\d]', '', v)
        if not re.match(r'^\d{6}$', cleaned):
            raise ValueError("Pincode must be exactly 6 digits")
        
        return cleaned

    @field_validator("city", "state")
    @classmethod
    def validate_text_fields(cls, v: Optional[str]) -> Optional[str]:
        """Validate text fields if provided."""
        if v is None:
            return v
        
        if not re.match(r'^[a-zA-Z\s\.\-\']+$', v.strip()):
            raise ValueError(
                "Field can only contain letters, spaces, periods, hyphens, and apostrophes"
            )
        return v.strip()

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "address": "456 New Address, Building C",
                "city": "Pune",
                "state": "Maharashtra",
                "pincode": "411001"
            }
        }
    )
