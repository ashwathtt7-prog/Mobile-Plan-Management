"""
Validation utilities for user input validation and sanitization.

This module provides comprehensive validation functions for email, mobile numbers,
passwords, postal codes, and input sanitization for security.
"""

import re
import html
from typing import Tuple


# Regex patterns
EMAIL_PATTERN = re.compile(
    r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
)

# Indian mobile number patterns (10 digits, optional +91 country code)
MOBILE_PATTERN = re.compile(
    r"^(\+91[-\s]?)?[6-9]\d{9}$"
)

# Indian pincode pattern (6 digits)
PINCODE_PATTERN = re.compile(r"^[1-9][0-9]{5}$")

# Password strength requirements
PASSWORD_MIN_LENGTH = 8
UPPERCASE_PATTERN = re.compile(r"[A-Z]")
LOWERCASE_PATTERN = re.compile(r"[a-z]")
DIGIT_PATTERN = re.compile(r"\d")
SPECIAL_CHAR_PATTERN = re.compile(r"[!@#$%^&*()_+\-=\[\]{};':\"\\|,.<>\/?]")

# XSS patterns to remove
XSS_PATTERNS = [
    re.compile(r"<script[^>]*>.*?</script>", re.IGNORECASE | re.DOTALL),
    re.compile(r"javascript:", re.IGNORECASE),
    re.compile(r"on\w+\s*=", re.IGNORECASE),
    re.compile(r"<iframe[^>]*>.*?</iframe>", re.IGNORECASE | re.DOTALL),
    re.compile(r"<object[^>]*>.*?</object>", re.IGNORECASE | re.DOTALL),
    re.compile(r"<embed[^>]*>", re.IGNORECASE),
]


def validate_email(email: str) -> bool:
    """
    Validate email address format using regex.
    
    Args:
        email (str): Email address to validate
        
    Returns:
        bool: True if email format is valid, False otherwise
        
    Example:
        >>> validate_email("user@example.com")
        True
        >>> validate_email("invalid-email")
        False
        >>> validate_email("user@domain.co.in")
        True
    """
    if not email or not isinstance(email, str):
        return False
    
    email = email.strip().lower()
    return bool(EMAIL_PATTERN.match(email))


def validate_mobile(mobile: str) -> bool:
    """
    Validate Indian mobile number format.
    Accepts 10-digit numbers and numbers with +91 country code.
    
    Args:
        mobile (str): Mobile number to validate
        
    Returns:
        bool: True if mobile format is valid, False otherwise
        
    Example:
        >>> validate_mobile("9876543210")
        True
        >>> validate_mobile("+91 9876543210")
        True
        >>> validate_mobile("+91-9876543210")
        True
        >>> validate_mobile("1234567890")  # Doesn't start with 6-9
        False
        >>> validate_mobile("98765432")  # Too short
        False
    """
    if not mobile or not isinstance(mobile, str):
        return False
    
    # Remove spaces and normalize
    mobile = mobile.strip().replace(" ", "").replace("-", "")
    return bool(MOBILE_PATTERN.match(mobile))


def validate_password_strength(password: str) -> Tuple[bool, str]:
    """
    Validate password strength based on security requirements.
    
    Requirements:
    - Minimum 8 characters
    - At least one uppercase letter
    - At least one lowercase letter
    - At least one digit
    - At least one special character
    
    Args:
        password (str): Password to validate
        
    Returns:
        Tuple[bool, str]: (is_valid, error_message)
        
    Example:
        >>> valid, msg = validate_password_strength("Password123!")
        >>> valid
        True
        >>> valid, msg = validate_password_strength("weak")
        >>> valid
        False
        >>> "8 characters" in msg
        True
    """
    if not password or not isinstance(password, str):
        return False, "Password is required"
    
    errors = []
    
    # Check minimum length
    if len(password) < PASSWORD_MIN_LENGTH:
        errors.append(f"at least {PASSWORD_MIN_LENGTH} characters")
    
    # Check for uppercase letter
    if not UPPERCASE_PATTERN.search(password):
        errors.append("at least one uppercase letter")
    
    # Check for lowercase letter
    if not LOWERCASE_PATTERN.search(password):
        errors.append("at least one lowercase letter")
    
    # Check for digit
    if not DIGIT_PATTERN.search(password):
        errors.append("at least one digit")
    
    # Check for special character
    if not SPECIAL_CHAR_PATTERN.search(password):
        errors.append("at least one special character (!@#$%^&*()_+-=[]{}|;':\",./<>?)")
    
    if errors:
        error_message = f"Password must contain {', '.join(errors)}"
        return False, error_message
    
    return True, "Password is strong"


def validate_pincode(pincode: str) -> bool:
    """
    Validate Indian postal code (PIN code) format.
    Must be 6 digits and cannot start with 0.
    
    Args:
        pincode (str): PIN code to validate
        
    Returns:
        bool: True if PIN code format is valid, False otherwise
        
    Example:
        >>> validate_pincode("110001")  # Delhi
        True
        >>> validate_pincode("400001")  # Mumbai
        True
        >>> validate_pincode("012345")  # Starts with 0
        False
        >>> validate_pincode("12345")   # Too short
        False
    """
    if not pincode or not isinstance(pincode, str):
        return False
    
    pincode = pincode.strip()
    return bool(PINCODE_PATTERN.match(pincode))


def sanitize_input(text: str) -> str:
    """
    Sanitize user input to prevent XSS attacks and normalize whitespace.
    
    Args:
        text (str): Text to sanitize
        
    Returns:
        str: Sanitized text with XSS patterns removed and whitespace normalized
        
    Example:
        >>> sanitize_input("<script>alert('xss')</script>Hello")
        'Hello'
        >>> sanitize_input("  Multiple   spaces  ")
        'Multiple spaces'
        >>> sanitize_input("Normal text")
        'Normal text'
    """
    if not text or not isinstance(text, str):
        return ""
    
    # HTML decode first
    text = html.unescape(text)
    
    # Remove XSS patterns
    for pattern in XSS_PATTERNS:
        text = pattern.sub("", text)
    
    # HTML encode to prevent any remaining issues
    text = html.escape(text)
    
    # Normalize whitespace
    text = re.sub(r"\s+", " ", text.strip())
    
    return text


def normalize_mobile(mobile: str) -> str:
    """
    Normalize mobile number to standard format (remove country code and formatting).
    
    Args:
        mobile (str): Mobile number to normalize
        
    Returns:
        str: Normalized 10-digit mobile number
        
    Example:
        >>> normalize_mobile("+91 9876543210")
        '9876543210'
        >>> normalize_mobile("+91-98765-43210")
        '9876543210'
        >>> normalize_mobile("9876543210")
        '9876543210'
    """
    if not mobile or not isinstance(mobile, str):
        return ""
    
    # Remove all non-digit characters
    digits_only = re.sub(r"\D", "", mobile)
    
    # If starts with 91 (country code), remove it
    if digits_only.startswith("91") and len(digits_only) == 12:
        digits_only = digits_only[2:]
    
    return digits_only


def normalize_email(email: str) -> str:
    """
    Normalize email address (lowercase and trim).
    
    Args:
        email (str): Email address to normalize
        
    Returns:
        str: Normalized email address
        
    Example:
        >>> normalize_email("  USER@EXAMPLE.COM  ")
        'user@example.com'
    """
    if not email or not isinstance(email, str):
        return ""
    
    return email.strip().lower()
