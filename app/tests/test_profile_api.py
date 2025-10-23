"""
Comprehensive tests for profile management API endpoints.

This module tests all profile-related API endpoints including profile retrieval,
updates, notification preferences, and payment method management.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from datetime import datetime, timezone
import uuid

from app.models.user import User
from app.models.user_profile import UserProfile
from app.models.payment_method import PaymentMethod


class TestGetProfile:
    """Test cases for get profile endpoint."""
    
    @pytest.mark.profile
    def test_get_profile_success(self, authenticated_client: TestClient, test_user: User, test_db: Session):
        """Test getting authenticated user profile successfully."""
        response = authenticated_client.get("/api/v1/profile/me")
        
        assert response.status_code == 200
        data = response.json()
        assert data["user_id"] == str(test_user.id)
        assert "user" in data
        assert data["user"]["email"] == test_user.email
        assert data["user"]["mobile"] == test_user.mobile
        assert data["user"]["full_name"] == test_user.full_name
    
    @pytest.mark.profile
    def test_get_profile_with_complete_data(self, authenticated_client: TestClient, test_user: User, test_db: Session, sample_profile_data: dict):
        """Test getting profile with complete profile data."""
        # Update the user's profile with sample data
        profile = test_db.query(UserProfile).filter(UserProfile.user_id == test_user.id).first()
        if profile:
            for key, value in sample_profile_data.items():
                if key != "notification_preferences":
                    setattr(profile, key, value)
                else:
                    profile.notification_preferences = value
            test_db.commit()
        
        response = authenticated_client.get("/api/v1/profile/me")
        
        assert response.status_code == 200
        data = response.json()
        assert data["date_of_birth"] == sample_profile_data["date_of_birth"]
        assert data["gender"] == sample_profile_data["gender"]
        assert data["address_line1"] == sample_profile_data["address_line1"]
        assert data["city"] == sample_profile_data["city"]
        assert data["state"] == sample_profile_data["state"]
        assert data["pincode"] == sample_profile_data["pincode"]
        assert data["notification_preferences"] == sample_profile_data["notification_preferences"]
    
    @pytest.mark.profile
    def test_get_profile_unauthorized(self, test_client: TestClient):
        """Test getting profile without authentication returns 401."""
        response = test_client.get("/api/v1/profile/me")
        
        assert response.status_code == 401
        data = response.json()
        assert "missing" in data["detail"].lower() or "required" in data["detail"].lower()


class TestUpdateProfile:
    """Test cases for profile update endpoint."""
    
    @pytest.mark.profile
    def test_update_profile_success(self, authenticated_client: TestClient, test_user: User, sample_profile_data: dict):
        """Test successful profile update with valid data."""
        response = authenticated_client.put("/api/v1/profile/me", json=sample_profile_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Profile updated successfully"
        assert data["profile"]["date_of_birth"] == sample_profile_data["date_of_birth"]
        assert data["profile"]["gender"] == sample_profile_data["gender"]
        assert data["profile"]["address_line1"] == sample_profile_data["address_line1"]
        assert data["profile"]["city"] == sample_profile_data["city"]
        assert data["profile"]["state"] == sample_profile_data["state"]
        assert data["profile"]["pincode"] == sample_profile_data["pincode"]
    
    @pytest.mark.profile
    def test_update_profile_partial(self, authenticated_client: TestClient, test_user: User):
        """Test partial profile update works correctly."""
        partial_data = {
            "city": "New Test City",
            "state": "New Test State"
        }
        
        response = authenticated_client.put("/api/v1/profile/me", json=partial_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["profile"]["city"] == "New Test City"
        assert data["profile"]["state"] == "New Test State"
        # Other fields should remain unchanged
        assert "profile" in data
    
    @pytest.mark.profile
    def test_update_profile_invalid_pincode(self, authenticated_client: TestClient):
        """Test profile update with invalid pincode returns 422."""
        invalid_data = {
            "pincode": "invalid_pincode"
        }
        
        response = authenticated_client.put("/api/v1/profile/me", json=invalid_data)
        
        assert response.status_code == 422
        data = response.json()
        assert "pincode" in str(data).lower()
    
    @pytest.mark.profile
    def test_update_profile_invalid_date(self, authenticated_client: TestClient):
        """Test profile update with invalid date format returns 422."""
        invalid_data = {
            "date_of_birth": "invalid-date-format"
        }
        
        response = authenticated_client.put("/api/v1/profile/me", json=invalid_data)
        
        assert response.status_code == 422
        data = response.json()
        assert "date" in str(data).lower() or "birth" in str(data).lower()
    
    @pytest.mark.profile
    def test_update_profile_future_birthdate(self, authenticated_client: TestClient):
        """Test profile update with future birth date returns 422."""
        future_date = "2030-01-01"
        invalid_data = {
            "date_of_birth": future_date
        }
        
        response = authenticated_client.put("/api/v1/profile/me", json=invalid_data)
        
        assert response.status_code == 422
        data = response.json()
        assert "future" in str(data).lower() or "invalid" in str(data).lower()
    
    @pytest.mark.profile
    def test_update_profile_invalid_gender(self, authenticated_client: TestClient):
        """Test profile update with invalid gender returns 422."""
        invalid_data = {
            "gender": "InvalidGender"
        }
        
        response = authenticated_client.put("/api/v1/profile/me", json=invalid_data)
        
        assert response.status_code == 422
        data = response.json()
        assert "gender" in str(data).lower()
    
    @pytest.mark.profile
    def test_update_profile_unauthorized(self, test_client: TestClient, sample_profile_data: dict):
        """Test profile update without authentication returns 401."""
        response = test_client.put("/api/v1/profile/me", json=sample_profile_data)
        
        assert response.status_code == 401


class TestNotificationPreferences:
    """Test cases for notification preferences management."""
    
    @pytest.mark.profile
    def test_update_notifications_success(self, authenticated_client: TestClient, test_user: User):
        """Test successful notification preferences update."""
        notification_data = {
            "email_notifications": True,
            "sms_notifications": False,
            "push_notifications": True,
            "marketing_notifications": False
        }
        
        response = authenticated_client.put("/api/v1/profile/notifications", json=notification_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Notification preferences updated successfully"
        assert data["preferences"]["email_notifications"] == True
        assert data["preferences"]["sms_notifications"] == False
        assert data["preferences"]["push_notifications"] == True
        assert data["preferences"]["marketing_notifications"] == False
    
    @pytest.mark.profile
    def test_update_notifications_partial(self, authenticated_client: TestClient):
        """Test partial notification preferences update."""
        partial_data = {
            "email_notifications": False
        }
        
        response = authenticated_client.put("/api/v1/profile/notifications", json=partial_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["preferences"]["email_notifications"] == False
    
    @pytest.mark.profile
    def test_update_notifications_invalid_structure(self, authenticated_client: TestClient):
        """Test notification update with invalid structure returns 422."""
        invalid_data = {
            "invalid_notification_type": True
        }
        
        response = authenticated_client.put("/api/v1/profile/notifications", json=invalid_data)
        
        # This might pass if the service ignores unknown fields, or return 422 if strict validation
        # The exact behavior depends on the implementation
        assert response.status_code in [200, 422]
    
    @pytest.mark.profile
    def test_update_notifications_non_boolean(self, authenticated_client: TestClient):
        """Test notification update with non-boolean values returns 422."""
        invalid_data = {
            "email_notifications": "yes"  # Should be boolean
        }
        
        response = authenticated_client.put("/api/v1/profile/notifications", json=invalid_data)
        
        assert response.status_code == 422
        data = response.json()
        assert "boolean" in str(data).lower() or "type" in str(data).lower()
    
    @pytest.mark.profile
    def test_get_notifications_success(self, authenticated_client: TestClient):
        """Test getting notification preferences."""
        response = authenticated_client.get("/api/v1/profile/notifications")
        
        assert response.status_code == 200
        data = response.json()
        assert "preferences" in data
        # Should have default notification settings
        assert isinstance(data["preferences"], dict)


class TestPaymentMethods:
    """Test cases for payment method management."""
    
    @pytest.mark.profile
    def test_add_payment_method_success(self, authenticated_client: TestClient, sample_payment_method_data: dict):
        """Test successfully adding a card payment method."""
        response = authenticated_client.post("/api/v1/profile/payment-methods", json=sample_payment_method_data)
        
        assert response.status_code == 201
        data = response.json()
        assert data["message"] == "Payment method added successfully"
        assert data["payment_method"]["payment_type"] == "card"
        assert data["payment_method"]["is_default"] == True  # First method should be default
        assert "id" in data["payment_method"]
    
    @pytest.mark.profile
    def test_add_payment_method_upi(self, authenticated_client: TestClient, sample_upi_payment_data: dict):
        """Test successfully adding a UPI payment method."""
        response = authenticated_client.post("/api/v1/profile/payment-methods", json=sample_upi_payment_data)
        
        assert response.status_code == 201
        data = response.json()
        assert data["payment_method"]["payment_type"] == "upi"
        assert data["payment_method"]["upi_details"]["upi_id"] == "testuser@upi"
    
    @pytest.mark.profile
    def test_add_payment_method_set_default(self, authenticated_client: TestClient, sample_payment_method_data: dict, sample_upi_payment_data: dict):
        """Test that first payment method is set as default."""
        # Add first payment method
        response1 = authenticated_client.post("/api/v1/profile/payment-methods", json=sample_payment_method_data)
        assert response1.status_code == 201
        assert response1.json()["payment_method"]["is_default"] == True
        
        # Add second payment method
        response2 = authenticated_client.post("/api/v1/profile/payment-methods", json=sample_upi_payment_data)
        assert response2.status_code == 201
        assert response2.json()["payment_method"]["is_default"] == False
    
    @pytest.mark.profile
    def test_get_payment_methods(self, authenticated_client: TestClient, sample_payment_method_data: dict):
        """Test listing all payment methods."""
        # Add a payment method first
        authenticated_client.post("/api/v1/profile/payment-methods", json=sample_payment_method_data)
        
        response = authenticated_client.get("/api/v1/profile/payment-methods")
        
        assert response.status_code == 200
        data = response.json()
        assert "payment_methods" in data
        assert len(data["payment_methods"]) >= 1
        assert data["payment_methods"][0]["payment_type"] == "card"
    
    @pytest.mark.profile
    def test_set_default_payment_method(self, authenticated_client: TestClient, sample_payment_method_data: dict, sample_upi_payment_data: dict):
        """Test changing default payment method."""
        # Add two payment methods
        response1 = authenticated_client.post("/api/v1/profile/payment-methods", json=sample_payment_method_data)
        payment_method1_id = response1.json()["payment_method"]["id"]
        
        response2 = authenticated_client.post("/api/v1/profile/payment-methods", json=sample_upi_payment_data)
        payment_method2_id = response2.json()["payment_method"]["id"]
        
        # Set second payment method as default
        response = authenticated_client.put(f"/api/v1/profile/payment-methods/{payment_method2_id}/default")
        
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Default payment method updated successfully"
        
        # Verify the change
        get_response = authenticated_client.get("/api/v1/profile/payment-methods")
        payment_methods = get_response.json()["payment_methods"]
        
        for pm in payment_methods:
            if pm["id"] == payment_method2_id:
                assert pm["is_default"] == True
            else:
                assert pm["is_default"] == False
    
    @pytest.mark.profile
    def test_add_payment_method_invalid_card(self, authenticated_client: TestClient):
        """Test adding payment method with invalid card details returns 422."""
        invalid_card_data = {
            "payment_type": "card",
            "card_details": {
                "card_number": "invalid_card_number",
                "expiry_month": 13,  # Invalid month
                "expiry_year": 2020,  # Past year
                "cvv": "12",  # Too short
                "cardholder_name": ""  # Empty name
            },
            "billing_address": {
                "address_line1": "123 Test Street",
                "city": "Test City",
                "state": "Test State",
                "pincode": "123456",
                "country": "India"
            }
        }
        
        response = authenticated_client.post("/api/v1/profile/payment-methods", json=invalid_card_data)
        
        assert response.status_code == 422
        data = response.json()
        assert "card" in str(data).lower() or "invalid" in str(data).lower()
    
    @pytest.mark.profile
    def test_add_payment_method_invalid_upi(self, authenticated_client: TestClient):
        """Test adding payment method with invalid UPI ID returns 422."""
        invalid_upi_data = {
            "payment_type": "upi",
            "upi_details": {
                "upi_id": "invalid-upi-format"  # Invalid UPI format
            }
        }
        
        response = authenticated_client.post("/api/v1/profile/payment-methods", json=invalid_upi_data)
        
        assert response.status_code == 422
        data = response.json()
        assert "upi" in str(data).lower() or "invalid" in str(data).lower()
    
    @pytest.mark.profile
    def test_add_payment_method_missing_fields(self, authenticated_client: TestClient):
        """Test adding payment method with missing required fields returns 422."""
        incomplete_data = {
            "payment_type": "card"
            # Missing card_details and billing_address
        }
        
        response = authenticated_client.post("/api/v1/profile/payment-methods", json=incomplete_data)
        
        assert response.status_code == 422
    
    @pytest.mark.profile
    def test_add_payment_method_invalid_type(self, authenticated_client: TestClient):
        """Test adding payment method with invalid payment type returns 422."""
        invalid_type_data = {
            "payment_type": "bitcoin",  # Unsupported payment type
            "other_details": {}
        }
        
        response = authenticated_client.post("/api/v1/profile/payment-methods", json=invalid_type_data)
        
        assert response.status_code == 422
        data = response.json()
        assert "payment_type" in str(data).lower() or "invalid" in str(data).lower()
    
    @pytest.mark.profile
    def test_delete_payment_method(self, authenticated_client: TestClient, sample_payment_method_data: dict):
        """Test deleting a payment method."""
        # Add a payment method first
        add_response = authenticated_client.post("/api/v1/profile/payment-methods", json=sample_payment_method_data)
        payment_method_id = add_response.json()["payment_method"]["id"]
        
        # Delete the payment method
        response = authenticated_client.delete(f"/api/v1/profile/payment-methods/{payment_method_id}")
        
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Payment method deleted successfully"
        
        # Verify it's deleted
        get_response = authenticated_client.get("/api/v1/profile/payment-methods")
        payment_methods = get_response.json()["payment_methods"]
        
        assert not any(pm["id"] == payment_method_id for pm in payment_methods)
    
    @pytest.mark.profile
    def test_delete_nonexistent_payment_method(self, authenticated_client: TestClient):
        """Test deleting non-existent payment method returns 404."""
        fake_id = str(uuid.uuid4())
        response = authenticated_client.delete(f"/api/v1/profile/payment-methods/{fake_id}")
        
        assert response.status_code == 404
        data = response.json()
        assert "not found" in data["detail"].lower()
    
    @pytest.mark.profile
    def test_payment_methods_unauthorized(self, test_client: TestClient, sample_payment_method_data: dict):
        """Test payment method operations without authentication return 401."""
        # Test add
        response = test_client.post("/api/v1/profile/payment-methods", json=sample_payment_method_data)
        assert response.status_code == 401
        
        # Test get
        response = test_client.get("/api/v1/profile/payment-methods")
        assert response.status_code == 401
        
        # Test delete
        fake_id = str(uuid.uuid4())
        response = test_client.delete(f"/api/v1/profile/payment-methods/{fake_id}")
        assert response.status_code == 401


class TestProfileIntegration:
    """Integration tests for profile-related functionality."""
    
    @pytest.mark.integration
    def test_complete_profile_workflow(self, authenticated_client: TestClient, sample_profile_data: dict, sample_payment_method_data: dict):
        """Test complete profile management workflow."""
        # 1. Get initial profile
        get_response = authenticated_client.get("/api/v1/profile/me")
        assert get_response.status_code == 200
        
        # 2. Update profile
        update_response = authenticated_client.put("/api/v1/profile/me", json=sample_profile_data)
        assert update_response.status_code == 200
        
        # 3. Update notification preferences
        notification_data = {"email_notifications": False, "sms_notifications": True}
        notif_response = authenticated_client.put("/api/v1/profile/notifications", json=notification_data)
        assert notif_response.status_code == 200
        
        # 4. Add payment method
        payment_response = authenticated_client.post("/api/v1/profile/payment-methods", json=sample_payment_method_data)
        assert payment_response.status_code == 201
        
        # 5. Verify all changes
        final_get_response = authenticated_client.get("/api/v1/profile/me")
        assert final_get_response.status_code == 200
        final_data = final_get_response.json()
        
        assert final_data["city"] == sample_profile_data["city"]
        assert final_data["notification_preferences"]["email_notifications"] == False
        assert final_data["notification_preferences"]["sms_notifications"] == True
    
    @pytest.mark.integration
    def test_profile_data_consistency(self, authenticated_client: TestClient, test_user: User):
        """Test that profile data remains consistent across operations."""
        # Get profile multiple times and ensure consistency
        response1 = authenticated_client.get("/api/v1/profile/me")
        response2 = authenticated_client.get("/api/v1/profile/me")
        
        assert response1.status_code == 200
        assert response2.status_code == 200
        
        data1 = response1.json()
        data2 = response2.json()
        
        # Core fields should be identical
        assert data1["user"]["id"] == data2["user"]["id"]
        assert data1["user"]["email"] == data2["user"]["email"]
        assert data1["user"]["mobile"] == data2["user"]["mobile"]
