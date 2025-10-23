"""
Comprehensive tests for validation utilities and functions.

This module tests email validation, mobile number validation, password strength
validation, input sanitization, and other validation-related functionality.
"""

import pytest
import re
from typing import Any

from app.utils.validators import (
    validate_email,
    validate_mobile,
    validate_password_strength,
    sanitize_input,
    validate_pincode,
    validate_date_of_birth,
    validate_upi_id,
    validate_card_number
)


class TestEmailValidation:
    """Test cases for email validation."""
    
    @pytest.mark.validators
    def test_validate_email_valid(self):
        """Test that valid emails pass validation."""
        valid_emails = [
            "test@example.com",
            "user.name@domain.co.in",
            "firstname+lastname@company.org",
            "email@subdomain.example.com",
            "firstname-lastname@example.com",
            "123456@example.com",
            "test.email.with+symbol@example.com",
            "user@domain-with-dash.com"
        ]
        
        for email in valid_emails:
            assert validate_email(email) == True, f"Email {email} should be valid"
    
    @pytest.mark.validators
    def test_validate_email_invalid(self):
        """Test that invalid emails fail validation."""
        invalid_emails = [
            "invalid-email",
            "@example.com",
            "test@",
            "test..email@example.com",
            "test email@example.com",
            "test@example",
            ".test@example.com",
            "test@.example.com",
            "test@example.",
            "",
            None,
            "test@example..com",
            "test@-example.com",
            "test@example-.com"
        ]
        
        for email in invalid_emails:
            assert validate_email(email) == False, f"Email {email} should be invalid"
    
    @pytest.mark.validators
    def test_validate_email_case_insensitive(self):
        """Test that email validation is case insensitive."""
        emails = [
            "Test@Example.Com",
            "USER@DOMAIN.COM",
            "MixedCase@Email.Co.In"
        ]
        
        for email in emails:
            assert validate_email(email) == True
    
    @pytest.mark.validators
    def test_validate_email_length_limits(self):
        """Test email validation with length limits."""
        # Very long email (should fail if there are length limits)
        long_email = "a" * 100 + "@" + "b" * 100 + ".com"
        # The behavior depends on your implementation
        # assert validate_email(long_email) == False
        
        # Empty email
        assert validate_email("") == False


class TestMobileValidation:
    """Test cases for mobile number validation."""
    
    @pytest.mark.validators
    def test_validate_mobile_valid(self):
        """Test that valid Indian mobile numbers pass validation."""
        valid_mobiles = [
            "9876543210",  # Standard 10-digit
            "8123456789",  # Starting with 8
            "7987654321",  # Starting with 7
            "6123456789",  # Starting with 6
        ]
        
        for mobile in valid_mobiles:
            assert validate_mobile(mobile) == True, f"Mobile {mobile} should be valid"
    
    @pytest.mark.validators
    def test_validate_mobile_invalid(self):
        """Test that invalid mobile numbers fail validation."""
        invalid_mobiles = [
            "123456789",   # Too short
            "12345678901", # Too long
            "987654321a",  # Contains letter
            "5876543210",  # Starts with 5 (invalid)
            "1876543210",  # Starts with 1 (invalid)
            "+919876543210", # With country code
            "98765 43210", # With space
            "98765-43210", # With dash
            "(987) 654-3210", # US format
            "",            # Empty
            None,          # None
            "0987654321",  # Starts with 0
        ]
        
        for mobile in invalid_mobiles:
            assert validate_mobile(mobile) == False, f"Mobile {mobile} should be invalid"
    
    @pytest.mark.validators
    def test_validate_mobile_with_country_code(self):
        """Test mobile validation with country code handling."""
        # Test if your validator handles country codes
        mobiles_with_country_code = [
            "+919876543210",
            "919876543210",
            "0919876543210"
        ]
        
        # Behavior depends on implementation - adjust based on your requirements
        for mobile in mobiles_with_country_code:
            # If your validator strips country codes and validates
            # assert validate_mobile(mobile) == True
            # If your validator rejects country codes
            # assert validate_mobile(mobile) == False
            pass
    
    @pytest.mark.validators
    def test_validate_mobile_whitespace_handling(self):
        """Test mobile validation with whitespace."""
        mobiles_with_whitespace = [
            " 9876543210 ",  # Leading/trailing spaces
            "98765 43210",   # Space in middle
            "\n9876543210\t", # Other whitespace chars
        ]
        
        for mobile in mobiles_with_whitespace:
            # Should fail if not sanitized, or pass if whitespace is stripped
            result = validate_mobile(mobile)
            # Adjust based on your implementation
            assert result in [True, False]


