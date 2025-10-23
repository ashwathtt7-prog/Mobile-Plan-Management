#!/usr/bin/env python3
"""
Comprehensive authentication test with fresh user creation.
"""

import requests
import time
import json

def test_full_auth_flow():
    """Test the complete authentication flow with a fresh user."""
    
    # Use timestamp to ensure unique user
    timestamp = int(time.time())
    
    # Test data
    user_data = {
        "email": f"comprehensive_test_{timestamp}@example.com",
        "mobile": f"+9198765{timestamp % 100000:05d}",
        "full_name": "Comprehensive Test User",
        "password": "CompTest123!@#",
        "confirm_password": "CompTest123!@#"
    }
    
    login_data = {
        "email_or_mobile": user_data["email"],
        "password": user_data["password"]
    }
    
    base_url = "http://localhost:8000/api/v1"
    results = {}
    
    print("🚀 Comprehensive Authentication Test")
    print("=" * 50)
    print(f"Testing with user: {user_data['email']}")
    print()
    
    # Test 1: Health check
    print("1. Testing health check...")
    try:
        response = requests.get(f"{base_url}/health", timeout=10)
        if response.status_code == 200:
            results['health'] = "✅ PASS"
            print("   ✅ Health check passed")
        else:
            results['health'] = "❌ FAIL"
            print(f"   ❌ Health check failed: {response.status_code}")
    except Exception as e:
        results['health'] = "❌ FAIL"
        print(f"   ❌ Health check error: {e}")
    
    # Test 2: User registration
    print("\n2. Testing user registration...")
    try:
        response = requests.post(f"{base_url}/auth/register", json=user_data, timeout=10)
        if response.status_code == 201:
            results['registration'] = "✅ PASS"
            print("   ✅ Registration successful")
            registration_data = response.json()
            print(f"   User ID: {registration_data.get('user', {}).get('id')}")
        else:
            results['registration'] = "❌ FAIL"
            print(f"   ❌ Registration failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return results
    except Exception as e:
        results['registration'] = "❌ FAIL"
        print(f"   ❌ Registration error: {e}")
        return results
    
    # Wait a moment
    print("\n   Waiting 2 seconds before login test...")
    time.sleep(2)
    
    # Test 3: User login
    print("\n3. Testing user login...")
    access_token = None
    try:
        response = requests.post(f"{base_url}/auth/login", json=login_data, timeout=10)
        if response.status_code == 200:
            results['login'] = "✅ PASS"
            print("   ✅ Login successful")
            login_response = response.json()
            access_token = login_response.get('access_token')
            print(f"   Token received: {access_token[:50]}...")
        else:
            results['login'] = "❌ FAIL"
            print(f"   ❌ Login failed: {response.status_code}")
            print(f"   Response: {response.text}")
    except Exception as e:
        results['login'] = "❌ FAIL"
        print(f"   ❌ Login error: {e}")
    
    # Test 4: Protected endpoint (profile)
    print("\n4. Testing protected endpoint...")
    if access_token:
        try:
            headers = {"Authorization": f"Bearer {access_token}"}
            response = requests.get(f"{base_url}/auth/me", headers=headers, timeout=10)
            if response.status_code == 200:
                results['protected'] = "✅ PASS"
                print("   ✅ Protected endpoint access successful")
                profile_data = response.json()
                print(f"   Profile email: {profile_data.get('email')}")
            else:
                results['protected'] = "❌ FAIL"
                print(f"   ❌ Protected endpoint failed: {response.status_code}")
                print(f"   Response: {response.text}")
        except Exception as e:
            results['protected'] = "❌ FAIL"
            print(f"   ❌ Protected endpoint error: {e}")
    else:
        results['protected'] = "❌ SKIP"
        print("   ❌ Skipped (no access token)")
    
    # Test 5: OTP request
    print("\n5. Testing OTP request...")
    try:
        otp_data = {
            "email_or_mobile": user_data["email"],
            "otp_type": "login"
        }
        response = requests.post(f"{base_url}/auth/request-otp", json=otp_data, timeout=10)
        if response.status_code == 200:
            results['otp_request'] = "✅ PASS"
            print("   ✅ OTP request successful")
        else:
            results['otp_request'] = "❌ FAIL"
            print(f"   ❌ OTP request failed: {response.status_code}")
            print(f"   Response: {response.text}")
    except Exception as e:
        results['otp_request'] = "❌ FAIL"
        print(f"   ❌ OTP request error: {e}")
    
    # Test 6: Token refresh
    print("\n6. Testing token refresh...")
    if access_token:
        try:
            headers = {"Authorization": f"Bearer {access_token}"}
            response = requests.post(f"{base_url}/auth/refresh-token", headers=headers, timeout=10)
            if response.status_code == 200:
                results['token_refresh'] = "✅ PASS"
                print("   ✅ Token refresh successful")
            else:
                results['token_refresh'] = "❌ FAIL"
                print(f"   ❌ Token refresh failed: {response.status_code}")
                print(f"   Response: {response.text}")
        except Exception as e:
            results['token_refresh'] = "❌ FAIL"
            print(f"   ❌ Token refresh error: {e}")
    else:
        results['token_refresh'] = "❌ SKIP"
        print("   ❌ Skipped (no access token)")
    
    return results

def print_summary(results):
    """Print test summary."""
    print("\n" + "=" * 50)
    print("📊 Test Summary:")
    print("=" * 50)
    
    passed = 0
    total = 0
    
    for test_name, result in results.items():
        status = result.split()[0]
        print(f"{test_name:<20} | {result}")
        if status == "✅":
            passed += 1
        if status in ["✅", "❌"]:
            total += 1
    
    print("=" * 50)
    print(f"Total: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Authentication system is working perfectly!")
    else:
        print(f"⚠️ {total - passed} test(s) failed.")
    
    return passed == total

if __name__ == "__main__":
    results = test_full_auth_flow()
    success = print_summary(results)
    
    if success:
        print("\n🎯 Your authentication system is ready for production!")
    else:
        print("\n🔧 Some issues need to be addressed.")
