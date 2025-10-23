"""
Test-specific password hashing utilities.

This module provides password hashing that works around bcrypt testing issues.
"""

import hashlib
import secrets

def hash_password_for_test(password: str) -> str:
    """Hash password for testing using a simple approach."""
    # Use SHA256 with salt for testing
    salt = "test_salt_123"
    return hashlib.sha256((password + salt).encode()).hexdigest()

def verify_password_for_test(password: str, hashed: str) -> bool:
    """Verify password for testing."""
    return hash_password_for_test(password) == hashed