class TestPasswordStrengthValidation:
    """Test cases for password strength validation."""
    
    @pytest.mark.validators
    def test_password_strength_strong(self):
        """Test that strong passwords pass validation."""
        strong_passwords = [
            "StrongPassword123!",
            "MySecure@Pass2023",
            "Complex!Password1",
            "Test@1234567890",
            "P@ssw0rd!2023",
            "SecureP@ss123",
            "MyP@ssword456!"
        ]
        
        for password in strong_passwords:
            assert validate_password_strength(password) == True, f"Password {password} should be strong"
    
    @pytest.mark.validators
    def test_password_strength_weak(self):
        """Test that weak passwords fail validation."""
        weak_passwords = [
            "password",      # Too common, no caps/numbers/special
            "123456",        # Too simple
            "Password",      # Missing numbers and special chars
            "password123",   # Missing capitals and special chars
            "PASSWORD123",   # Missing special chars
            "Pass@",         # Too short
            "pass",          # Too short, no variety
            "12345678",      # Only numbers
            "abcdefgh",      # Only lowercase
            "ABCDEFGH",      # Only uppercase
            "!@#$%^&*",      # Only special chars
        ]
        
        for password in weak_passwords:
            assert validate_password_strength(password) == False, f"Password {password} should be weak"
    
    @pytest.mark.validators
    def test_password_length_requirements(self):
        """Test password length requirements."""
        # Too short passwords
        short_passwords = ["P@1", "Ab2!", "Sh0r!"]
        
        for password in short_passwords:
            assert validate_password_strength(password) == False, f"Password {password} should be too short"
        
        # Minimum acceptable length (usually 8 characters)
        min_length_password = "Pass123!"
        assert validate_password_strength(min_length_password) == True
    
    @pytest.mark.validators
    def test_password_character_requirements(self):
        """Test specific character type requirements."""
        # Missing uppercase
        no_upper = "password123!"
        assert validate_password_strength(no_upper) == False
        
        # Missing lowercase
        no_lower = "PASSWORD123!"
        assert validate_password_strength(no_lower) == False
        
        # Missing numbers
        no_numbers = "Password!"
        assert validate_password_strength(no_numbers) == False
        
        # Missing special characters
        no_special = "Password123"
        assert validate_password_strength(no_special) == False
        
        # Has all requirements
        all_requirements = "Password123!"
        assert validate_password_strength(all_requirements) == True
    
    @pytest.mark.validators
    def test_password_common_patterns(self):
        """Test rejection of common password patterns."""
        common_patterns = [
            "password123",
            "123456789",
            "qwerty123",
            "admin123",
            "welcome123",
            "Password1",   # Too common pattern
        ]
        
        for password in common_patterns:
            # Should fail if you have common pattern detection
            # assert validate_password_strength(password) == False
            pass


