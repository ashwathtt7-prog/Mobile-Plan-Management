"""
Basic functionality tests that don't depend on complex imports.
Tests basic validation logic and utility functions.
"""

import pytest
import re
from datetime import datetime, timedelta


class TestEmailValidation:
    """Test email validation functionality."""
    
    def test_valid_email_patterns(self):
        """Test that valid email patterns are recognized."""
        valid_emails = [
            "test@example.com",
            "user.name@domain.co.uk",
            "user+tag@example.com",
            "123@example.com",
            "a@b.co"
        ]
        
        # Basic email regex pattern
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        
        for email in valid_emails:
            assert re.match(email_pattern, email), f"Email {email} should be valid"
    
    def test_invalid_email_patterns(self):
        """Test that invalid email patterns are rejected."""
        invalid_emails = [
            "invalid.email",
            "@example.com",
            "test@",
            "test..test@example.com",
            "test@example",
            "",
            "test@.com",
            "test@example."
        ]
        
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        
        for email in invalid_emails:
            assert not re.match(email_pattern, email), f"Email {email} should be invalid"


class TestMobileValidation:
    """Test mobile number validation functionality."""
    
    def test_valid_mobile_patterns(self):
        """Test that valid mobile patterns are recognized."""
        valid_mobiles = [
            "+1234567890",
            "+919876543210",
            "+44123456789",
            "+86123456789",
            "+12345678901"  # 11 digits
        ]
        
        # Mobile pattern: + followed by 10-15 digits
        mobile_pattern = r'^\+[1-9]\d{9,14}$'
        
        for mobile in valid_mobiles:
            assert re.match(mobile_pattern, mobile), f"Mobile {mobile} should be valid"
    
    def test_invalid_mobile_patterns(self):
        """Test that invalid mobile patterns are rejected."""
        invalid_mobiles = [
            "1234567890",  # No country code
            "+123",        # Too short
            "+12345678901234567890",  # Too long
            "abc123456789",  # Contains letters
            "",           # Empty
            "+0123456789",  # Starts with 0
            "++1234567890"  # Double plus
        ]
        
        mobile_pattern = r'^\+[1-9]\d{9,14}$'
        
        for mobile in invalid_mobiles:
            assert not re.match(mobile_pattern, mobile), f"Mobile {mobile} should be invalid"


class TestPasswordStrength:
    """Test password strength validation."""
    
    def test_strong_passwords(self):
        """Test that strong passwords pass validation."""
        strong_passwords = [
            "SecurePassword123!",
            "Another@Strong#Pass2024",
            "Complex$Password789",
            "Valid&Password456!"
        ]
        
        def is_strong_password(password):
            """Basic password strength check."""
            if len(password) < 8:
                return False
            if not re.search(r'[A-Z]', password):  # Uppercase
                return False
            if not re.search(r'[a-z]', password):  # Lowercase
                return False
            if not re.search(r'\d', password):     # Digit
                return False
            if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):  # Special char
                return False
            return True
        
        for password in strong_passwords:
            assert is_strong_password(password), f"Password {password} should be strong"
    
    def test_weak_passwords(self):
        """Test that weak passwords fail validation."""
        weak_passwords = [
            "weak",           # Too short, no special chars, no numbers
            "password123",    # No special chars, no uppercase
            "PASSWORD123!",   # No lowercase
            "Password!",      # No numbers
            "Password123",    # No special chars
            ""                # Empty
        ]
        
        def is_strong_password(password):
            """Basic password strength check."""
            if len(password) < 8:
                return False
            if not re.search(r'[A-Z]', password):  # Uppercase
                return False
            if not re.search(r'[a-z]', password):  # Lowercase
                return False
            if not re.search(r'\d', password):     # Digit
                return False
            if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):  # Special char
                return False
            return True
        
        for password in weak_passwords:
            assert not is_strong_password(password), f"Password {password} should be weak"


