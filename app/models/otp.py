"""
OTP (One-Time Password) model for authentication and verification.

This module contains the OTP model for handling various types of
one-time passwords including registration, login, and password reset.
"""

import uuid
import enum
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Any
from sqlalchemy import (
    Column, String, UUID, ForeignKey, DateTime, Boolean,
    Enum as SQLEnum, Index, func
)
from sqlalchemy.orm import relationship

from database import Base


class OTPType(enum.Enum):
    """OTP type enumeration."""
    REGISTRATION = "registration"
    LOGIN = "login"
    PASSWORD_RESET = "password_reset"
    EMAIL_VERIFICATION = "email_verification"
    MOBILE_VERIFICATION = "mobile_verification"


class OTP(Base):
    """
    OTP model for one-time password functionality.
    
    This model stores OTP codes for various authentication and verification
    purposes including user registration, login, and password reset.
    """
    
    __tablename__ = "otps"
    
    # Primary key
    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True,
        doc="Unique OTP identifier"
    )
    
    # Foreign key to User (nullable for registration OTPs)
    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=True,
        doc="Reference to the user (null for registration)"
    )
    
    # Contact information
    email_or_mobile = Column(
        String(255),
        nullable=False,
        doc="Email address or mobile number for OTP delivery"
    )
    
    # OTP details
    otp_code = Column(
        String(6),
        nullable=False,
        doc="6-digit OTP code"
    )
    
    otp_type = Column(
        SQLEnum(OTPType),
        nullable=False,
        doc="Type of OTP (registration, login, password_reset, etc.)"
    )
    
    # Status
    is_used = Column(
        Boolean,
        default=False,
        nullable=False,
        doc="Whether the OTP has been used"
    )
    
    # Timestamps
    expires_at = Column(
        DateTime(timezone=True),
        nullable=False,
        doc="OTP expiration timestamp"
    )
    
    created_at = Column(
        DateTime(timezone=True),
        default=func.now(),
        nullable=False,
        doc="OTP creation timestamp"
    )
    
    # Relationships
    user = relationship(
        "User",
        back_populates="otps",
        doc="User associated with this OTP"
    )
    
    # Indexes
    __table_args__ = (
        Index("idx_otps_email_mobile_type_used", "email_or_mobile", "otp_type", "is_used"),
        Index("idx_otps_user_id", "user_id"),
        Index("idx_otps_expires_at", "expires_at"),
        Index("idx_otps_created_at", "created_at"),
        Index("idx_otps_code_type", "otp_code", "otp_type"),
    )
    
    def is_expired(self) -> bool:
        """
        Check if the OTP has expired.
        
        Returns:
            bool: True if OTP has expired, False otherwise
        """
        current_time = datetime.now(timezone.utc)
        # Ensure comparison with timezone-aware datetime
        if self.expires_at.tzinfo is None:
            expires_at_utc = self.expires_at.replace(tzinfo=timezone.utc)
        else:
            expires_at_utc = self.expires_at
        return current_time > expires_at_utc
    
    def verify(self, code: str) -> bool:
        """
        Verify the OTP code.
        
        Args:
            code: OTP code to verify
            
        Returns:
            bool: True if code is valid and not expired, False otherwise
        """
        if self.is_used:
            return False
        
        if self.is_expired():
            return False
        
        return self.otp_code == code
    
    def mark_as_used(self) -> None:
        """Mark the OTP as used."""
        self.is_used = True
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert OTP object to dictionary for API responses.
        
        Returns:
            Dict[str, Any]: OTP data dictionary (excluding sensitive fields)
        """
        return {
            "id": str(self.id),
            "user_id": str(self.user_id) if self.user_id else None,
            "email_or_mobile": self.email_or_mobile,
            "otp_type": self.otp_type.value,
            "is_used": self.is_used,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "is_expired": self.is_expired(),
        }
    
    @property
    def time_remaining(self) -> Optional[timedelta]:
        """
        Get remaining time before expiration.
        
        Returns:
            Optional[timedelta]: Time remaining or None if expired
        """
        if self.is_expired():
            return None
        
        return self.expires_at - datetime.now(timezone.utc)
    
    @property
    def time_remaining_seconds(self) -> int:
        """
        Get remaining time in seconds.
        
        Returns:
            int: Seconds remaining (0 if expired)
        """
        remaining = self.time_remaining
        return int(remaining.total_seconds()) if remaining else 0
    
    @classmethod
    def create_otp(
        cls,
        email_or_mobile: str,
        otp_type: OTPType,
        user_id: Optional[uuid.UUID] = None,
        validity_minutes: int = 10
    ) -> "OTP":
        """
        Create a new OTP instance.
        
        Args:
            email_or_mobile: Email or mobile number
            otp_type: Type of OTP
            user_id: User ID (optional for registration)
            validity_minutes: OTP validity in minutes
            
        Returns:
            OTP: New OTP instance
        """
        import random
        
        # Generate 6-digit OTP code
        otp_code = f"{random.randint(100000, 999999):06d}"
        
        # Calculate expiration time
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=validity_minutes)
        
        return cls(
            user_id=user_id,
            email_or_mobile=email_or_mobile,
            otp_code=otp_code,
            otp_type=otp_type,
            expires_at=expires_at
        )
    
    def regenerate_code(self, validity_minutes: int = 10) -> str:
        """
        Regenerate OTP code with new expiration.
        
        Args:
            validity_minutes: New validity in minutes
            
        Returns:
            str: New OTP code
        """
        import random
        
        # Generate new 6-digit code
        self.otp_code = f"{random.randint(100000, 999999):06d}"
        
        # Reset status
        self.is_used = False
        
        # Update expiration
        self.expires_at = datetime.now(timezone.utc) + timedelta(minutes=validity_minutes)
        
        return self.otp_code
    
    def __repr__(self) -> str:
        """String representation of OTP object."""
        return (
            f"<OTP(id={self.id}, email_or_mobile='{self.email_or_mobile}', "
            f"type='{self.otp_type.value}', is_used={self.is_used})>"
        )
    
    def __str__(self) -> str:
        """Human readable string representation."""
        status = "Used" if self.is_used else ("Expired" if self.is_expired() else "Active")
        return f"OTP for {self.email_or_mobile} ({self.otp_type.value}) - {status}"
