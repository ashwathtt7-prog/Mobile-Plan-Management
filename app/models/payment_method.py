"""
Payment method model for user payment information.

This module contains the PaymentMethod model for storing user's
payment methods including credit cards, UPI, wallets, etc.
"""

import uuid
import enum
from datetime import datetime, timezone
from typing import Optional, Dict, Any
from sqlalchemy import (
    Column, String, UUID, ForeignKey, DateTime, Boolean,
    Enum as SQLEnum, Index, func
)
from sqlalchemy.orm import relationship

from database import Base


class PaymentType(enum.Enum):
    """Payment method type enumeration."""
    CREDIT_CARD = "credit_card"
    DEBIT_CARD = "debit_card"
    UPI = "upi"
    WALLET = "wallet"
    NET_BANKING = "net_banking"


class PaymentMethod(Base):
    """
    Payment method model for user payment information.
    
    This model stores user's payment methods with appropriate security
    considerations for sensitive financial data.
    """
    
    __tablename__ = "payment_methods"
    
    # Primary key
    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True,
        doc="Unique payment method identifier"
    )
    
    # Foreign key to User
    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        doc="Reference to the user"
    )
    
    # Payment method details
    payment_type = Column(
        SQLEnum(PaymentType),
        nullable=False,
        doc="Type of payment method"
    )
    
    provider_name = Column(
        String(100),
        nullable=False,
        doc="Payment provider name (e.g., Visa, MasterCard, PayTM, etc.)"
    )
    
    # Card information (for credit/debit cards)
    last_four_digits = Column(
        String(4),
        nullable=True,
        doc="Last four digits of card number (for cards only)"
    )
    
    # UPI information
    upi_id = Column(
        String(100),
        nullable=True,
        doc="UPI ID for UPI payments"
    )
    
    # Status fields
    is_default = Column(
        Boolean,
        default=False,
        nullable=False,
        doc="Whether this is the default payment method"
    )
    
    is_active = Column(
        Boolean,
        default=True,
        nullable=False,
        doc="Whether the payment method is active"
    )
    
    # Timestamps
    created_at = Column(
        DateTime(timezone=True),
        default=func.now(),
        nullable=False,
        doc="Payment method creation timestamp"
    )
    
    updated_at = Column(
        DateTime(timezone=True),
        default=func.now(),
        onupdate=func.now(),
        nullable=False,
        doc="Payment method last update timestamp"
    )
    
    # Relationships
    user = relationship(
        "User",
        back_populates="payment_methods",
        doc="User associated with this payment method"
    )
    
    # Indexes
    __table_args__ = (
        Index("idx_payment_methods_user_id", "user_id"),
        Index("idx_payment_methods_user_default", "user_id", "is_default"),
        Index("idx_payment_methods_user_active", "user_id", "is_active"),
        Index("idx_payment_methods_type", "payment_type"),
    )
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert payment method object to dictionary for API responses.
        
        Returns:
            Dict[str, Any]: Payment method data dictionary
        """
        return {
            "id": str(self.id),
            "user_id": str(self.user_id),
            "payment_type": self.payment_type.value,
            "provider_name": self.provider_name,
            "last_four_digits": self.last_four_digits,
            "upi_id": self.upi_id,
            "is_default": self.is_default,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
    
    def set_as_default(self) -> None:
        """Mark this payment method as the default."""
        self.is_default = True
        self.updated_at = datetime.now(timezone.utc)
    
    def unset_as_default(self) -> None:
        """Remove default status from this payment method."""
        self.is_default = False
        self.updated_at = datetime.now(timezone.utc)
    
    def deactivate(self) -> None:
        """Deactivate this payment method."""
        self.is_active = False
        self.is_default = False  # Remove default status when deactivating
        self.updated_at = datetime.now(timezone.utc)
    
    def activate(self) -> None:
        """Activate this payment method."""
        self.is_active = True
        self.updated_at = datetime.now(timezone.utc)
    
    @property
    def display_name(self) -> str:
        """
        Get a user-friendly display name for the payment method.
        
        Returns:
            str: Display name for the payment method
        """
        if self.payment_type in [PaymentType.CREDIT_CARD, PaymentType.DEBIT_CARD]:
            card_type = "Credit Card" if self.payment_type == PaymentType.CREDIT_CARD else "Debit Card"
            if self.last_four_digits:
                return f"{self.provider_name} {card_type} ****{self.last_four_digits}"
            return f"{self.provider_name} {card_type}"
        
        elif self.payment_type == PaymentType.UPI:
            if self.upi_id:
                # Mask UPI ID for privacy
                masked_upi = self.upi_id[:3] + "***@" + self.upi_id.split("@")[-1]
                return f"UPI - {masked_upi}"
            return f"UPI - {self.provider_name}"
        
        elif self.payment_type == PaymentType.WALLET:
            return f"{self.provider_name} Wallet"
        
        elif self.payment_type == PaymentType.NET_BANKING:
            return f"{self.provider_name} Net Banking"
        
        return f"{self.provider_name} - {self.payment_type.value.replace('_', ' ').title()}"
    
    @property
    def is_card(self) -> bool:
        """
        Check if payment method is a card.
        
        Returns:
            bool: True if payment method is credit or debit card
        """
        return self.payment_type in [PaymentType.CREDIT_CARD, PaymentType.DEBIT_CARD]
    
    def validate_payment_method(self) -> bool:
        """
        Validate payment method data.
        
        Returns:
            bool: True if payment method data is valid
        """
        if self.is_card:
            # Cards must have last_four_digits
            return self.last_four_digits is not None and len(self.last_four_digits) == 4
        
        elif self.payment_type == PaymentType.UPI:
            # UPI must have upi_id
            return self.upi_id is not None and "@" in self.upi_id
        
        # Other payment types are valid if they have a provider name
        return self.provider_name is not None and len(self.provider_name.strip()) > 0
    
    def __repr__(self) -> str:
        """String representation of PaymentMethod object."""
        return (
            f"<PaymentMethod(id={self.id}, user_id={self.user_id}, "
            f"type='{self.payment_type.value}', provider='{self.provider_name}')>"
        )
    
    def __str__(self) -> str:
        """Human readable string representation."""
        default_text = " (Default)" if self.is_default else ""
        active_text = "" if self.is_active else " (Inactive)"
        return f"{self.display_name}{default_text}{active_text}"