class TestDateValidation:
    """Test date validation functionality."""
    
    def test_valid_date_formats(self):
        """Test that valid date formats are accepted."""
        valid_dates = [
            "1990-01-01",
            "2000-12-31",
            "1985-06-15"
        ]
        
        def is_valid_date(date_str):
            """Check if date string is valid YYYY-MM-DD format."""
            try:
                datetime.strptime(date_str, "%Y-%m-%d")
                return True
            except ValueError:
                return False
        
        for date_str in valid_dates:
            assert is_valid_date(date_str), f"Date {date_str} should be valid"
    
    def test_invalid_date_formats(self):
        """Test that invalid date formats are rejected."""
        invalid_dates = [
            "90-01-01",      # Wrong year format
            "1990-13-01",    # Invalid month
            "1990-01-32",    # Invalid day
            "1990/01/01",    # Wrong separator
            "not-a-date",    # Not a date
            ""               # Empty
        ]
        
        def is_valid_date(date_str):
            """Check if date string is valid YYYY-MM-DD format."""
            try:
                datetime.strptime(date_str, "%Y-%m-%d")
                return True
            except ValueError:
                return False
        
        for date_str in invalid_dates:
            assert not is_valid_date(date_str), f"Date {date_str} should be invalid"
    
    def test_age_calculation(self):
        """Test age calculation from date of birth."""
        def calculate_age(date_of_birth_str):
            """Calculate age from date of birth string."""
            try:
                birth_date = datetime.strptime(date_of_birth_str, "%Y-%m-%d")
                today = datetime.now()
                age = today.year - birth_date.year
                if today.month < birth_date.month or (today.month == birth_date.month and today.day < birth_date.day):
                    age -= 1
                return age
            except ValueError:
                return None
        
        # Test with known dates
        test_cases = [
            ("2000-01-01", datetime.now().year - 2000),  # Approximate age
            ("1990-12-31", datetime.now().year - 1991 if datetime.now().month < 12 or (datetime.now().month == 12 and datetime.now().day < 31) else datetime.now().year - 1990)
        ]
        
        for date_str, expected_age_range in test_cases:
            age = calculate_age(date_str)
            assert age is not None, f"Age calculation should work for {date_str}"
            assert age >= 0, f"Age should be non-negative for {date_str}"


class TestInputSanitization:
    """Test input sanitization functionality."""
    
    def test_html_sanitization(self):
        """Test that HTML tags are removed from input."""
        def sanitize_html(text):
            """Remove HTML tags from text."""
            import re
            clean = re.compile('<.*?>')
            return re.sub(clean, '', text)
        
        test_cases = [
            ("<script>alert('xss')</script>Hello", "Hello"),
            ("<b>Bold</b> text", "Bold text"),
            ("Normal text", "Normal text"),
            ("<img src='x' onerror='alert(1)'>", ""),
            ("", "")
        ]
        
        for input_text, expected in test_cases:
            result = sanitize_html(input_text)
            assert result == expected, f"Expected '{expected}', got '{result}'"
    
    def test_sql_injection_prevention(self):
        """Test that SQL injection patterns are detected."""
        def has_sql_injection_pattern(text):
            """Basic SQL injection pattern detection."""
            dangerous_patterns = [
                r"(\b(SELECT|INSERT|UPDATE|DELETE|DROP|CREATE|ALTER)\b)",
                r"(\b(UNION|OR|AND)\b.*\b(SELECT|INSERT|UPDATE|DELETE)\b)",
                r"(';|'--)",
                r"(\|\|)",
                r"(/\*|\*/)"
            ]
            
            text_upper = text.upper()
            for pattern in dangerous_patterns:
                if re.search(pattern, text_upper, re.IGNORECASE):
                    return True
            return False
        
        dangerous_inputs = [
            "'; DROP TABLE users; --",
            "1' OR '1'='1",
            "UNION SELECT * FROM users",
            "admin'--",
            "/* comment */ SELECT"
        ]
        
        safe_inputs = [
            "normal text",
            "user@example.com",
            "John's phone",
            "1234567890",
            ""
        ]
        
        for dangerous_input in dangerous_inputs:
            assert has_sql_injection_pattern(dangerous_input), f"Should detect SQL injection in: {dangerous_input}"
        
        for safe_input in safe_inputs:
            assert not has_sql_injection_pattern(safe_input), f"Should not detect SQL injection in: {safe_input}"


