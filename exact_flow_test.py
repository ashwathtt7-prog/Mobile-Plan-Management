#!/usr/bin/env python3
"""
Test exact same credentials for registration and login.
"""

import requests
import json
import time

def test_exact_flow():
    """Test registration immediately followed by login with exact same data."""
    
    # Use unique email to avoid conflicts
    timestamp = int(time.time())
    email = f"exact_test_{timestamp}@example.com"
    password = "ExactTest123!@#"
    
    user_data = {
        "email": email,
        "mobile": "+919876543111",  # Different mobile
        "full_name": "Exact Test User",
        "password": password,
        "confirm_password": password
    }
    
    login_data = {
        "email_or_mobile": email,  # Use exact same email
        "password": password       # Use exact same password
    }
    
    base_url = "http://localhost:8000/api/v1"
    
    print(f"Testing with email: {email}")
    print(f"Testing with password: {password}")
    
    # Test registration
    print("\n1. Registration...")
    try:
        response = requests.post(f"{base_url}/auth/register", json=user_data, timeout=10)
        print(f"Status: {response.status_code}")
        print(f"Response: {response.text}")
        
        if response.status_code != 201:
            print("❌ Registration failed, cannot proceed")
            return False
        
        print("✅ Registration successful!")
        
    except Exception as e:
        print(f"❌ Registration error: {e}")
        return False
    
    # Wait a moment for any async operations
    print("\nWaiting 2 seconds...")
    time.sleep(2)
    
    # Test login
    print("\n2. Login...")
    try:
        response = requests.post(f"{base_url}/auth/login", json=login_data, timeout=10)
        print(f"Status: {response.status_code}")
        print(f"Response: {response.text}")
        
        if response.status_code == 200:
            print("✅ Login successful!")
            return True
        else:
            print("❌ Login failed!")
            return False
            
    except Exception as e:
        print(f"❌ Login error: {e}")
        return False

if __name__ == "__main__":
    print("🔬 Exact Flow Test")
    print("=" * 30)
    
    success = test_exact_flow()
    
    print("\n" + "=" * 30)
    if success:
        print("🎉 Test passed! Registration and login both work!")
    else:
        print("❌ Test failed! There's an issue with the login flow.")
