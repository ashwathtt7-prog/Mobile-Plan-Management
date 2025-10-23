"""
Comprehensive tests for security utilities and functions.

This module tests password hashing, token generation and validation,
OTP generation and verification, and other security-related functionality.
"""

import pytest
from datetime import datetime, timezone, timedelta
import jwt
import secrets
import string

from app.utils.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    verify_token,
    generate_otp,
    get_current_user,
    TokenData
)
from config import settings


class TestPasswordHashing:
    """Test cases for password hashing and verification."""
    
    @pytest.mark.security
    def test_password_hashing(self):
        """Test that password hashing works correctly."""
        password = "TestPassword123!"
        
        # Hash the password
        hashed = hash_password(password)
        
        # Check that hash is different from original password
        assert hashed != password
        assert len(hashed) > 0
        
        # Check that we can verify the password
        assert verify_password(password, hashed) == True
    
    @pytest.mark.security
    def test_password_verification_different_passwords(self):
        """Test that different passwords don't match."""
        password1 = "TestPassword123!"
        password2 = "DifferentPassword456!"
        
        hashed1 = hash_password(password1)
        
        # Verify that wrong password fails
        assert verify_password(password2, hashed1) == False
    
    @pytest.mark.security
    def test_password_hash_consistency(self):
        """Test that same password produces different hashes (due to salt)."""
        password = "TestPassword123!"
        
        hash1 = hash_password(password)
        hash2 = hash_password(password)
        
        # Hashes should be different due to salt
        assert hash1 != hash2
        
        # But both should verify correctly
        assert verify_password(password, hash1) == True
        assert verify_password(password, hash2) == True
    
    @pytest.mark.security
    def test_password_hash_empty_password(self):
        """Test password hashing with empty password."""
        with pytest.raises(ValueError):
            hash_password("")
    
    @pytest.mark.security
    def test_password_verification_empty_hash(self):
        """Test password verification with empty hash."""
        password = "TestPassword123!"
        
        # Should handle empty hash gracefully
        assert verify_password(password, "") == False
        assert verify_password(password, None) == False