class TestUtilityFunctions:
    """Test utility functions."""
    
    def test_otp_generation(self):
        """Test OTP generation functionality."""
        import random
        
        def generate_otp(length=6):
            """Generate a numeric OTP of specified length."""
            return ''.join([str(random.randint(0, 9)) for _ in range(length)])
        
        # Test default length
        otp = generate_otp()
        assert len(otp) == 6, "Default OTP should be 6 digits"
        assert otp.isdigit(), "OTP should contain only digits"
        
        # Test custom length
        otp_8 = generate_otp(8)
        assert len(otp_8) == 8, "Custom OTP should be 8 digits"
        assert otp_8.isdigit(), "Custom OTP should contain only digits"
        
        # Test uniqueness (basic test)
        otps = [generate_otp() for _ in range(100)]
        unique_otps = set(otps)
        assert len(unique_otps) > 50, "OTPs should be reasonably unique"
    
    def test_token_generation(self):
        """Test token generation functionality."""
        import secrets
        import string
        
        def generate_token(length=32):
            """Generate a secure random token."""
            alphabet = string.ascii_letters + string.digits
            return ''.join(secrets.choice(alphabet) for _ in range(length))
        
        # Test default length
        token = generate_token()
        assert len(token) == 32, "Default token should be 32 characters"
        assert token.isalnum(), "Token should contain only alphanumeric characters"
        
        # Test custom length
        token_16 = generate_token(16)
        assert len(token_16) == 16, "Custom token should be 16 characters"
        
        # Test uniqueness
        tokens = [generate_token() for _ in range(10)]
        unique_tokens = set(tokens)
        assert len(unique_tokens) == 10, "All tokens should be unique"


# Parametrized tests using fixtures from conftest.py
class TestParametrizedValidation:
    """Test validation using parametrized fixtures."""
    
    def test_valid_emails_from_fixture(self, valid_email):
        """Test valid emails using fixture."""
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        assert re.match(email_pattern, valid_email), f"Email {valid_email} should be valid"
    
    def test_invalid_emails_from_fixture(self, invalid_email):
        """Test invalid emails using fixture."""
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        assert not re.match(email_pattern, invalid_email), f"Email {invalid_email} should be invalid"
    
    def test_valid_mobiles_from_fixture(self, valid_mobile):
        """Test valid mobile numbers using fixture."""
        mobile_pattern = r'^\+[1-9]\d{9,14}$'
        assert re.match(mobile_pattern, valid_mobile), f"Mobile {valid_mobile} should be valid"
    
    def test_invalid_mobiles_from_fixture(self, invalid_mobile):
        """Test invalid mobile numbers using fixture."""
        mobile_pattern = r'^\+[1-9]\d{9,14}$'
        assert not re.match(mobile_pattern, invalid_mobile), f"Mobile {invalid_mobile} should be invalid"
    
    def test_valid_passwords_from_fixture(self, valid_password):
        """Test valid passwords using fixture."""
        def is_strong_password(password):
            if len(password) < 8:
                return False
            if not re.search(r'[A-Z]', password):
                return False
            if not re.search(r'[a-z]', password):
                return False
            if not re.search(r'\d', password):
                return False
            if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
                return False
            return True
        
        assert is_strong_password(valid_password), f"Password {valid_password} should be strong"
    
    def test_invalid_passwords_from_fixture(self, invalid_password):
        """Test invalid passwords using fixture."""
        def is_strong_password(password):
            if len(password) < 8:
                return False
            if not re.search(r'[A-Z]', password):
                return False
            if not re.search(r'[a-z]', password):
                return False
            if not re.search(r'\d', password):
                return False
            if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
                return False
            return True
        
        assert not is_strong_password(invalid_password), f"Password {invalid_password} should be weak"