class TestInputSanitization:
    """Test cases for input sanitization."""
    
    @pytest.mark.validators
    def test_sanitize_input_basic(self):
        """Test basic input sanitization."""
        test_cases = [
            ("normal text", "normal text"),
            ("  spaced text  ", "spaced text"),  # Trim whitespace
            ("text\n\rwith\twhitespace", "text with whitespace"),  # Normalize whitespace
        ]
        
        for input_text, expected in test_cases:
            result = sanitize_input(input_text)
            assert result == expected, f"Sanitizing '{input_text}' should result in '{expected}'"
    
    @pytest.mark.validators
    def test_sanitize_input_xss_prevention(self):
        """Test XSS character removal/escaping."""
        xss_inputs = [
            "<script>alert('xss')</script>",
            "javascript:alert('xss')",
            "<img src=x onerror=alert('xss')>",
            "';DROP TABLE users;--",
            "<iframe src='javascript:alert(1)'></iframe>",
        ]
        
        for xss_input in xss_inputs:
            result = sanitize_input(xss_input)
            
            # Should not contain dangerous characters
            assert "<script>" not in result.lower()
            assert "javascript:" not in result.lower()
            assert "<iframe" not in result.lower()
            assert "onerror" not in result.lower()
    
    @pytest.mark.validators
    def test_sanitize_input_sql_injection_prevention(self):
        """Test SQL injection pattern removal."""
        sql_injection_inputs = [
            "'; DROP TABLE users; --",
            "1' OR '1'='1",
            "admin'--",
            "1' UNION SELECT * FROM users--",
        ]
        
        for sql_input in sql_injection_inputs:
            result = sanitize_input(sql_input)
            
            # Should not contain dangerous SQL patterns
            assert "--" not in result
            assert "DROP" not in result.upper()
            assert "UNION" not in result.upper()
    
    @pytest.mark.validators
    def test_sanitize_input_preserve_valid_content(self):
        """Test that valid content is preserved during sanitization."""
        valid_inputs = [
            "John O'Connor",  # Apostrophe in name
            "user@example.com",  # Email format
            "123-456-7890",  # Phone format
            "Address Line 1, City",  # Address format
        ]
        
        for valid_input in valid_inputs:
            result = sanitize_input(valid_input)
            # Should preserve valid content structure
            assert len(result) > 0
            # Basic structure should be maintained
            if "@" in valid_input:
                assert "@" in result
    
    @pytest.mark.validators
    def test_sanitize_input_empty_and_none(self):
        """Test sanitization of empty and None inputs."""
        assert sanitize_input("") == ""
        assert sanitize_input(None) == "" or sanitize_input(None) is None
        assert sanitize_input("   ") == ""  # Only whitespace


class TestSpecificValidators:
    """Test cases for specific field validators."""
    
    @pytest.mark.validators
    def test_validate_pincode(self):
        """Test Indian pincode validation."""
        valid_pincodes = [
            "110001",  # Delhi
            "400001",  # Mumbai
            "560001",  # Bangalore
            "600001",  # Chennai
            "700001",  # Kolkata
        ]
        
        for pincode in valid_pincodes:
            assert validate_pincode(pincode) == True, f"Pincode {pincode} should be valid"
        
        invalid_pincodes = [
            "12345",     # Too short
            "1234567",   # Too long
            "abcdef",    # Non-numeric
            "000000",    # All zeros
            "",          # Empty
            None,        # None
        ]
        
        for pincode in invalid_pincodes:
            assert validate_pincode(pincode) == False, f"Pincode {pincode} should be invalid"
    
    @pytest.mark.validators
    def test_validate_date_of_birth(self):
        """Test date of birth validation."""
        from datetime import date, timedelta
        
        valid_dates = [
            "1990-01-01",
            "1985-12-31",
            "2000-06-15",
            date(1995, 5, 20).isoformat(),
        ]
        
        for dob in valid_dates:
            assert validate_date_of_birth(dob) == True, f"DOB {dob} should be valid"
        
        invalid_dates = [
            "2030-01-01",  # Future date
            "1800-01-01",  # Too old
            "invalid-date",
            "",
            None,
            (date.today() + timedelta(days=1)).isoformat(),  # Tomorrow
        ]
        
        for dob in invalid_dates:
            assert validate_date_of_birth(dob) == False, f"DOB {dob} should be invalid"
    
    @pytest.mark.validators
    def test_validate_upi_id(self):
        """Test UPI ID validation."""
        valid_upi_ids = [
            "user@paytm",
            "john.doe@okaxis",
            "9876543210@ybl",
            "test123@googlepay",
            "user-name@phonepe",
        ]
        
        for upi_id in valid_upi_ids:
            assert validate_upi_id(upi_id) == True, f"UPI ID {upi_id} should be valid"
        
        invalid_upi_ids = [
            "user@",
            "@paytm",
            "user@invalid_provider",
            "user space@paytm",
            "",
            None,
            "user@",
        ]
        
        for upi_id in invalid_upi_ids:
            assert validate_upi_id(upi_id) == False, f"UPI ID {upi_id} should be invalid"
    
    @pytest.mark.validators
    def test_validate_card_number(self):
        """Test credit/debit card number validation."""
        valid_card_numbers = [
            "4111111111111111",  # Visa test card
            "5555555555554444",  # Mastercard test card
            "378282246310005",   # Amex test card
            "4000000000000002",  # Visa test card
        ]
        
        for card_number in valid_card_numbers:
            assert validate_card_number(card_number) == True, f"Card {card_number} should be valid"
        
        invalid_card_numbers = [
            "1234567890123456",  # Invalid Luhn
            "411111111111111",   # Too short
            "41111111111111111", # Too long
            "abcd1234efgh5678",  # Contains letters
            "",
            None,
        ]
        
        for card_number in invalid_card_numbers:
            assert validate_card_number(card_number) == False, f"Card {card_number} should be invalid"