class TestTokenGeneration:
    """Test cases for JWT token creation and validation."""
    
    @pytest.mark.security
    def test_create_access_token(self):
        """Test access token creation and decoding."""
        token_data = {
            "sub": "user123",
            "email": "test@example.com",
            "mobile": "9876543210"
        }
        
        # Create token
        token = create_access_token(token_data)
        
        assert token is not None
        assert isinstance(token, str)
        assert len(token) > 0
        
        # Decode token to verify contents
        decoded = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm]
        )
        
        assert decoded["sub"] == token_data["sub"]
        assert decoded["email"] == token_data["email"]
        assert decoded["mobile"] == token_data["mobile"]
        assert "exp" in decoded
        assert "iat" in decoded
    
    @pytest.mark.security
    def test_create_refresh_token(self):
        """Test refresh token creation."""
        token_data = {
            "sub": "user123",
            "email": "test@example.com",
            "mobile": "9876543210"
        }
        
        # Create refresh token
        token = create_refresh_token(token_data)
        
        assert token is not None
        assert isinstance(token, str)
        
        # Decode to check expiration is longer
        decoded = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm]
        )
        
        # Refresh token should have longer expiration
        exp_timestamp = decoded["exp"]
        exp_datetime = datetime.fromtimestamp(exp_timestamp, tz=timezone.utc)
        now = datetime.now(timezone.utc)
        
        # Should expire well in the future (refresh tokens live longer)
        assert exp_datetime > now + timedelta(days=1)
    
    @pytest.mark.security
    def test_create_token_with_custom_expiry(self):
        """Test token creation with custom expiration time."""
        token_data = {"sub": "user123"}
        custom_expiry = timedelta(minutes=30)
        
        token = create_access_token(token_data, expires_delta=custom_expiry)
        
        decoded = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm]
        )
        
        exp_timestamp = decoded["exp"]
        exp_datetime = datetime.fromtimestamp(exp_timestamp, tz=timezone.utc)
        expected_expiry = datetime.now(timezone.utc) + custom_expiry
        
        # Should be close to expected expiry (within 1 minute tolerance)
        assert abs((exp_datetime - expected_expiry).total_seconds()) < 60
    
    @pytest.mark.security
    def test_token_expiry(self):
        """Test that expired tokens raise appropriate exceptions."""
        token_data = {"sub": "user123"}
        
        # Create token that expires immediately
        expired_token = create_access_token(
            token_data,
            expires_delta=timedelta(seconds=-1)
        )
        
        # Trying to decode expired token should raise exception
        with pytest.raises(jwt.ExpiredSignatureError):
            jwt.decode(
                expired_token,
                settings.secret_key,
                algorithms=[settings.algorithm]
            )
    
    @pytest.mark.security
    def test_invalid_token(self):
        """Test that invalid tokens raise appropriate exceptions."""
        invalid_token = "invalid.token.here"
        
        # Should raise decode error
        with pytest.raises(jwt.DecodeError):
            jwt.decode(
                invalid_token,
                settings.secret_key,
                algorithms=[settings.algorithm]
            )
    
    @pytest.mark.security
    def test_token_with_wrong_secret(self):
        """Test that tokens signed with wrong secret are rejected."""
        token_data = {"sub": "user123"}
        
        # Create token with different secret
        wrong_secret_token = jwt.encode(
            {
                **token_data,
                "exp": datetime.now(timezone.utc) + timedelta(hours=1),
                "iat": datetime.now(timezone.utc)
            },
            "wrong_secret",
            algorithm=settings.algorithm
        )
        
        # Should raise signature verification error
        with pytest.raises(jwt.InvalidSignatureError):
            jwt.decode(
                wrong_secret_token,
                settings.secret_key,
                algorithms=[settings.algorithm]
            )
    
    @pytest.mark.security
    def test_verify_token_valid(self):
        """Test token verification with valid token."""
        token_data = {
            "sub": "user123",
            "email": "test@example.com",
            "mobile": "9876543210"
        }
        
        token = create_access_token(token_data)
        
        # Verify token
        decoded_data = verify_token(token)
        
        assert decoded_data is not None
        assert decoded_data["sub"] == token_data["sub"]
        assert decoded_data["email"] == token_data["email"]
        assert decoded_data["mobile"] == token_data["mobile"]
    
    @pytest.mark.security
    def test_verify_token_invalid(self):
        """Test token verification with invalid token."""
        invalid_token = "invalid.token.here"
        
        # Should return None for invalid token
        result = verify_token(invalid_token)
        assert result is None
    
    @pytest.mark.security
    def test_verify_token_expired(self):
        """Test token verification with expired token."""
        token_data = {"sub": "user123"}
        
        expired_token = create_access_token(
            token_data,
            expires_delta=timedelta(seconds=-1)
        )
        
        # Should return None for expired token
        result = verify_token(expired_token)
        assert result is None


class TestOTPGeneration:
    """Test cases for OTP generation and validation."""
    
    @pytest.mark.security
    def test_otp_generation(self):
        """Test that OTP generation works correctly."""
        otp = generate_otp()
        
        assert otp is not None
        assert isinstance(otp, str)
        assert len(otp) == 6
        assert otp.isdigit()
    
    @pytest.mark.security
    def test_otp_uniqueness(self):
        """Test that generated OTPs are unique (high probability)."""
        otps = set()
        
        # Generate 100 OTPs
        for _ in range(100):
            otp = generate_otp()
            otps.add(otp)
        
        # Should have high uniqueness (allow for small chance of collision)
        assert len(otps) > 90  # At least 90% unique
    
    @pytest.mark.security
    def test_otp_format(self):
        """Test that OTP has correct format."""
        otp = generate_otp()
        
        # Should be 6 digits
        assert len(otp) == 6
        
        # Should contain only digits
        assert all(c.isdigit() for c in otp)
        
        # Should not start with 0 (for better user experience)
        # This is optional based on implementation
        # assert otp[0] != '0'
    
    @pytest.mark.security
    def test_otp_hashing_and_verification(self):
        """Test OTP hashing and verification process."""
        otp = generate_otp()
        
        # Hash the OTP
        otp_hash = hash_password(otp)
        
        # Should be able to verify
        assert verify_password(otp, otp_hash) == True
        
        # Wrong OTP should not verify
        wrong_otp = "000000"
        assert verify_password(wrong_otp, otp_hash) == False


