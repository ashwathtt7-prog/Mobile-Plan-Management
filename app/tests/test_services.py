"""
Comprehensive tests for service layer components.

This module tests the business logic in service classes including AuthService,
ProfileService, and their interactions with the database and external services.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from sqlalchemy.orm import Session
from datetime import datetime, timezone, timedelta
import uuid

from app.services.auth_service import AuthService
from app.services.profile_service import ProfileService
from app.models.user import User
from app.models.user_profile import UserProfile
from app.models.payment_method import PaymentMethod
from app.models.otp import OTP
from app.utils.security import hash_password, verify_password
from app.schemas.auth_schemas import UserRegistrationSchema, UserLoginSchema
from app.schemas.profile_schemas import ProfileUpdateSchema


class TestAuthService:
    """Test cases for AuthService business logic."""
    
    @pytest.mark.unit
    def test_register_user_creates_profile(self, test_db: Session, test_user_data: dict):
        """Test that user registration creates both user and profile records."""
        auth_service = AuthService(test_db)
        
        registration_data = UserRegistrationSchema(**test_user_data)
        
        # Register user
        user = auth_service.register_user(registration_data)
        
        assert user is not None
        assert user.email == test_user_data["email"]
        assert user.mobile == test_user_data["mobile"]
        assert user.full_name == test_user_data["full_name"]
        assert user.is_active == True
        assert user.is_verified == False  # Should be unverified initially
        
        # Check that profile was created
        profile = test_db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
        assert profile is not None
        assert profile.user_id == user.id
    
    @pytest.mark.unit
    @patch('app.services.auth_service.send_otp_email')
    def test_register_user_sends_otp(self, mock_send_email: MagicMock, test_db: Session, test_user_data: dict):
        """Test that user registration generates and sends OTP."""
        mock_send_email.return_value = True
        auth_service = AuthService(test_db)
        
        registration_data = UserRegistrationSchema(**test_user_data)
        
        # Register user
        user = auth_service.register_user(registration_data)
        
        # Check that OTP was created
        otp = test_db.query(OTP).filter(
            OTP.user_id == user.id,
            OTP.otp_type == "registration"
        ).first()
        
        assert otp is not None
        assert otp.is_used == False
        assert otp.expires_at > datetime.now(timezone.utc)
        
        # Check that email was sent
        mock_send_email.assert_called_once()
    
    @pytest.mark.unit
    def test_verify_otp_marks_user_verified(self, test_db: Session, test_user: User):
        """Test that OTP verification marks user as verified."""
        auth_service = AuthService(test_db)
        
        # Create a valid OTP
        otp_code = "123456"
        otp = OTP(
            id=uuid.uuid4(),
            user_id=test_user.id,
            otp_type="registration",
            otp_hash=hash_password(otp_code),
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=10),
            is_used=False,
            created_at=datetime.now(timezone.utc)
        )
        test_db.add(otp)
        test_db.commit()
        
        # User should be unverified initially
        test_user.is_verified = False
        test_db.commit()
        
        # Verify OTP
        result = auth_service.verify_otp(test_user.email, otp_code, "registration")
        
        assert result == True
        
        # Check that user is now verified
        test_db.refresh(test_user)
        assert test_user.is_verified == True
        
        # Check that OTP is marked as used
        test_db.refresh(otp)
        assert otp.is_used == True
        assert otp.used_at is not None
    
    @pytest.mark.unit
    def test_verify_otp_invalid_code(self, test_db: Session, test_user: User):
        """Test that invalid OTP code returns False."""
        auth_service = AuthService(test_db)
        
        # Create a valid OTP
        otp = OTP(
            id=uuid.uuid4(),
            user_id=test_user.id,
            otp_type="registration",
            otp_hash=hash_password("123456"),
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=10),
            is_used=False,
            created_at=datetime.now(timezone.utc)
        )
        test_db.add(otp)
        test_db.commit()
        
        # Try to verify with wrong code
        result = auth_service.verify_otp(test_user.email, "999999", "registration")
        
        assert result == False
        
        # OTP should remain unused
        test_db.refresh(otp)
        assert otp.is_used == False
    
    @pytest.mark.unit
    def test_verify_otp_expired(self, test_db: Session, test_user: User):
        """Test that expired OTP returns False."""
        auth_service = AuthService(test_db)
        
        # Create an expired OTP
        otp = OTP(
            id=uuid.uuid4(),
            user_id=test_user.id,
            otp_type="registration",
            otp_hash=hash_password("123456"),
            expires_at=datetime.now(timezone.utc) - timedelta(minutes=10),  # Expired
            is_used=False,
            created_at=datetime.now(timezone.utc) - timedelta(minutes=15)
        )
        test_db.add(otp)
        test_db.commit()
        
        # Try to verify expired OTP
        result = auth_service.verify_otp(test_user.email, "123456", "registration")
        
        assert result == False
    
    @pytest.mark.unit
    def test_login_updates_last_login(self, test_db: Session, test_user: User, test_user_data: dict):
        """Test that successful login updates last_login timestamp."""
        auth_service = AuthService(test_db)
        
        initial_last_login = test_user.last_login
        
        login_data = UserLoginSchema(
            email=test_user_data["email"],
            password=test_user_data["password"]
        )
        
        # Perform login
        auth_result = auth_service.authenticate_user(login_data)
        
        assert auth_result is not None
        assert auth_result["user"].id == test_user.id
        assert "access_token" in auth_result
        assert "refresh_token" in auth_result
        
        # Check that last_login was updated
        test_db.refresh(test_user)
        assert test_user.last_login != initial_last_login
        assert test_user.last_login is not None
    
    @pytest.mark.unit
    def test_login_invalid_password(self, test_db: Session, test_user: User):
        """Test that login with invalid password returns None."""
        auth_service = AuthService(test_db)
        
        login_data = UserLoginSchema(
            email=test_user.email,
            password="WrongPassword123!"
        )
        
        # Attempt login
        result = auth_service.authenticate_user(login_data)
        
        assert result is None
    
    @pytest.mark.unit
    def test_login_unverified_user(self, test_db: Session, unverified_user: User, alternative_user_data: dict):
        """Test that login of unverified user raises appropriate exception."""
        auth_service = AuthService(test_db)
        
        login_data = UserLoginSchema(
            email=alternative_user_data["email"],
            password=alternative_user_data["password"]
        )
        
        # Attempt login - should raise exception or return None
        with pytest.raises(Exception) as exc_info:
            auth_service.authenticate_user(login_data)
        
        assert "verified" in str(exc_info.value).lower() or "verify" in str(exc_info.value).lower()
    
    @pytest.mark.unit
    def test_login_inactive_user(self, test_db: Session, inactive_user: User):
        """Test that login of inactive user raises appropriate exception."""
        auth_service = AuthService(test_db)
        
        login_data = UserLoginSchema(
            email=inactive_user.email,
            password="TestPassword789!"
        )
        
        # Attempt login - should raise exception or return None
        with pytest.raises(Exception) as exc_info:
            auth_service.authenticate_user(login_data)
        
        assert "inactive" in str(exc_info.value).lower() or "disabled" in str(exc_info.value).lower()
    
    @pytest.mark.unit
    @patch('app.services.auth_service.send_otp_email')
    def test_request_password_reset_otp(self, mock_send_email: MagicMock, test_db: Session, test_user: User):
        """Test requesting password reset OTP."""
        mock_send_email.return_value = True
        auth_service = AuthService(test_db)
        
        # Request password reset OTP
        result = auth_service.request_otp(test_user.email, "password_reset")
        
        assert result == True
        
        # Check that OTP was created
        otp = test_db.query(OTP).filter(
            OTP.user_id == test_user.id,
            OTP.otp_type == "password_reset"
        ).first()
        
        assert otp is not None
        assert otp.is_used == False
        mock_send_email.assert_called_once()
    
    @pytest.mark.unit
    def test_reset_password_success(self, test_db: Session, test_user: User):
        """Test successful password reset with valid OTP."""
        auth_service = AuthService(test_db)
        
        # Create a valid password reset OTP
        otp_code = "123456"
        otp = OTP(
            id=uuid.uuid4(),
            user_id=test_user.id,
            otp_type="password_reset",
            otp_hash=hash_password(otp_code),
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=10),
            is_used=False,
            created_at=datetime.now(timezone.utc)
        )
        test_db.add(otp)
        test_db.commit()
        
        old_password_hash = test_user.password_hash
        new_password = "NewPassword123!"
        
        # Reset password
        result = auth_service.reset_password(test_user.email, otp_code, new_password)
        
        assert result == True
        
        # Check that password was changed
        test_db.refresh(test_user)
        assert test_user.password_hash != old_password_hash
        assert verify_password(new_password, test_user.password_hash)
        
        # Check that OTP was marked as used
        test_db.refresh(otp)
        assert otp.is_used == True


class TestProfileService:
    """Test cases for ProfileService business logic."""
    
    @pytest.mark.unit
    def test_update_profile_only_changes_provided_fields(self, test_db: Session, test_user: User):
        """Test that profile update only changes provided fields."""
        profile_service = ProfileService(test_db)
        
        # Get initial profile
        initial_profile = test_db.query(UserProfile).filter(UserProfile.user_id == test_user.id).first()
        initial_city = initial_profile.city if initial_profile else None
        
        # Update only specific fields
        update_data = ProfileUpdateSchema(
            address_line1="New Address Line 1",
            city="New City"
            # Not updating other fields
        )
        
        updated_profile = profile_service.update_profile(test_user.id, update_data)
        
        assert updated_profile.address_line1 == "New Address Line 1"
        assert updated_profile.city == "New City"
        # Other fields should remain unchanged
        assert updated_profile.user_id == test_user.id
    
    @pytest.mark.unit
    def test_add_payment_method_unsets_other_defaults(self, test_db: Session, test_user: User, sample_payment_method_data: dict, sample_upi_payment_data: dict):
        """Test that adding a default payment method unsets other defaults."""
        profile_service = ProfileService(test_db)
        
        # Add first payment method (should be default)
        payment_method1 = profile_service.add_payment_method(test_user.id, sample_payment_method_data)
        assert payment_method1.is_default == True
        
        # Add second payment method as default
        sample_upi_payment_data["is_default"] = True
        payment_method2 = profile_service.add_payment_method(test_user.id, sample_upi_payment_data)
        
        assert payment_method2.is_default == True
        
        # Check that first payment method is no longer default
        test_db.refresh(payment_method1)
        assert payment_method1.is_default == False
    
    @pytest.mark.unit
    def test_add_payment_method_first_is_default(self, test_db: Session, test_user: User, sample_payment_method_data: dict):
        """Test that first payment method is automatically set as default."""
        profile_service = ProfileService(test_db)
        
        # Add first payment method without explicitly setting as default
        payment_method = profile_service.add_payment_method(test_user.id, sample_payment_method_data)
        
        assert payment_method.is_default == True
    
    @pytest.mark.unit
    def test_get_payment_methods_returns_active_only(self, test_db: Session, test_user: User, sample_payment_method_data: dict):
        """Test that get_payment_methods returns only active payment methods."""
        profile_service = ProfileService(test_db)
        
        # Add a payment method
        payment_method = profile_service.add_payment_method(test_user.id, sample_payment_method_data)
        
        # Get all payment methods (should include the active one)
        active_methods = profile_service.get_payment_methods(test_user.id)
        assert len(active_methods) == 1
        assert active_methods[0].id == payment_method.id
        
        # Deactivate the payment method
        payment_method.is_active = False
        test_db.commit()
        
        # Get payment methods again (should not include the inactive one)
        active_methods_after = profile_service.get_payment_methods(test_user.id)
        assert len(active_methods_after) == 0
    
    @pytest.mark.unit
    def test_set_default_payment_method(self, test_db: Session, test_user: User, sample_payment_method_data: dict, sample_upi_payment_data: dict):
        """Test setting a specific payment method as default."""
        profile_service = ProfileService(test_db)
        
        # Add two payment methods
        payment_method1 = profile_service.add_payment_method(test_user.id, sample_payment_method_data)
        payment_method2 = profile_service.add_payment_method(test_user.id, sample_upi_payment_data)
        
        # First one should be default initially
        assert payment_method1.is_default == True
        assert payment_method2.is_default == False
        
        # Set second one as default
        result = profile_service.set_default_payment_method(test_user.id, payment_method2.id)
        
        assert result == True
        
        # Check that defaults switched
        test_db.refresh(payment_method1)
        test_db.refresh(payment_method2)
        assert payment_method1.is_default == False
        assert payment_method2.is_default == True
    
    @pytest.mark.unit
    def test_delete_payment_method(self, test_db: Session, test_user: User, sample_payment_method_data: dict):
        """Test deleting a payment method."""
        profile_service = ProfileService(test_db)
        
        # Add a payment method
        payment_method = profile_service.add_payment_method(test_user.id, sample_payment_method_data)
        payment_method_id = payment_method.id
        
        # Delete the payment method
        result = profile_service.delete_payment_method(test_user.id, payment_method_id)
        
        assert result == True
        
        # Check that it's marked as inactive
        test_db.refresh(payment_method)
        assert payment_method.is_active == False
    
    @pytest.mark.unit
    def test_update_notification_preferences(self, test_db: Session, test_user: User):
        """Test updating notification preferences."""
        profile_service = ProfileService(test_db)
        
        new_preferences = {
            "email_notifications": False,
            "sms_notifications": True,
            "push_notifications": False,
            "marketing_notifications": False
        }
        
        # Update preferences
        result = profile_service.update_notification_preferences(test_user.id, new_preferences)
        
        assert result is not None
        assert result.notification_preferences == new_preferences
    
    @pytest.mark.unit
    def test_get_profile_with_all_data(self, test_db: Session, test_user: User, sample_profile_data: dict):
        """Test getting complete profile data including user, profile, and payment methods."""
        profile_service = ProfileService(test_db)
        
        # Update profile data
        profile = test_db.query(UserProfile).filter(UserProfile.user_id == test_user.id).first()
        for key, value in sample_profile_data.items():
            if key != "notification_preferences":
                setattr(profile, key, value)
            else:
                profile.notification_preferences = value
        test_db.commit()
        
        # Add a payment method
        payment_method_data = {
            "payment_type": "card",
            "card_details": {
                "card_number": "4111111111111111",
                "expiry_month": 12,
                "expiry_year": 2025,
                "cvv": "123",
                "cardholder_name": "Test User"
            }
        }
        profile_service.add_payment_method(test_user.id, payment_method_data)
        
        # Get complete profile
        complete_profile = profile_service.get_complete_profile(test_user.id)
        
        assert complete_profile is not None
        assert complete_profile["user"].id == test_user.id
        assert complete_profile["profile"].city == sample_profile_data["city"]
        assert len(complete_profile["payment_methods"]) == 1
        assert complete_profile["profile"].notification_preferences == sample_profile_data["notification_preferences"]


class TestServiceIntegration:
    """Integration tests for service interactions."""
    
    @pytest.mark.integration
    def test_registration_to_login_workflow(self, test_db: Session, test_user_data: dict):
        """Test complete user registration and login workflow."""
        auth_service = AuthService(test_db)
        
        # 1. Register user
        registration_data = UserRegistrationSchema(**test_user_data)
        user = auth_service.register_user(registration_data)
        
        assert user is not None
        assert user.is_verified == False
        
        # 2. Verify OTP (simulate)
        otp = test_db.query(OTP).filter(OTP.user_id == user.id).first()
        assert otp is not None
        
        # Manually verify user for testing
        user.is_verified = True
        test_db.commit()
        
        # 3. Login
        login_data = UserLoginSchema(
            email=test_user_data["email"],
            password=test_user_data["password"]
        )
        
        auth_result = auth_service.authenticate_user(login_data)
        
        assert auth_result is not None
        assert auth_result["user"].id == user.id
        assert "access_token" in auth_result
    
    @pytest.mark.integration
    @patch('app.services.auth_service.send_otp_email')
    def test_password_reset_workflow(self, mock_send_email: MagicMock, test_db: Session, test_user: User):
        """Test complete password reset workflow."""
        mock_send_email.return_value = True
        auth_service = AuthService(test_db)
        
        original_password_hash = test_user.password_hash
        
        # 1. Request password reset OTP
        result = auth_service.request_otp(test_user.email, "password_reset")
        assert result == True
        
        # 2. Get the OTP (in real scenario, user would receive it via email)
        otp = test_db.query(OTP).filter(
            OTP.user_id == test_user.id,
            OTP.otp_type == "password_reset"
        ).first()
        assert otp is not None
        
        # 3. Reset password
        new_password = "NewSecurePassword123!"
        # We need to get the actual OTP code - for testing, let's use a known value
        test_otp_code = "123456"
        otp.otp_hash = hash_password(test_otp_code)
        test_db.commit()
        
        reset_result = auth_service.reset_password(test_user.email, test_otp_code, new_password)
        assert reset_result == True
        
        # 4. Verify password was changed
        test_db.refresh(test_user)
        assert test_user.password_hash != original_password_hash
        assert verify_password(new_password, test_user.password_hash)
        
        # 5. Test login with new password
        login_data = UserLoginSchema(
            email=test_user.email,
            password=new_password
        )
        
        auth_result = auth_service.authenticate_user(login_data)
        assert auth_result is not None
    
    @pytest.mark.integration
    def test_profile_and_payment_workflow(self, test_db: Session, test_user: User):
        """Test complete profile and payment method management workflow."""
        profile_service = ProfileService(test_db)
        
        # 1. Update profile
        profile_data = ProfileUpdateSchema(
            address_line1="123 Test Street",
            city="Test City",
            state="Test State",
            pincode="123456"
        )
        
        updated_profile = profile_service.update_profile(test_user.id, profile_data)
        assert updated_profile.city == "Test City"
        
        # 2. Add first payment method
        card_data = {
            "payment_type": "card",
            "card_details": {
                "card_number": "4111111111111111",
                "expiry_month": 12,
                "expiry_year": 2025,
                "cvv": "123",
                "cardholder_name": "Test User"
            }
        }
        
        payment_method1 = profile_service.add_payment_method(test_user.id, card_data)
        assert payment_method1.is_default == True
        
        # 3. Add second payment method
        upi_data = {
            "payment_type": "upi",
            "upi_details": {
                "upi_id": "testuser@upi"
            }
        }
        
        payment_method2 = profile_service.add_payment_method(test_user.id, upi_data)
        assert payment_method2.is_default == False
        
        # 4. Switch default payment method
        result = profile_service.set_default_payment_method(test_user.id, payment_method2.id)
        assert result == True
        
        # 5. Verify final state
        payment_methods = profile_service.get_payment_methods(test_user.id)
        assert len(payment_methods) == 2
        
        default_method = next((pm for pm in payment_methods if pm.is_default), None)
        assert default_method is not None
        assert default_method.id == payment_method2.id
