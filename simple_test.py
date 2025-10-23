"""
Simple test to verify authentication system.
"""
import requests
import json

def test_registration():
    """Test user registration with minimal payload."""
    url = "http://localhost:8000/api/v1/auth/register"
    
    # Minimal registration data
    data = {
        "email": "simple@test.com",
        "mobile": "+919876543210", 
        "password": "Simple123!",
        "confirm_password": "Simple123!",
        "full_name": "Simple User"
    }
    
    try:
        response = requests.post(url, json=data)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
        
        if response.status_code == 201:
            print("✅ Registration successful!")
            return True
        elif response.status_code == 409:
            print("ℹ️ User already exists (expected on repeat runs)")
            return True
        else:
            print("❌ Registration failed")
            return False
            
    except Exception as e:
        print(f"❌ Request failed: {e}")
        return False

if __name__ == "__main__":
    print("Testing registration with simple request...")
    test_registration()
