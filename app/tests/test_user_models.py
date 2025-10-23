"""
Tests for user authentication models.

This module contains comprehensive tests for the User, UserProfile,
OTP, and PaymentMethod models.
"""

import pytest
import uuid
from datetime import datetime, timezone, timedelta
from sqlalchemy.exc import IntegrityError

from app.models.user import User
from app.models.user_profile import UserProfile
from app.models.otp import OTP, OTPType
from app.models.payment_method import PaymentMethod, PaymentType


class TestUserModel:
    """Test cases for the User model."""
    
    def test_create_user(self, db_session):
        """Test creating a user with all required fields."""
        user = User(
            email="test@example.com",
            mobile="+1234567890",
            full_name="Test User"
        )
        user.set_password("SecurePassword123")
        
        db_session.add(user)
        db_session.commit()
        
        assert user.id is not None
        assert user.email == "test@example.com"
        assert user.mobile == "+1234567890"
        assert user.full_name == "Test User"
        assert user.is_active is True
        assert user.is_verified is False
        assert user.password_hash is not None
        assert user.created_at is not None
    
    def test_user_unique_email(self, db_session):
        """Test that email must be unique."""
        user1 = User(
            email="test@example.com",
            mobile="+1234567890",
            full_name="User One"
        )
        user1.set_password("Password123")
        
        user2 = User(
            email="test@example.com",  # Same email
            mobile="+0987654321",
            full_name="User Two"
        )
        user2.set_password("Password123")
        
        db_session.add(user1)
        db_session.commit()
        
        db_session.add(user2)
        with pytest.raises(IntegrityError):
            db_session.commit()
    
    def test_user_unique_mobile(self, db_session):
        """Test that mobile number must be unique."""
        user1 = User(
            email="user1@example.com",
            mobile="+1234567890",
            full_name="User One"
        )
        user1.set_password("Password123")
        
        user2 = User(
            email="user2@example.com",
            mobile="+1234567890",  # Same mobile
            full_name="User Two"
        )
        user2.set_password("Password123")
        
        db_session.add(user1)
        db_session.commit()
        
        db_session.add(user2)
        with pytest.raises(IntegrityError):
            db_session.commit()
    
    def test_password_hashing(self, db_session):
        """Test password hashing and verification."""
        user = User(
            email="test@example.com",
            mobile="+1234567890",
            full_name="Test User"
        )
        
        password = "SecurePassword123"
        user.set_password(password)
        
        # Password should be hashed
        assert user.password_hash != password
        assert len(user.password_hash) > 50  # Bcrypt hashes are long
        
        # Password verification should work
        assert user.verify_password(password) is True
        assert user.verify_password("WrongPassword") is False
    
    def test_user_to_dict(self, db_session):
        """Test user to_dict method."""
        user = User(
            email="test@example.com",
            mobile="+1234567890",
            full_name="Test User"
        )
        user.set_password("Password123")
        
        db_session.add(user)
        db_session.commit()
        
        user_dict = user.to_dict()
        
        assert "id" in user_dict
        assert user_dict["email"] == "test@example.com"
        assert user_dict["mobile"] == "+1234567890"
        assert user_dict["full_name"] == "Test User"
        assert "password_hash" not in user_dict  # Sensitive field excluded
        assert user_dict["is_active"] is True
        assert user_dict["is_verified"] is False
    
    def test_user_account_methods(self, db_session):
        """Test user account management methods."""
        user = User(
            email="test@example.com",
            mobile="+1234567890",
            full_name="Test User"
        )
        user.set_password("Password123")
        
        db_session.add(user)
        db_session.commit()
        
        # Test deactivate
        user.deactivate()
        assert user.is_active is False
        
        # Test activate
        user.activate()
        assert user.is_active is True
        
        # Test verify account
        user.verify_account()
        assert user.is_verified is True
        
        # Test update last login
        original_last_login = user.last_login
        user.update_last_login()
        assert user.last_login != original_last_login
        assert user.last_login is not None


