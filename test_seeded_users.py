#!/usr/bin/env python3
"""
Test seeded users login.
"""

import requests

def test_seeded_users():
    """Test login with seeded users."""
    
    seeded_users = [
        {"email": "admin@mobileplan.com", "password": "AdminPass123!@#"},
        {"email": "user1@example.com", "password": "UserPass123!@#"},
        {"email": "user2@example.com", "password": "UserPass123!@#"}
    ]
    
    base_url = "http://localhost:8000/api/v1"
    
    print("🧪 Testing Seeded Users Login")
    print("=" * 40)
    
    for user in seeded_users:
        print(f"\n🔐 Testing login: {user['email']}")
        
        try:
            response = requests.post(f"{base_url}/auth/login", json={
                "email_or_mobile": user["email"],
                "password": user["password"]
            }, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                print(f"   ✅ Login successful!")
                print(f"   👤 User: {data['user']['full_name']}")
                print(f"   📱 Mobile: {data['user']['mobile']}")
                print(f"   🔑 Token: {data['access_token'][:30]}...")
            else:
                print(f"   ❌ Login failed: {response.status_code}")
                print(f"   📄 Response: {response.text}")
                
        except Exception as e:
            print(f"   ❌ Error: {e}")
    
    print("\n" + "=" * 40)
    print("✅ Seeded user testing completed!")

if __name__ == "__main__":
    test_seeded_users()
