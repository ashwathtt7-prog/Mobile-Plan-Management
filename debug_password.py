#!/usr/bin/env python3
"""
Debug script to test password hashing and verification independently.
"""

import requests
import json

def test_password_hashing():
    """Test password hashing directly with the security utilities."""
    print("Testing password hashing directly...")
    
    # Import our security functions
    from app.utils.security import get_password_hash, verify_password
    
    test_password = "TestPass123!@#"
    
    print(f"Original password: {test_password}")
    
    # Hash the password
    hashed = get_password_hash(test_password)
    print(f"Hashed password: {hashed}")
    
    # Verify the password
    is_valid = verify_password(test_password, hashed)
    print(f"Verification result: {is_valid}")
    
    # Test with wrong password
    wrong_password = "WrongPass123"
    is_valid_wrong = verify_password(wrong_password, hashed)
    print(f"Wrong password verification: {is_valid_wrong}")
    
    return is_valid

def test_user_model():
    """Test password hashing through the User model."""
    print("\nTesting User model password methods...")
    
    from app.models.user import User
    
    # Create a user instance (not saved to DB)
    user = User(
        email="debug@test.com",
        mobile="+919876543210",
        full_name="Debug User"
    )
    
    test_password = "TestPass123!@#"
    print(f"Setting password: {test_password}")
    
    # Set password
    user.set_password(test_password)
    print(f"Password hash stored: {user.password_hash}")
    
    # Verify password
    is_valid = user.verify_password(test_password)
    print(f"Verification result: {is_valid}")
    
    # Test with wrong password
    wrong_password = "WrongPass123"
    is_valid_wrong = user.verify_password(wrong_password)
    print(f"Wrong password verification: {is_valid_wrong}")
    
    return is_valid

def test_registration_and_login():
    """Test actual registration and login flow."""
    print("\nTesting registration and login flow...")
    
    # Test data
    user_data = {
        "email": "debug_user@test.com",
        "mobile": "+919876543210",
        "full_name": "Debug User",
        "password": "DebugPass123!@#"
    }
    
    login_data = {
        "email_or_mobile": "debug_user@test.com",
        "password": "DebugPass123!@#"
    }
    
    base_url = "http://localhost:8000/api/v1"
    
    # Test registration
    print("1. Testing registration...")
    try:
        response = requests.post(f"{base_url}/auth/register", json=user_data, timeout=10)
        print(f"Registration status: {response.status_code}")
        if response.status_code == 201:
            print("✅ Registration successful!")
            result = response.json()
            print(f"User created: {result.get('email')}")
        elif response.status_code == 422:
            # User might already exist
            print("ℹ️ User might already exist, proceeding to login test")
        else:
            print(f"❌ Registration failed: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Registration error: {e}")
        return False
    
    # Test login
    print("\n2. Testing login...")
    try:
        response = requests.post(f"{base_url}/auth/login", json=login_data, timeout=10)
        print(f"Login status: {response.status_code}")
        if response.status_code == 200:
            print("✅ Login successful!")
            result = response.json()
            print(f"Access token received: {result.get('access_token')[:50]}...")
            return True
        else:
            print(f"❌ Login failed: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Login error: {e}")
        return False

if __name__ == "__main__":
    print("🔍 Password Debugging Script")
    print("=" * 50)
    
    # Test 1: Direct security utility testing
    try:
        security_test = test_password_hashing()
        print(f"Security utilities test: {'✅ PASS' if security_test else '❌ FAIL'}")
    except Exception as e:
        print(f"Security utilities test: ❌ FAIL - {e}")
        security_test = False
    
    # Test 2: User model testing
    try:
        user_model_test = test_user_model()
        print(f"User model test: {'✅ PASS' if user_model_test else '❌ FAIL'}")
    except Exception as e:
        print(f"User model test: ❌ FAIL - {e}")
        user_model_test = False
    
    # Test 3: Full registration/login flow
    try:
        full_flow_test = test_registration_and_login()
        print(f"Full flow test: {'✅ PASS' if full_flow_test else '❌ FAIL'}")
    except Exception as e:
        print(f"Full flow test: ❌ FAIL - {e}")
        full_flow_test = False
    
    print("\n" + "=" * 50)
    print("🎯 Summary:")
    print(f"Security utilities: {'✅' if security_test else '❌'}")
    print(f"User model: {'✅' if user_model_test else '❌'}")
    print(f"Full flow: {'✅' if full_flow_test else '❌'}")
    
    if all([security_test, user_model_test, full_flow_test]):
        print("🎉 All tests passed!")
    else:
        print("⚠️ Some tests failed. Check the logs above.")