class TestUserProfileModel:
    """Test cases for the UserProfile model."""
    
    def test_create_user_profile(self, db_session):
        """Test creating a user profile."""
        # Create user first
        user = User(
            email="test@example.com",
            mobile="+1234567890",
            full_name="Test User"
        )
        user.set_password("Password123")
        db_session.add(user)
        db_session.commit()
        
        # Create profile
        profile = UserProfile(
            user_id=user.id,
            address="123 Test Street",
            city="Test City",
            state="Test State",
            pincode="12345",
            preferred_language="en"
        )
        
        db_session.add(profile)
        db_session.commit()
        
        assert profile.id is not None
        assert profile.user_id == user.id
        assert profile.address == "123 Test Street"
        assert profile.city == "Test City"
        assert profile.state == "Test State"
        assert profile.pincode == "12345"
        assert profile.preferred_language == "en"
        assert profile.notification_preferences == {"email": True, "sms": True, "push": True}
    
    def test_profile_address_methods(self, db_session):
        """Test profile address-related methods."""
        user = User(
            email="test@example.com",
            mobile="+1234567890",
            full_name="Test User"
        )
        user.set_password("Password123")
        db_session.add(user)
        db_session.commit()
        
        profile = UserProfile(user_id=user.id)
        db_session.add(profile)
        db_session.commit()
        
        # Test is_address_complete (should be False initially)
        assert profile.is_address_complete is False
        assert profile.full_address is None
        
        # Update address
        profile.update_address(
            address="123 Test Street",
            city="Test City",
            state="Test State",
            pincode="12345"
        )
        
        assert profile.is_address_complete is True
        assert profile.full_address == "123 Test Street, Test City, Test State 12345"
    
    def test_notification_preferences(self, db_session):
        """Test notification preferences management."""
        user = User(
            email="test@example.com",
            mobile="+1234567890",
            full_name="Test User"
        )
        user.set_password("Password123")
        db_session.add(user)
        db_session.commit()
        
        profile = UserProfile(user_id=user.id)
        db_session.add(profile)
        db_session.commit()
        
        # Update notification preferences
        new_prefs = {"email": False, "push": True}
        profile.update_notification_preferences(new_prefs)
        
        expected_prefs = {"email": False, "sms": True, "push": True}
        assert profile.notification_preferences == expected_prefs


class TestOTPModel:
    """Test cases for the OTP model."""
    
    def test_create_otp(self, db_session):
        """Test creating an OTP."""
        otp = OTP.create_otp(
            email_or_mobile="test@example.com",
            otp_type=OTPType.REGISTRATION,
            validity_minutes=10
        )
        
        db_session.add(otp)
        db_session.commit()
        
        assert otp.id is not None
        assert otp.email_or_mobile == "test@example.com"
        assert otp.otp_type == OTPType.REGISTRATION
        assert len(otp.otp_code) == 6
        assert otp.otp_code.isdigit()
        assert otp.is_used is False
        # Handle timezone comparison - ensure both sides are timezone-aware
        current_time = datetime.now(timezone.utc)
        expires_at = otp.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        assert expires_at > current_time
    
    def test_otp_verification(self, db_session):
        """Test OTP verification."""
        otp = OTP.create_otp(
            email_or_mobile="test@example.com",
            otp_type=OTPType.LOGIN,
            validity_minutes=10
        )
        
        db_session.add(otp)
        db_session.commit()
        
        # Test correct verification
        assert otp.verify(otp.otp_code) is True
        
        # Test wrong code
        assert otp.verify("000000") is False
        
        # Mark as used and test
        otp.mark_as_used()
        assert otp.verify(otp.otp_code) is False
    
    def test_otp_expiration(self, db_session):
        """Test OTP expiration."""
        # Create expired OTP
        otp = OTP(
            email_or_mobile="test@example.com",
            otp_code="123456",
            otp_type=OTPType.LOGIN,
            expires_at=datetime.now(timezone.utc) - timedelta(minutes=1)
        )
        
        db_session.add(otp)
        db_session.commit()
        
        assert otp.is_expired() is True
        assert otp.verify("123456") is False
        assert otp.time_remaining is None
        assert otp.time_remaining_seconds == 0
    
    def test_regenerate_otp(self, db_session):
        """Test OTP code regeneration."""
        otp = OTP.create_otp(
            email_or_mobile="test@example.com",
            otp_type=OTPType.LOGIN,
            validity_minutes=5
        )
        
        db_session.add(otp)
        db_session.commit()
        
        original_code = otp.otp_code
        original_expires = otp.expires_at
        
        # Mark as used
        otp.mark_as_used()
        assert otp.is_used is True
        
        # Regenerate
        new_code = otp.regenerate_code(validity_minutes=10)
        
        assert new_code != original_code
        assert otp.otp_code == new_code
        assert otp.is_used is False
        # Handle timezone comparison for expires_at
        new_expires = otp.expires_at
        if new_expires.tzinfo is None:
            new_expires = new_expires.replace(tzinfo=timezone.utc)
        if original_expires.tzinfo is None:
            original_expires = original_expires.replace(tzinfo=timezone.utc)
        assert new_expires > original_expires


