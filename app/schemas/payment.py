"""
Payment method Pydantic schemas.

This module contains schemas for payment method management
including card, UPI, wallet, and net banking options.
"""

import re
from typing import Optional, Literal
from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, Field, field_validator
from pydantic import ConfigDict


class PaymentMethodBase(BaseModel):
    """
    Base payment method schema with common fields.
    
    Contains the core payment method information that's shared
    across different payment operations.
    """
    payment_type: Literal['credit_card', 'debit_card', 'upi', 'wallet', 'net_banking'] = Field(
        ...,
        description="Type of payment method",
        examples=["credit_card", "upi", "wallet"]
    )
    provider_name: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Payment provider name",
        examples=["Visa", "Mastercard", "PhonePe", "GooglePay", "Paytm", "HDFC Bank"]
    )
    last_four_digits: Optional[str] = Field(
        None,
        min_length=4,
        max_length=4,
        description="Last four digits of card number (for cards only)",
        examples=["1234", "5678"]
    )
    upi_id: Optional[str] = Field(
        None,
        max_length=100,
        description="UPI ID (for UPI payments only)",
        examples=["user@paytm", "9876543210@phonepe", "user@okaxis"]
    )

    @field_validator("last_four_digits")
    @classmethod
    def validate_last_four_digits(cls, v: Optional[str]) -> Optional[str]:
        """
        Validate last four digits format.
        
        Must be exactly 4 digits if provided.
        """
        if v is None:
            return v
        
        # Remove any spaces or special characters
        cleaned = re.sub(r'[^\d]', '', v)
        
        if not re.match(r'^\d{4}$', cleaned):
            raise ValueError("Last four digits must be exactly 4 digits")
        
        return cleaned

    @field_validator("upi_id")
    @classmethod
    def validate_upi_id(cls, v: Optional[str]) -> Optional[str]:
        """
        Validate UPI ID format.
        
        Must be in format: identifier@provider
        """
        if v is None:
            return v
        
        v = v.strip().lower()
        
        # Basic UPI ID validation
        if not re.match(r'^[a-zA-Z0-9._-]+@[a-zA-Z0-9._-]+$', v):
            raise ValueError("UPI ID must be in format: identifier@provider")
        
        # Check for common UPI providers
        valid_providers = {
            'paytm', 'phonepe', 'googlepay', 'okaxis', 'okicici', 'okhdfcbank',
            'okhdfc', 'okicici', 'oksbi', 'ybl', 'ibl', 'axl', 'fbl', 'pnb'
        }
        
        provider = v.split('@')[1]
        if provider not in valid_providers:
            # Allow any provider but warn about common ones
            pass
        
        return v

    @field_validator("provider_name")
    @classmethod
    def validate_provider_name(cls, v: str) -> str:
        """Validate provider name format."""
        v = v.strip()
        
        if not re.match(r'^[a-zA-Z0-9\s._-]+$', v):
            raise ValueError(
                "Provider name can only contain letters, numbers, spaces, periods, hyphens, and underscores"
            )
        
        return v


class PaymentMethodCreate(PaymentMethodBase):
    """
    Schema for creating payment methods.
    
    Includes validation to ensure required fields are provided
    based on the payment type.
    """

    @field_validator("last_four_digits")
    @classmethod
    def validate_card_details(cls, v: Optional[str], info) -> Optional[str]:
        """
        Validate that card details are provided for card payment types.
        """
        payment_type = info.data.get('payment_type')
        
        if payment_type in ['credit_card', 'debit_card']:
            if v is None:
                raise ValueError(f"last_four_digits is required for {payment_type}")
            
            # Remove any spaces or special characters
            cleaned = re.sub(r'[^\d]', '', v)
            
            if not re.match(r'^\d{4}$', cleaned):
                raise ValueError("Last four digits must be exactly 4 digits")
            
            return cleaned
        
        # For non-card payment types, last_four_digits should be None
        if v is not None:
            raise ValueError(f"last_four_digits should not be provided for {payment_type}")
        
        return v

    @field_validator("upi_id")
    @classmethod
    def validate_upi_details(cls, v: Optional[str], info) -> Optional[str]:
        """
        Validate that UPI details are provided for UPI payment type.
        """
        payment_type = info.data.get('payment_type')
        
        if payment_type == 'upi':
            if v is None:
                raise ValueError("upi_id is required for UPI payment type")
            
            v = v.strip().lower()
            
            if not re.match(r'^[a-zA-Z0-9._-]+@[a-zA-Z0-9._-]+$', v):
                raise ValueError("UPI ID must be in format: identifier@provider")
            
            return v
        
        # For non-UPI payment types, upi_id should be None
        if v is not None:
            raise ValueError(f"upi_id should not be provided for {payment_type}")
        
        return v

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "payment_type": "credit_card",
                    "provider_name": "Visa",
                    "last_four_digits": "1234",
                    "upi_id": None
                },
                {
                    "payment_type": "upi",
                    "provider_name": "PhonePe",
                    "last_four_digits": None,
                    "upi_id": "user@phonepe"
                },
                {
                    "payment_type": "wallet",
                    "provider_name": "Paytm",
                    "last_four_digits": None,
                    "upi_id": None
                }
            ]
        }
    )