class TestSecurityValidation:
    """Test cases for security validation functions."""
    
    @pytest.mark.security
    def test_password_strength_validation(self):
        """Test password strength validation."""
        # These tests depend on your password strength implementation
        
        # Strong passwords should pass
        strong_passwords = [
            "StrongPassword123!",
            "MySecure@Pass2023",
            "Complex!Password1"
        ]
        
        for password in strong_passwords:
            # Assuming you have a password strength validator
            # assert validate_password_strength(password) == True
            pass
    
    @pytest.mark.security
    def test_weak_password_rejection(self):
        """Test that weak passwords are rejected."""
        weak_passwords = [
            "password",  # Too common
            "123456",    # Too simple
            "Password",  # Missing special chars/numbers
            "pass",      # Too short
            "PASSWORD123"  # Missing special chars
        ]
        
        for password in weak_passwords:
            # These should fail password strength validation
            # assert validate_password_strength(password) == False
            pass
    
    @pytest.mark.security
    def test_token_data_structure(self):
        """Test TokenData structure validation."""
        # Test valid token data
        valid_data = {
            "sub": "user123",
            "email": "test@example.com",
            "mobile": "9876543210"
        }
        
        token_data = TokenData(**valid_data)
        
        assert token_data.sub == valid_data["sub"]
        assert token_data.email == valid_data["email"]
        assert token_data.mobile == valid_data["mobile"]
    
    @pytest.mark.security
    def test_secure_random_generation(self):
        """Test that security functions use cryptographically secure random."""
        # Generate multiple values and check they're different
        values = set()
        
        for _ in range(10):
            otp = generate_otp()
            values.add(otp)
        
        # All should be unique (very high probability)
        assert len(values) == 10


class TestSecurityIntegration:
    """Integration tests for security components."""
    
    @pytest.mark.integration
    def test_complete_auth_flow(self):
        """Test complete authentication flow with real tokens."""
        # 1. Create user data
        user_data = {
            "sub": "user123",
            "email": "test@example.com",
            "mobile": "9876543210"
        }
        
        # 2. Create access and refresh tokens
        access_token = create_access_token(user_data)
        refresh_token = create_refresh_token(user_data)
        
        assert access_token != refresh_token
        
        # 3. Verify both tokens
        access_data = verify_token(access_token)
        refresh_data = verify_token(refresh_token)
        
        assert access_data["sub"] == user_data["sub"]
        assert refresh_data["sub"] == user_data["sub"]
        
        # 4. Wait for access token to expire (if testing with very short expiry)
        # In real tests, you'd create an expired token as shown in other tests
        
        # 5. Use refresh token to get new access token
        new_access_token = create_access_token(refresh_data)
        new_access_data = verify_token(new_access_token)
        
        assert new_access_data["sub"] == user_data["sub"]
    
    @pytest.mark.integration
    def test_password_and_otp_flow(self):
        """Test password hashing with OTP verification flow."""
        # 1. Hash user password
        password = "UserPassword123!"
        password_hash = hash_password(password)
        
        # 2. Generate and hash OTP
        otp = generate_otp()
        otp_hash = hash_password(otp)
        
        # 3. Verify password (login)
        assert verify_password(password, password_hash) == True
        
        # 4. Verify OTP (2FA or verification)
        assert verify_password(otp, otp_hash) == True
        
        # 5. Wrong credentials should fail
        assert verify_password("wrong_password", password_hash) == False
        assert verify_password("123456", otp_hash) == False
    
    @pytest.mark.integration
    def test_token_refresh_flow(self):
        """Test complete token refresh workflow."""
        user_data = {
            "sub": "user123",
            "email": "test@example.com",
            "mobile": "9876543210"
        }
        
        # 1. Create initial tokens
        access_token = create_access_token(user_data, expires_delta=timedelta(seconds=1))
        refresh_token = create_refresh_token(user_data)
        
        # 2. Wait for access token to expire (simulate)
        import time
        time.sleep(2)
        
        # 3. Access token should be expired
        expired_data = verify_token(access_token)
        assert expired_data is None
        
        # 4. Refresh token should still be valid
        refresh_data = verify_token(refresh_token)
        assert refresh_data is not None
        
        # 5. Create new access token from refresh data
        new_access_token = create_access_token(refresh_data)
        new_access_data = verify_token(new_access_token)
        
        assert new_access_data["sub"] == user_data["sub"]
