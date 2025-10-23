#!/usr/bin/env python3
"""
Test password hashing compatibility between seed script and application.
"""

import sys
import os
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Test our seed script hashing
import hashlib
import secrets

def seed_hash_password(password: str) -> str:
    """Our seed script hashing method."""
    salt = secrets.token_hex(16)
    key = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
    return key.hex() + ":" + salt

def seed_verify_password(password: str, stored_hash: str) -> bool:
    """Verify seed script hashed password."""
    if ":" not in stored_hash:
        return False
    hash_part, salt = stored_hash.split(":", 1)
    key = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
    return key.hex() == hash_part

# Test application hashing
from app.utils.security import get_password_hash, verify_password

def test_password_compatibility():
    """Test if both methods are compatible."""
    
    test_password = "AdminPass123!@#"
    
    print("🔒 Password Hashing Compatibility Test")
    print("=" * 50)
    
    # Test seed script method
    print("\n1. Seed Script Method:")
    seed_hash = seed_hash_password(test_password)
    print(f"   Hash: {seed_hash[:50]}...")
    seed_verify = seed_verify_password(test_password, seed_hash)
    print(f"   Verification: {seed_verify}")
    
    # Test application method
    print("\n2. Application Method:")
    app_hash = get_password_hash(test_password)
    print(f"   Hash: {app_hash[:50]}...")
    app_verify = verify_password(test_password, app_hash)
    print(f"   Verification: {app_verify}")
    
    # Cross-compatibility test
    print("\n3. Cross-Compatibility:")
    app_verify_seed = verify_password(test_password, seed_hash)
    print(f"   App verifying seed hash: {app_verify_seed}")
    seed_verify_app = seed_verify_password(test_password, app_hash)
    print(f"   Seed verifying app hash: {seed_verify_app}")
    
    print("\n" + "=" * 50)
    if app_verify_seed:
        print("✅ Methods are compatible!")
    else:
        print("❌ Methods are NOT compatible!")
        print("💡 Need to use the same hashing method in seed script")

if __name__ == "__main__":
    test_password_compatibility()
