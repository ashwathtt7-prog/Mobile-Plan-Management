"""
Comprehensive tests for authentication API endpoints.

This module tests all authentication-related API endpoints including user registration,
login, OTP verification, password reset, and token management.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from datetime import datetime, timezone, timedelta
from unittest.mock import patch, MagicMock
import uuid

from app.models.user import User
from app.models.otp import OTP
from app.utils.security import hash_password, verify_password


class TestUserRegistration:
    """Test cases for user registration endpoint."""
    
    @pytest.mark.auth
    def test_register_user_success(self, test_client: TestClient, test_user_data: dict):
        """Test successful user registration with valid data."""
        response = test_client.post("/api/v1/auth/register", json=test_user_data)
        
        assert response.status_code == 201
        data = response.json()
        assert data["message"] == "User registered successfully"
        assert "user_id" in data
        assert data["email"] == test_user_data["email"]
        assert data["mobile"] == test_user_data["mobile"]
        assert data["full_name"] == test_user_data["full_name"]
        assert data["is_verified"] == False  # Should be unverified initially
    
    @pytest.mark.auth
    def test_register_duplicate_email(self, test_client: TestClient, test_user: User, test_user_data: dict):
        """Test registration with duplicate email returns 409."""
        # test_user fixture already creates a user with test_user_data email
        response = test_client.post("/api/v1/auth/register", json=test_user_data)
        
        assert response.status_code == 409
        data = response.json()
        assert "email" in data["detail"].lower()
        assert "already exists" in data["detail"].lower()
    
    @pytest.mark.auth
    def test_register_duplicate_mobile(self, test_client: TestClient, test_user: User, alternative_user_data: dict):
        """Test registration with duplicate mobile returns 409."""
        # Use test_user's mobile with different email
        duplicate_mobile_data = alternative_user_data.copy()
        duplicate_mobile_data["mobile"] = test_user.mobile
        
        response = test_client.post("/api/v1/auth/register", json=duplicate_mobile_data)
        
        assert response.status_code == 409
        data = response.json()
        assert "mobile" in data["detail"].lower() or "phone" in data["detail"].lower()
    
    @pytest.mark.auth
    def test_register_weak_password(self, test_client: TestClient, test_user_data: dict, weak_password: str):
        """Test registration with weak password returns 422."""
        weak_password_data = test_user_data.copy()
        weak_password_data["password"] = weak_password
        weak_password_data["confirm_password"] = weak_password
        
        response = test_client.post("/api/v1/auth/register", json=weak_password_data)
        
        assert response.status_code == 422
        data = response.json()
        assert "password" in str(data).lower()
    
    @pytest.mark.auth
    def test_register_invalid_email(self, test_client: TestClient, test_user_data: dict, invalid_email: str):
        """Test registration with invalid email returns 422."""
        invalid_email_data = test_user_data.copy()
        invalid_email_data["email"] = invalid_email
        
        response = test_client.post("/api/v1/auth/register", json=invalid_email_data)
        
        assert response.status_code == 422
        data = response.json()
        assert "email" in str(data).lower()
    
    @pytest.mark.auth
    def test_register_invalid_mobile(self, test_client: TestClient, test_user_data: dict, invalid_mobile: str):
        """Test registration with invalid mobile returns 422."""
        invalid_mobile_data = test_user_data.copy()
        invalid_mobile_data["mobile"] = invalid_mobile
        
        response = test_client.post("/api/v1/auth/register", json=invalid_mobile_data)
        
        assert response.status_code == 422
        data = response.json()
        assert "mobile" in str(data).lower() or "phone" in str(data).lower()
    
    @pytest.mark.auth
    def test_register_password_mismatch(self, test_client: TestClient, test_user_data: dict):
        """Test registration with password mismatch returns 422."""
        mismatch_data = test_user_data.copy()
        mismatch_data["confirm_password"] = "DifferentPassword123!"
        
        response = test_client.post("/api/v1/auth/register", json=mismatch_data)
        
        assert response.status_code == 422
        data = response.json()
        assert "password" in str(data).lower()
        assert "match" in str(data).lower()
    
    @pytest.mark.auth
    def test_register_missing_required_fields(self, test_client: TestClient):
        """Test registration with missing required fields returns 422."""
        incomplete_data = {
            "email": "test@example.com"
            # Missing other required fields
        }
        
        response = test_client.post("/api/v1/auth/register", json=incomplete_data)
        
        assert response.status_code == 422
    
    @pytest.mark.auth
    def test_register_terms_not_accepted(self, test_client: TestClient, test_user_data: dict):
        """Test registration without accepting terms returns 422."""
        no_terms_data = test_user_data.copy()
        no_terms_data["accept_terms"] = False
        
        response = test_client.post("/api/v1/auth/register", json=no_terms_data)
        
        assert response.status_code == 422
        data = response.json()
        assert "terms" in str(data).lower()


class TestOTPVerification:
    """Test cases for OTP verification endpoint."""
    
    @pytest.mark.auth
    def test_verify_otp_success(self, test_client: TestClient, test_db: Session, test_user: User):
        """Test successful OTP verification."""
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
        
        verify_data = {
            "email": test_user.email,
            "otp": "123456",
            "otp_type": "registration"
        }
        
        response = test_client.post("/api/v1/auth/verify-otp", json=verify_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "OTP verified successfully"
        assert data["verified"] == True
    
    @pytest.mark.auth
    def test_verify_otp_invalid_code(self, test_client: TestClient, valid_otp: OTP, test_user: User):
        """Test OTP verification with wrong code returns 400."""
        verify_data = {
            "email": test_user.email,
            "otp": "999999",  # Wrong OTP
            "otp_type": "registration"
        }
        
        response = test_client.post("/api/v1/auth/verify-otp", json=verify_data)
        
        assert response.status_code == 400
        data = response.json()
        assert "invalid" in data["detail"].lower() or "incorrect" in data["detail"].lower()
    
    @pytest.mark.auth
    def test_verify_otp_expired(self, test_client: TestClient, expired_otp: OTP, test_user: User):
        """Test verification of expired OTP returns 400."""
        verify_data = {
            "email": test_user.email,
            "otp": "654321",  # Correct OTP but expired
            "otp_type": "registration"
        }
        
        response = test_client.post("/api/v1/auth/verify-otp", json=verify_data)
        
        assert response.status_code == 400
        data = response.json()
        assert "expired" in data["detail"].lower()
    
    @pytest.mark.auth
    def test_verify_otp_already_used(self, test_client: TestClient, used_otp: OTP, test_user: User):
        """Test verification of already used OTP returns 400."""
        verify_data = {
            "email": test_user.email,
            "otp": "111111",  # Correct OTP but already used
            "otp_type": "registration"
        }
        
        response = test_client.post("/api/v1/auth/verify-otp", json=verify_data)
        
        assert response.status_code == 400
        data = response.json()
        assert "used" in data["detail"].lower() or "invalid" in data["detail"].lower()
    
    @pytest.mark.auth
    def test_verify_otp_wrong_type(self, test_client: TestClient, valid_otp: OTP, test_user: User):
        """Test verification with wrong OTP type returns 400."""
        verify_data = {
            "email": test_user.email,
            "otp": "123456",
            "otp_type": "password_reset"  # Wrong type, OTP is for registration
        }
        
        response = test_client.post("/api/v1/auth/verify-otp", json=verify_data)
        
        assert response.status_code == 400
        data = response.json()
        assert "invalid" in data["detail"].lower()
    
    @pytest.mark.auth
    def test_verify_otp_nonexistent_user(self, test_client: TestClient):
        """Test OTP verification for non-existent user returns 404."""
        verify_data = {
            "email": "nonexistent@example.com",
            "otp": "123456",
            "otp_type": "registration"
        }
        
        response = test_client.post("/api/v1/auth/verify-otp", json=verify_data)
        
        assert response.status_code == 404
        data = response.json()
        assert "user" in data["detail"].lower()
        assert "not found" in data["detail"].lower()


class TestUserLogin:
    """Test cases for user login endpoint."""
    
    @pytest.mark.auth
    def test_login_success_with_email(self, test_client: TestClient, test_user: User, test_user_data: dict):
        """Test successful login with email."""
        login_data = {
            "email": test_user_data["email"],
            "password": test_user_data["password"]
        }
        
        response = test_client.post("/api/v1/auth/login", json=login_data)
        
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
        assert data["user"]["email"] == test_user.email
        assert data["user"]["mobile"] == test_user.mobile
    
    @pytest.mark.auth
    def test_login_success_with_mobile(self, test_client: TestClient, test_user: User, test_user_data: dict):
        """Test successful login with mobile number."""
        login_data = {
            "email": test_user_data["mobile"],  # Using mobile in email field
            "password": test_user_data["password"]
        }
        
        response = test_client.post("/api/v1/auth/login", json=login_data)
        
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["user"]["mobile"] == test_user.mobile
    
    @pytest.mark.auth
    def test_login_invalid_credentials(self, test_client: TestClient, test_user: User):
        """Test login with wrong password returns 401."""
        login_data = {
            "email": test_user.email,
            "password": "WrongPassword123!"
        }
        
        response = test_client.post("/api/v1/auth/login", json=login_data)
        
        assert response.status_code == 401
        data = response.json()
        assert "invalid" in data["detail"].lower() or "incorrect" in data["detail"].lower()
    
    @pytest.mark.auth
    def test_login_unverified_user(self, test_client: TestClient, unverified_user: User, alternative_user_data: dict):
        """Test login of unverified user returns 403."""
        login_data = {
            "email": alternative_user_data["email"],
            "password": alternative_user_data["password"]
        }
        
        response = test_client.post("/api/v1/auth/login", json=login_data)
        
        assert response.status_code == 403
        data = response.json()
        assert "verified" in data["detail"].lower() or "verify" in data["detail"].lower()
    
    @pytest.mark.auth
    def test_login_inactive_user(self, test_client: TestClient, inactive_user: User):
        """Test login of inactive user returns 403."""
        login_data = {
            "email": inactive_user.email,
            "password": "TestPassword789!"
        }
        
        response = test_client.post("/api/v1/auth/login", json=login_data)
        
        assert response.status_code == 403
        data = response.json()
        assert "inactive" in data["detail"].lower() or "disabled" in data["detail"].lower()
    
    @pytest.mark.auth
    def test_login_nonexistent_user(self, test_client: TestClient):
        """Test login of non-existent user returns 401."""
        login_data = {
            "email": "nonexistent@example.com",
            "password": "SomePassword123!"
        }
        
        response = test_client.post("/api/v1/auth/login", json=login_data)
        
        assert response.status_code == 401
        data = response.json()
        assert "invalid" in data["detail"].lower()
    
    @pytest.mark.auth
    def test_login_missing_credentials(self, test_client: TestClient):
        """Test login with missing credentials returns 422."""
        login_data = {
            "email": "test@example.com"
            # Missing password
        }
        
        response = test_client.post("/api/v1/auth/login", json=login_data)
        
        assert response.status_code == 422
    
    @pytest.mark.auth
    def test_login_updates_last_login(self, test_client: TestClient, test_user: User, test_user_data: dict, test_db: Session):
        """Test that successful login updates last_login timestamp."""
        initial_last_login = test_user.last_login
        
        login_data = {
            "email": test_user_data["email"],
            "password": test_user_data["password"]
        }
        
        response = test_client.post("/api/v1/auth/login", json=login_data)
        
        assert response.status_code == 200
        
        # Refresh user from database
        test_db.refresh(test_user)
        assert test_user.last_login != initial_last_login
        assert test_user.last_login is not None


class TestOTPRequest:
    """Test cases for OTP request endpoint."""
    
    @pytest.mark.auth
    @patch('app.services.auth_service.send_otp_email')
    def test_request_otp_registration_success(self, mock_send_email: MagicMock, test_client: TestClient):
        """Test successful OTP request for new user registration."""
        mock_send_email.return_value = True
        
        otp_request_data = {
            "email": "newuser@example.com",
            "otp_type": "registration"
        }
        
        response = test_client.post("/api/v1/auth/request-otp", json=otp_request_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "OTP sent successfully"
        assert "expires_at" in data
        mock_send_email.assert_called_once()
    
    @pytest.mark.auth
    @patch('app.services.auth_service.send_otp_email')
    def test_request_otp_password_reset_success(self, mock_send_email: MagicMock, test_client: TestClient, test_user: User):
        """Test successful OTP request for password reset."""
        mock_send_email.return_value = True
        
        otp_request_data = {
            "email": test_user.email,
            "otp_type": "password_reset"
        }
        
        response = test_client.post("/api/v1/auth/request-otp", json=otp_request_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "OTP sent successfully"
        mock_send_email.assert_called_once()
    
    @pytest.mark.auth
    def test_request_otp_invalid_email(self, test_client: TestClient, invalid_email: str):
        """Test OTP request with invalid email returns 422."""
        otp_request_data = {
            "email": invalid_email,
            "otp_type": "registration"
        }
        
        response = test_client.post("/api/v1/auth/request-otp", json=otp_request_data)
        
        assert response.status_code == 422
    
    @pytest.mark.auth
    def test_request_otp_invalid_type(self, test_client: TestClient):
        """Test OTP request with invalid type returns 422."""
        otp_request_data = {
            "email": "test@example.com",
            "otp_type": "invalid_type"
        }
        
        response = test_client.post("/api/v1/auth/request-otp", json=otp_request_data)
        
        assert response.status_code == 422


class TestPasswordReset:
    """Test cases for password reset endpoint."""
    
    @pytest.mark.auth
    def test_reset_password_success(self, test_client: TestClient, test_db: Session, test_user: User):
        """Test successful password reset with valid OTP."""
        # Create a valid password reset OTP
        otp = OTP(
            id=uuid.uuid4(),
            user_id=test_user.id,
            otp_type="password_reset",
            otp_hash=hash_password("123456"),
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=10),
            is_used=False,
            created_at=datetime.now(timezone.utc)
        )
        test_db.add(otp)
        test_db.commit()
        
        reset_data = {
            "email": test_user.email,
            "otp": "123456",
            "new_password": "NewPassword123!",
            "confirm_password": "NewPassword123!"
        }
        
        response = test_client.post("/api/v1/auth/reset-password", json=reset_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Password reset successfully"
        
        # Verify password was actually changed
        test_db.refresh(test_user)
        assert verify_password("NewPassword123!", test_user.password_hash)
    
    @pytest.mark.auth
    def test_reset_password_invalid_otp(self, test_client: TestClient, test_user: User):
        """Test password reset with invalid OTP returns 400."""
        reset_data = {
            "email": test_user.email,
            "otp": "999999",  # Invalid OTP
            "new_password": "NewPassword123!",
            "confirm_password": "NewPassword123!"
        }
        
        response = test_client.post("/api/v1/auth/reset-password", json=reset_data)
        
        assert response.status_code == 400
        data = response.json()
        assert "invalid" in data["detail"].lower() or "incorrect" in data["detail"].lower()
    
    @pytest.mark.auth
    def test_reset_password_weak_password(self, test_client: TestClient, test_user: User, weak_password: str):
        """Test password reset with weak password returns 422."""
        reset_data = {
            "email": test_user.email,
            "otp": "123456",
            "new_password": weak_password,
            "confirm_password": weak_password
        }
        
        response = test_client.post("/api/v1/auth/reset-password", json=reset_data)
        
        assert response.status_code == 422
        data = response.json()
        assert "password" in str(data).lower()
    
    @pytest.mark.auth
    def test_reset_password_mismatch(self, test_client: TestClient, test_user: User):
        """Test password reset with password mismatch returns 422."""
        reset_data = {
            "email": test_user.email,
            "otp": "123456",
            "new_password": "NewPassword123!",
            "confirm_password": "DifferentPassword123!"
        }
        
        response = test_client.post("/api/v1/auth/reset-password", json=reset_data)
        
        assert response.status_code == 422
        data = response.json()
        assert "password" in str(data).lower()
        assert "match" in str(data).lower()


class TestTokenRefresh:
    """Test cases for token refresh endpoint."""
    
    @pytest.mark.auth
    def test_refresh_token_success(self, test_client: TestClient, test_user: User):
        """Test successful token refresh with valid refresh token."""
        # First login to get tokens
        login_data = {
            "email": test_user.email,
            "password": "TestPassword123!"
        }
        
        login_response = test_client.post("/api/v1/auth/login", json=login_data)
        login_result = login_response.json()
        refresh_token = login_result["refresh_token"]
        
        # Use refresh token to get new access token
        refresh_data = {
            "refresh_token": refresh_token
        }
        
        response = test_client.post("/api/v1/auth/refresh", json=refresh_data)
        
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
    
    @pytest.mark.auth
    def test_refresh_token_invalid(self, test_client: TestClient):
        """Test refresh with invalid token returns 401."""
        refresh_data = {
            "refresh_token": "invalid_refresh_token"
        }
        
        response = test_client.post("/api/v1/auth/refresh", json=refresh_data)
        
        assert response.status_code == 401
        data = response.json()
        assert "invalid" in data["detail"].lower() or "token" in data["detail"].lower()
    
    @pytest.mark.auth
    def test_refresh_token_expired(self, test_client: TestClient, expired_token: str):
        """Test refresh with expired token returns 401."""
        refresh_data = {
            "refresh_token": expired_token
        }
        
        response = test_client.post("/api/v1/auth/refresh", json=refresh_data)
        
        assert response.status_code == 401
        data = response.json()
        assert "expired" in data["detail"].lower() or "invalid" in data["detail"].lower()


class TestGetCurrentUser:
    """Test cases for get current user endpoint."""
    
    @pytest.mark.auth
    def test_get_current_user_success(self, authenticated_client: TestClient, test_user: User):
        """Test getting current user info with valid token."""
        response = authenticated_client.get("/api/v1/auth/me")
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == str(test_user.id)
        assert data["email"] == test_user.email
        assert data["mobile"] == test_user.mobile
        assert data["full_name"] == test_user.full_name
        assert data["is_active"] == test_user.is_active
        assert data["is_verified"] == test_user.is_verified
    
    @pytest.mark.auth
    def test_get_current_user_no_token(self, test_client: TestClient):
        """Test getting current user without token returns 401."""
        response = test_client.get("/api/v1/auth/me")
        
        assert response.status_code == 401
        data = response.json()
        assert "missing" in data["detail"].lower() or "required" in data["detail"].lower()
    
    @pytest.mark.auth
    def test_get_current_user_invalid_token(self, test_client: TestClient):
        """Test getting current user with invalid token returns 401."""
        headers = {"Authorization": "Bearer invalid_token"}
        response = test_client.get("/api/v1/auth/me", headers=headers)
        
        assert response.status_code == 401
        data = response.json()
        assert "invalid" in data["detail"].lower() or "token" in data["detail"].lower()
    
    @pytest.mark.auth
    def test_get_current_user_expired_token(self, test_client: TestClient, expired_token: str):
        """Test getting current user with expired token returns 401."""
        headers = {"Authorization": f"Bearer {expired_token}"}
        response = test_client.get("/api/v1/auth/me", headers=headers)
        
        assert response.status_code == 401
        data = response.json()
        assert "expired" in data["detail"].lower() or "invalid" in data["detail"].lower()
    
    @pytest.mark.auth
    def test_get_current_user_malformed_header(self, test_client: TestClient, auth_token: str):
        """Test getting current user with malformed auth header returns 401."""
        # Missing 'Bearer' prefix
        headers = {"Authorization": auth_token}
        response = test_client.get("/api/v1/auth/me", headers=headers)
        
        assert response.status_code == 401