class TestPaymentMethodModel:
    """Test cases for the PaymentMethod model."""
    
    def test_create_payment_method(self, db_session):
        """Test creating a payment method."""
        user = User(
            email="test@example.com",
            mobile="+1234567890",
            full_name="Test User"
        )
        user.set_password("Password123")
        db_session.add(user)
        db_session.commit()
        
        payment_method = PaymentMethod(
            user_id=user.id,
            payment_type=PaymentType.CREDIT_CARD,
            provider_name="Visa",
            last_four_digits="1234"
        )
        
        db_session.add(payment_method)
        db_session.commit()
        
        assert payment_method.id is not None
        assert payment_method.user_id == user.id
        assert payment_method.payment_type == PaymentType.CREDIT_CARD
        assert payment_method.provider_name == "Visa"
        assert payment_method.last_four_digits == "1234"
        assert payment_method.is_default is False
        assert payment_method.is_active is True
    
    def test_payment_method_display_name(self, db_session):
        """Test payment method display name generation."""
        user = User(
            email="test@example.com",
            mobile="+1234567890",
            full_name="Test User"
        )
        user.set_password("Password123")
        db_session.add(user)
        db_session.commit()
        
        # Test credit card
        card = PaymentMethod(
            user_id=user.id,
            payment_type=PaymentType.CREDIT_CARD,
            provider_name="Visa",
            last_four_digits="1234"
        )
        assert card.display_name == "Visa Credit Card ****1234"
        
        # Test UPI
        upi = PaymentMethod(
            user_id=user.id,
            payment_type=PaymentType.UPI,
            provider_name="Google Pay",
            upi_id="user@googlepay"
        )
        assert "UPI - use***@googlepay" in upi.display_name
        
        # Test wallet
        wallet = PaymentMethod(
            user_id=user.id,
            payment_type=PaymentType.WALLET,
            provider_name="PayTM"
        )
        assert wallet.display_name == "PayTM Wallet"
    
    def test_payment_method_validation(self, db_session):
        """Test payment method validation."""
        user = User(
            email="test@example.com",
            mobile="+1234567890",
            full_name="Test User"
        )
        user.set_password("Password123")
        db_session.add(user)
        db_session.commit()
        
        # Valid credit card
        card = PaymentMethod(
            user_id=user.id,
            payment_type=PaymentType.CREDIT_CARD,
            provider_name="Visa",
            last_four_digits="1234"
        )
        assert card.validate_payment_method() is True
        
        # Invalid credit card (no last four digits)
        invalid_card = PaymentMethod(
            user_id=user.id,
            payment_type=PaymentType.CREDIT_CARD,
            provider_name="Visa"
        )
        assert invalid_card.validate_payment_method() is False
        
        # Valid UPI
        upi = PaymentMethod(
            user_id=user.id,
            payment_type=PaymentType.UPI,
            provider_name="Google Pay",
            upi_id="user@googlepay"
        )
        assert upi.validate_payment_method() is True
        
        # Invalid UPI (no @ symbol)
        invalid_upi = PaymentMethod(
            user_id=user.id,
            payment_type=PaymentType.UPI,
            provider_name="Google Pay",
            upi_id="invalid-upi-id"
        )
        assert invalid_upi.validate_payment_method() is False
    
    def test_payment_method_status_methods(self, db_session):
        """Test payment method status management."""
        user = User(
            email="test@example.com",
            mobile="+1234567890",
            full_name="Test User"
        )
        user.set_password("Password123")
        db_session.add(user)
        db_session.commit()
        
        payment_method = PaymentMethod(
            user_id=user.id,
            payment_type=PaymentType.CREDIT_CARD,
            provider_name="Visa",
            last_four_digits="1234"
        )
        
        db_session.add(payment_method)
        db_session.commit()
        
        # Test set as default
        payment_method.set_as_default()
        assert payment_method.is_default is True
        
        # Test unset as default
        payment_method.unset_as_default()
        assert payment_method.is_default is False
        
        # Test deactivate
        payment_method.set_as_default()
        payment_method.deactivate()
        assert payment_method.is_active is False
        assert payment_method.is_default is False  # Should remove default when deactivating
        
        # Test activate
        payment_method.activate()
        assert payment_method.is_active is True