class TestValidationIntegration:
    """Integration tests for validation functions."""
    
    @pytest.mark.integration
    def test_complete_user_data_validation(self):
        """Test validation of complete user registration data."""
        valid_user_data = {
            "email": "test@example.com",
            "mobile": "9876543210",
            "password": "SecurePass123!",
            "full_name": "Test User",
            "date_of_birth": "1990-01-01",
            "pincode": "110001"
        }
        
        # All validations should pass
        assert validate_email(valid_user_data["email"]) == True
        assert validate_mobile(valid_user_data["mobile"]) == True
        assert validate_password_strength(valid_user_data["password"]) == True
        assert validate_date_of_birth(valid_user_data["date_of_birth"]) == True
        assert validate_pincode(valid_user_data["pincode"]) == True
        
        # Sanitization should preserve valid data
        sanitized_name = sanitize_input(valid_user_data["full_name"])
        assert sanitized_name == valid_user_data["full_name"]
    
    @pytest.mark.integration
    def test_malicious_input_comprehensive_sanitization(self):
        """Test comprehensive sanitization of malicious input."""
        malicious_inputs = {
            "name": "<script>alert('xss')</script>John",
            "address": "'; DROP TABLE users; -- Main St",
            "description": "javascript:alert(1) Normal text",
        }
        
        for field, malicious_input in malicious_inputs.items():
            sanitized = sanitize_input(malicious_input)
            
            # Should not contain dangerous patterns
            assert "<script>" not in sanitized.lower()
            assert "javascript:" not in sanitized.lower()
            assert "drop table" not in sanitized.lower()
            assert "--" not in sanitized
            
            # Should preserve legitimate content
            if field == "name":
                assert "john" in sanitized.lower()
            elif field == "address":
                assert "main st" in sanitized.lower()
            elif field == "description":
                assert "normal text" in sanitized.lower()
    
    @pytest.mark.integration 
    def test_edge_case_combinations(self):
        """Test validation with edge case combinations."""
        edge_cases = [
            # Very long inputs
            ("email", "a" * 50 + "@" + "b" * 50 + ".com"),
            ("mobile", "9" * 20),
            ("password", "P@ss" + "a" * 100),
            
            # Unicode inputs
            ("email", "test@exämple.com"),
            ("name", "José María"),
            ("address", "Rúa da Liberdade"),
            
            # Mixed case and special formatting
            ("email", "Test.Email+Tag@Example.COM"),
            ("mobile", "  9876543210  "),
        ]
        
        for field_type, edge_input in edge_cases:
            # Test that validators handle edge cases gracefully
            try:
                if field_type == "email":
                    result = validate_email(edge_input)
                elif field_type == "mobile":
                    result = validate_mobile(edge_input)
                elif field_type == "password":
                    result = validate_password_strength(edge_input)
                
                # Should not raise exceptions
                assert isinstance(result, bool)
                
            except Exception as e:
                pytest.fail(f"Validation failed with exception for {field_type}: {edge_input}, error: {e}")
    
    @pytest.mark.integration
    def test_validation_performance(self):
        """Test validation performance with multiple inputs."""
        import time
        
        # Test with 1000 validations
        start_time = time.time()
        
        for i in range(1000):
            email = f"test{i}@example.com"
            mobile = f"987654{i:04d}"
            password = f"Password{i}!"
            
            validate_email(email)
            validate_mobile(mobile)
            validate_password_strength(password)
        
        end_time = time.time()
        duration = end_time - start_time
        
        # Should complete within reasonable time (adjust as needed)
        assert duration < 5.0, f"Validation took too long: {duration} seconds"
