"""
User profile model for extended user information.

This module contains the UserProfile model for storing additional
user information like address, preferences, and settings.
"""

import uuid
from datetime import datetime, timezone
from typing import Optional, Dict, Any
from sqlalchemy import (
    Column, String, Text, UUID, ForeignKey, DateTime, 
    Index, func, JSON
)
from sqlalchemy.orm import relationship

from database import Base


class UserProfile(Base):
    """
    User profile model for extended user information.
    
    This model stores additional user information including address,
    preferences, and notification settings.
    """
    
    __tablename__ = "user_profiles"
    
    # Primary key
    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True,
        doc="Unique profile identifier"
    )
    
    # Foreign key to User
    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        doc="Reference to the user"
    )
    
    # Address information
    address = Column(
        Text,
        nullable=True,
        doc="User's full address"
    )
    
    city = Column(
        String(100),
        nullable=True,
        doc="User's city"
    )
    
    state = Column(
        String(100),
        nullable=True,
        doc="User's state or province"
    )
    
    pincode = Column(
        String(10),
        nullable=True,
        doc="User's postal/zip code"
    )
    
    # Preferences
    preferred_language = Column(
        String(50),
        default="en",
        nullable=False,
        doc="User's preferred language (ISO 639-1 code)"
    )
    
    notification_preferences = Column(
        JSON,
        default=lambda: {"email": True, "sms": True, "push": True},
        nullable=False,
        doc="User's notification preferences"
    )
    
    # Timestamps
    created_at = Column(
        DateTime(timezone=True),
        default=func.now(),
        nullable=False,
        doc="Profile creation timestamp"
    )
    
    updated_at = Column(
        DateTime(timezone=True),
        default=func.now(),
        onupdate=func.now(),
        nullable=False,
        doc="Profile last update timestamp"
    )
    
    # Relationships
    user = relationship(
        "User",
        back_populates="profile",
        doc="User associated with this profile"
    )
    
    # Indexes
    __table_args__ = (
        Index("idx_user_profiles_user_id", "user_id"),
        Index("idx_user_profiles_city_state", "city", "state"),
        Index("idx_user_profiles_pincode", "pincode"),
    )
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert profile object to dictionary for API responses.
        
        Returns:
            Dict[str, Any]: Profile data dictionary
        """
        return {
            "id": str(self.id),
            "user_id": str(self.user_id),
            "address": self.address,
            "city": self.city,
            "state": self.state,
            "pincode": self.pincode,
            "preferred_language": self.preferred_language,
            "notification_preferences": self.notification_preferences,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
    
    def update_address(
        self, 
        address: Optional[str] = None,
        city: Optional[str] = None,
        state: Optional[str] = None,
        pincode: Optional[str] = None
    ) -> None:
        """
        Update address information.
        
        Args:
            address: Full address
            city: City name
            state: State or province
            pincode: Postal/zip code
        """
        if address is not None:
            self.address = address
        if city is not None:
            self.city = city
        if state is not None:
            self.state = state
        if pincode is not None:
            self.pincode = pincode
        
        self.updated_at = datetime.now(timezone.utc)
    
    def update_notification_preferences(self, preferences: Dict[str, bool]) -> None:
        """
        Update notification preferences.
        
        Args:
            preferences: Dictionary of notification preferences
        """
        current_prefs = self.notification_preferences or {}
        current_prefs.update(preferences)
        self.notification_preferences = current_prefs
        self.updated_at = datetime.now(timezone.utc)
    
    def set_language(self, language_code: str) -> None:
        """
        Set preferred language.
        
        Args:
            language_code: ISO 639-1 language code (e.g., 'en', 'hi', 'es')
        """
        self.preferred_language = language_code
        self.updated_at = datetime.now(timezone.utc)
    
    @property
    def is_address_complete(self) -> bool:
        """
        Check if address information is complete.
        
        Returns:
            bool: True if all address fields are filled
        """
        return all([
            self.address,
            self.city,
            self.state,
            self.pincode
        ])
    
    @property
    def full_address(self) -> Optional[str]:
        """
        Get formatted full address.
        
        Returns:
            Optional[str]: Formatted address string or None if incomplete
        """
        if not self.is_address_complete:
            return None
        
        return f"{self.address}, {self.city}, {self.state} {self.pincode}"
    
    def __repr__(self) -> str:
        """String representation of UserProfile object."""
        return f"<UserProfile(id={self.id}, user_id={self.user_id}, city='{self.city}')>"
    
    def __str__(self) -> str:
        """Human readable string representation."""
        city_state = f"{self.city}, {self.state}" if self.city and self.state else "No address"
        return f"Profile for User {self.user_id} ({city_state})"