class PaymentMethodUpdate(BaseModel):
    """
    Schema for updating payment methods.
    
    Allows updating provider name and setting as default.
    Payment type and sensitive details cannot be updated.
    """
    provider_name: Optional[str] = Field(
        None,
        min_length=1,
        max_length=100,
        description="Updated provider name",
        examples=["Updated Bank Name"]
    )
    is_default: Optional[bool] = Field(
        None,
        description="Set as default payment method",
        examples=[True]
    )

    @field_validator("provider_name")
    @classmethod
    def validate_provider_name(cls, v: Optional[str]) -> Optional[str]:
        """Validate provider name format if provided."""
        if v is None:
            return v
        
        v = v.strip()
        
        if not re.match(r'^[a-zA-Z0-9\s._-]+$', v):
            raise ValueError(
                "Provider name can only contain letters, numbers, spaces, periods, hyphens, and underscores"
            )
        
        return v

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "provider_name": "Updated Bank Name",
                "is_default": True
            }
        }
    )


class PaymentMethodResponse(PaymentMethodBase):
    """
    Schema for payment method data in API responses.
    
    Contains all payment method information returned to clients,
    excluding sensitive payment details.
    """
    id: UUID = Field(
        ...,
        description="Payment method's unique identifier",
        examples=["123e4567-e89b-12d3-a456-426614174000"]
    )
    user_id: UUID = Field(
        ...,
        description="ID of the user this payment method belongs to",
        examples=["123e4567-e89b-12d3-a456-426614174000"]
    )
    is_default: bool = Field(
        ...,
        description="Whether this is the user's default payment method",
        examples=[True]
    )
    is_active: bool = Field(
        ...,
        description="Whether this payment method is active",
        examples=[True]
    )
    created_at: datetime = Field(
        ...,
        description="When the payment method was added",
        examples=["2023-01-01T12:00:00Z"]
    )
    
    # Computed field for display
    display_name: Optional[str] = Field(
        None,
        description="Human-readable display name for the payment method",
        examples=["Visa ****1234", "PhonePe (user@phonepe)", "Paytm Wallet"]
    )

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "id": "123e4567-e89b-12d3-a456-426614174000",
                    "user_id": "123e4567-e89b-12d3-a456-426614174000",
                    "payment_type": "credit_card",
                    "provider_name": "Visa",
                    "last_four_digits": "1234",
                    "upi_id": None,
                    "is_default": True,
                    "is_active": True,
                    "created_at": "2023-01-01T12:00:00Z",
                    "display_name": "Visa ****1234"
                },
                {
                    "id": "456e7890-e89b-12d3-a456-426614174001",
                    "user_id": "123e4567-e89b-12d3-a456-426614174000",
                    "payment_type": "upi",
                    "provider_name": "PhonePe",
                    "last_four_digits": None,
                    "upi_id": "user@phonepe",
                    "is_default": False,
                    "is_active": True,
                    "created_at": "2023-01-01T12:00:00Z",
                    "display_name": "PhonePe (user@phonepe)"
                }
            ]
        }
    )


class PaymentMethodListResponse(BaseModel):
    """
    Schema for paginated payment method list responses.
    """
    payment_methods: list[PaymentMethodResponse] = Field(
        ...,
        description="List of payment methods"
    )
    total: int = Field(
        ...,
        description="Total number of payment methods",
        examples=[5]
    )
    default_method_id: Optional[UUID] = Field(
        None,
        description="ID of the default payment method",
        examples=["123e4567-e89b-12d3-a456-426614174000"]
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "payment_methods": [
                    {
                        "id": "123e4567-e89b-12d3-a456-426614174000",
                        "user_id": "123e4567-e89b-12d3-a456-426614174000",
                        "payment_type": "credit_card",
                        "provider_name": "Visa",
                        "last_four_digits": "1234",
                        "upi_id": None,
                        "is_default": True,
                        "is_active": True,
                        "created_at": "2023-01-01T12:00:00Z",
                        "display_name": "Visa ****1234"
                    }
                ],
                "total": 5,
                "default_method_id": "123e4567-e89b-12d3-a456-426614174000"
            }
        }
    )


class SetDefaultPaymentMethod(BaseModel):
    """
    Schema for setting a payment method as default.
    """
    payment_method_id: UUID = Field(
        ...,
        description="ID of the payment method to set as default",
        examples=["123e4567-e89b-12d3-a456-426614174000"]
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "payment_method_id": "123e4567-e89b-12d3-a456-426614174000"
            }
        }
    )


class PaymentMethodValidation(BaseModel):
    """
    Schema for payment method validation results.
    
    Used to return validation status for payment methods.
    """
    is_valid: bool = Field(
        ...,
        description="Whether the payment method is valid",
        examples=[True]
    )
    validation_message: Optional[str] = Field(
        None,
        description="Validation message if method is invalid",
        examples=["Payment method validated successfully"]
    )
    can_process_payments: bool = Field(
        ...,
        description="Whether this method can process payments",
        examples=[True]
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "is_valid": True,
                "validation_message": "Payment method validated successfully",
                "can_process_payments": True
            }
        }
    )
