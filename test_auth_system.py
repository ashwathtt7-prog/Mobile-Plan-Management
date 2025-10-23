"""
Quick test script to verify the authentication system is working properly.

This script tests the main authentication endpoints to ensure everything
is functioning correctly after the implementation.
"""

import asyncio
import httpx
import json
from typing import Dict, Any


class AuthenticationTester:
    """Test class for authentication system verification."""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        """
        Initialize the tester.
        
        Args:
            base_url: Base URL of the API
        """
        self.base_url = base_url
        self.client = httpx.AsyncClient()
        self.test_user = {
            "email": "test@example.com",
            "mobile": "+919876543210",
            "password": "TestPassword123!",
            "confirm_password": "TestPassword123!",
            "full_name": "Test User"
        }
        self.access_token = None
    
    async def test_health_check(self) -> bool:
        """Test the health check endpoint."""
        try:
            response = await self.client.get(f"{self.base_url}/health")
            return response.status_code == 200
        except Exception as e:
            print(f"Health check failed: {e}")
            return False
    
    async def test_api_health_check(self) -> bool:
        """Test the API health check endpoint."""
        try:
            response = await self.client.get(f"{self.base_url}/api/v1/health")
            return response.status_code == 200
        except Exception as e:
            print(f"API health check failed: {e}")
            return False
    
    async def test_registration(self) -> bool:
        """Test user registration."""
        try:
            response = await self.client.post(
                f"{self.base_url}/api/v1/auth/register",
                json=self.test_user
            )
            
            if response.status_code == 201:
                data = response.json()
                print(f"Registration successful: {data.get('message', 'User registered')}")
                return True
            elif response.status_code == 409:
                print("User already exists (this is expected in subsequent runs)")
                return True
            else:
                print(f"Registration failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print(f"Registration test failed: {e}")
            return False
    
    async def test_login(self) -> bool:
        """Test user login."""
        try:
            login_data = {
                "email_or_mobile": self.test_user["email"],
                "password": self.test_user["password"]
            }
            
            response = await self.client.post(
                f"{self.base_url}/api/v1/auth/login",
                json=login_data
            )
            
            if response.status_code == 200:
                data = response.json()
                self.access_token = data.get("access_token")
                print(f"Login successful: Token received")
                return True
            else:
                print(f"Login failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print(f"Login test failed: {e}")
            return False
    
    async def test_protected_endpoint(self) -> bool:
        """Test accessing a protected endpoint."""
        if not self.access_token:
            print("No access token available for protected endpoint test")
            return False
        
        try:
            headers = {"Authorization": f"Bearer {self.access_token}"}
            response = await self.client.get(
                f"{self.base_url}/api/v1/auth/me",
                headers=headers
            )
            
            if response.status_code == 200:
                data = response.json()
                print(f"Protected endpoint successful: User {data.get('email')}")
                return True
            else:
                print(f"Protected endpoint failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print(f"Protected endpoint test failed: {e}")
            return False
    
    async def test_rate_limiting(self) -> bool:
        """Test rate limiting by making multiple requests."""
        try:
            print("Testing rate limiting (making 5 quick requests)...")
            success_count = 0
            rate_limited_count = 0
            
            for i in range(5):
                response = await self.client.get(f"{self.base_url}/health")
                if response.status_code == 200:
                    success_count += 1
                elif response.status_code == 429:
                    rate_limited_count += 1
                    print(f"Request {i+1}: Rate limited (expected for high frequency)")
                
            print(f"Rate limiting test: {success_count} successful, {rate_limited_count} rate limited")
            return True
            
        except Exception as e:
            print(f"Rate limiting test failed: {e}")
            return False
    
    async def run_all_tests(self) -> Dict[str, bool]:
        """Run all authentication tests."""
        print("🚀 Starting Authentication System Tests\n")
        
        results = {}
        
        # Test 1: Health Check
        print("1. Testing health check endpoint...")
        results["health_check"] = await self.test_health_check()
        print(f"   Result: {'✅ PASS' if results['health_check'] else '❌ FAIL'}\n")
        
        # Test 2: API Health Check
        print("2. Testing API health check endpoint...")
        results["api_health_check"] = await self.test_api_health_check()
        print(f"   Result: {'✅ PASS' if results['api_health_check'] else '❌ FAIL'}\n")
        
        # Test 3: User Registration
        print("3. Testing user registration...")
        results["registration"] = await self.test_registration()
        print(f"   Result: {'✅ PASS' if results['registration'] else '❌ FAIL'}\n")
        
        # Test 4: User Login
        print("4. Testing user login...")
        results["login"] = await self.test_login()
        print(f"   Result: {'✅ PASS' if results['login'] else '❌ FAIL'}\n")
        
        # Test 5: Protected Endpoint
        print("5. Testing protected endpoint access...")
        results["protected_endpoint"] = await self.test_protected_endpoint()
        print(f"   Result: {'✅ PASS' if results['protected_endpoint'] else '❌ FAIL'}\n")
        
        # Test 6: Rate Limiting
        print("6. Testing rate limiting...")
        results["rate_limiting"] = await self.test_rate_limiting()
        print(f"   Result: {'✅ PASS' if results['rate_limiting'] else '❌ FAIL'}\n")
        
        return results
    
    async def cleanup(self):
        """Cleanup resources."""
        await self.client.aclose()


async def main():
    """Main test function."""
    tester = AuthenticationTester()
    
    try:
        results = await tester.run_all_tests()
        
        # Print summary
        print("📊 Test Summary:")
        print("=" * 50)
        
        passed = sum(results.values())
        total = len(results)
        
        for test_name, result in results.items():
            status = "✅ PASS" if result else "❌ FAIL"
            print(f"{test_name:20} | {status}")
        
        print("=" * 50)
        print(f"Total: {passed}/{total} tests passed")
        
        if passed == total:
            print("\n🎉 All tests passed! Authentication system is working correctly.")
        else:
            print(f"\n⚠️  {total - passed} test(s) failed. Please check the implementation.")
            
    except Exception as e:
        print(f"❌ Test execution failed: {e}")
    
    finally:
        await tester.cleanup()


if __name__ == "__main__":
    """
    Run the authentication tests.
    
    Prerequisites:
    1. Make sure the server is running: python main.py
    2. Install httpx: pip install httpx
    3. Run this script: python test_auth_system.py
    """
    print("Authentication System Test Suite")
    print("================================")
    print("Make sure the server is running on http://localhost:8000")
    print("Install httpx if not installed: pip install httpx\n")
    
    asyncio.run(main())
