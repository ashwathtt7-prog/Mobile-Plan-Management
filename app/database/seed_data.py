"""
Database seed data creation.

This module contains functions to create test data for development and testing.
"""

import logging
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any
from uuid import UUID
import json

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

# Import models directly to avoid circular imports
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

# Import models after path setup
from app.models.user import User
from app.models.user_profile import UserProfile
from app.models.payment_method import PaymentMethod, PaymentMethodType

# Simple password hashing for seed data (avoiding circular imports)
import hashlib
import secrets

def simple_hash_password(password: str) -> str:
    """Simple password hashing for seed data."""
    salt = secrets.token_hex(16)
    return hashlib.pbkdf2_hex(password.encode(), salt.encode(), 100000, 64) + ":" + salt

def verify_simple_password(password: str, stored_hash: str) -> bool:
    """Verify simple hashed password."""
    if ":" not in stored_hash:
        return False
    hash_part, salt = stored_hash.split(":", 1)
    return hashlib.pbkdf2_hex(password.encode(), salt.encode(), 100000, 64) == hash_part


logger = logging.getLogger(__name__)


def create_test_users(db: Session) -> List[Dict[str, Any]]:
    """
    Create test users with different roles and profiles.
    
    Args:
        db: Database session
        
    Returns:
        List of created user data
    """
    logger.info("Creating test users...")
    
    test_users_data = [
        {
            "email": "admin@mobileplan.com",
            "mobile": "+919876543001",
            "full_name": "Admin User",
            "password": "AdminPass123!@#",
            "role": "admin",
            "profile": {
                "date_of_birth": "1985-01-15",
                "gender": "male",
                "address_line1": "123 Admin Street",
                "city": "Mumbai",
                "state": "Maharashtra",
                "postal_code": "400001",
                "preferred_language": "en",
                "notification_preferences": {
                    "email": True,
                    "sms": True,
                    "push": True,
                    "plan_recommendations": True,
                    "usage_alerts": True,
                    "promotional": False
                }
            }
        },
        {
            "email": "user1@example.com",
            "mobile": "+919876543002",
            "full_name": "Priya Sharma",
            "password": "UserPass123!@#",
            "role": "user",
            "profile": {
                "date_of_birth": "1992-06-20",
                "gender": "female",
                "address_line1": "456 User Colony",
                "address_line2": "Near Metro Station",
                "city": "Delhi",
                "state": "Delhi",
                "postal_code": "110001",
                "preferred_language": "hi",
                "notification_preferences": {
                    "email": True,
                    "sms": True,
                    "push": False,
                    "plan_recommendations": True,
                    "usage_alerts": True,
                    "promotional": True
                }
            }
        },
        {
            "email": "user2@example.com",
            "mobile": "+919876543003",
            "full_name": "Rajesh Kumar",
            "password": "UserPass123!@#",
            "role": "user",
            "profile": {
                "date_of_birth": "1988-03-10",
                "gender": "male",
                "address_line1": "789 Tech Park",
                "city": "Bangalore",
                "state": "Karnataka",
                "postal_code": "560001",
                "preferred_language": "en",
                "notification_preferences": {
                    "email": True,
                    "sms": False,
                    "push": True,
                    "plan_recommendations": False,
                    "usage_alerts": True,
                    "promotional": False
                }
            }
        }
    ]
    
    created_users = []
    
    for user_data in test_users_data:
        try:
            # Check if user already exists
            existing_user = db.query(User).filter(
                (User.email == user_data["email"]) |
                (User.mobile == user_data["mobile"])
            ).first()
            
            if existing_user:
                logger.info(f"User {user_data['email']} already exists, skipping...")
                created_users.append({
                    "id": str(existing_user.id),
                    "email": existing_user.email,
                    "status": "already_exists"
                })
                continue
            
            # Create user
            user = User(
                email=user_data["email"],
                mobile=user_data["mobile"],
                full_name=user_data["full_name"]
            )
            user.set_password(user_data["password"])
            user.is_verified = True  # Test users are pre-verified
            
            db.add(user)
            db.flush()  # Get the user ID
            
            # Create user profile
            profile_data = user_data["profile"]
            user_profile = UserProfile(
                user_id=user.id,
                date_of_birth=datetime.strptime(profile_data["date_of_birth"], "%Y-%m-%d").date(),
                gender=profile_data["gender"],
                address_line1=profile_data["address_line1"],
                address_line2=profile_data.get("address_line2"),
                city=profile_data["city"],
                state=profile_data["state"],
                postal_code=profile_data["postal_code"],
                preferred_language=profile_data["preferred_language"],
                notification_preferences=profile_data["notification_preferences"]
            )
            
            db.add(user_profile)
            
            # Add sample payment methods
            payment_methods = [
                {
                    "method_type": PaymentMethodType.UPI,
                    "provider": "Google Pay",
                    "account_identifier": f"{user_data['mobile'][3:]}@gpay",
                    "is_default": True,
                    "metadata": {"app_name": "Google Pay"}
                },
                {
                    "method_type": PaymentMethodType.CARD,
                    "provider": "Visa",
                    "account_identifier": f"****-****-****-{user.id.hex[:4].upper()}",
                    "is_default": False,
                    "metadata": {
                        "card_type": "credit",
                        "bank_name": "HDFC Bank",
                        "expiry_month": 12,
                        "expiry_year": 2028
                    }
                }
            ]
            
            for pm_data in payment_methods:
                payment_method = PaymentMethod(
                    user_id=user.id,
                    method_type=pm_data["method_type"],
                    provider=pm_data["provider"],
                    account_identifier=pm_data["account_identifier"],
                    is_default=pm_data["is_default"],
                    metadata=pm_data["metadata"]
                )
                db.add(payment_method)
            
            db.commit()
            
            created_users.append({
                "id": str(user.id),
                "email": user.email,
                "full_name": user.full_name,
                "role": user_data["role"],
                "status": "created"
            })
            
            logger.info(f"Created user: {user.email} (ID: {user.id})")
            
        except IntegrityError as e:
            db.rollback()
            logger.warning(f"Integrity error creating user {user_data['email']}: {e}")
            created_users.append({
                "email": user_data["email"],
                "status": "error",
                "error": str(e)
            })
        except Exception as e:
            db.rollback()
            logger.error(f"Error creating user {user_data['email']}: {e}")
            created_users.append({
                "email": user_data["email"],
                "status": "error",
                "error": str(e)
            })
    
    logger.info(f"Created {len([u for u in created_users if u.get('status') == 'created'])} test users")
    return created_users


def create_seed_plans(db: Session) -> List[Dict[str, Any]]:
    """
    Create sample mobile plans for next module.
    
    Args:
        db: Database session
        
    Returns:
        List of created plan data
    """
    logger.info("Creating seed mobile plans...")
    
    # Note: This is a placeholder for when we implement the plans module
    # For now, we'll return sample data structure
    
    sample_plans = [
        {
            "name": "Basic Prepaid",
            "category": "prepaid",
            "data_limit_gb": 1,
            "validity_days": 28,
            "price": 199,
            "description": "Perfect for light users",
            "features": ["Unlimited calling", "100 SMS/day", "1GB data"]
        },
        {
            "name": "Popular Prepaid",
            "category": "prepaid",
            "data_limit_gb": 2,
            "validity_days": 28,
            "price": 299,
            "description": "Most popular plan",
            "features": ["Unlimited calling", "100 SMS/day", "2GB data", "Free subscription to Music app"]
        },
        {
            "name": "Power Prepaid",
            "category": "prepaid",
            "data_limit_gb": 5,
            "validity_days": 28,
            "price": 449,
            "description": "For heavy data users",
            "features": ["Unlimited calling", "100 SMS/day", "5GB data", "Free OTT subscriptions"]
        },
        {
            "name": "Premium Prepaid",
            "category": "prepaid",
            "data_limit_gb": 10,
            "validity_days": 84,
            "price": 999,
            "description": "Long validity premium plan",
            "features": ["Unlimited calling", "100 SMS/day", "10GB data", "All OTT subscriptions"]
        },
        {
            "name": "Unlimited Prepaid",
            "category": "prepaid",
            "data_limit_gb": -1,  # -1 for unlimited
            "validity_days": 28,
            "price": 699,
            "description": "Unlimited data plan",
            "features": ["Unlimited calling", "100 SMS/day", "Unlimited data", "High speed up to 1.5GB/day"]
        },
        {
            "name": "Basic Postpaid",
            "category": "postpaid",
            "data_limit_gb": 20,
            "validity_days": 30,
            "price": 399,
            "description": "Entry level postpaid",
            "features": ["Unlimited calling", "100 SMS/day", "20GB data", "Bill protection"]
        },
        {
            "name": "Family Postpaid",
            "category": "postpaid",
            "data_limit_gb": 50,
            "validity_days": 30,
            "price": 799,
            "description": "Perfect for families",
            "features": ["Unlimited calling", "100 SMS/day", "50GB shared data", "4 SIM connections"]
        },
        {
            "name": "Business Postpaid",
            "category": "postpaid",
            "data_limit_gb": 100,
            "validity_days": 30,
            "price": 1299,
            "description": "For business users",
            "features": ["Unlimited calling", "1000 SMS/day", "100GB data", "Priority network", "Business support"]
        },
        {
            "name": "Annual Prepaid",
            "category": "prepaid",
            "data_limit_gb": 24,
            "validity_days": 365,
            "price": 2399,
            "description": "Full year plan",
            "features": ["Unlimited calling", "100 SMS/day", "2GB/month", "All year validity"]
        },
        {
            "name": "Student Special",
            "category": "prepaid",
            "data_limit_gb": 3,
            "validity_days": 28,
            "price": 249,
            "description": "Special plan for students",
            "features": ["Unlimited calling", "100 SMS/day", "3GB data", "Educational app subscriptions"]
        }
    ]
    
    logger.info(f"Would create {len(sample_plans)} mobile plans (placeholder for future module)")
    return sample_plans


def create_seed_addons(db: Session) -> List[Dict[str, Any]]:
    """
    Create sample add-ons for mobile plans.
    
    Args:
        db: Database session
        
    Returns:
        List of created addon data
    """
    logger.info("Creating seed add-ons...")
    
    # Note: This is a placeholder for when we implement the add-ons module
    
    sample_addons = [
        {
            "name": "International Roaming - US",
            "category": "roaming",
            "price": 999,
            "validity_days": 7,
            "description": "7-day USA roaming pack",
            "features": ["5GB data in USA", "Unlimited incoming", "Local calling $0.50/min"]
        },
        {
            "name": "Extra Data Pack",
            "category": "data",
            "price": 199,
            "validity_days": 30,
            "description": "Additional 5GB data",
            "features": ["5GB extra data", "Valid for 30 days", "High speed"]
        },
        {
            "name": "Unlimited Night Data",
            "category": "data",
            "price": 99,
            "validity_days": 30,
            "description": "Unlimited data from 12 AM to 6 AM",
            "features": ["Unlimited data (12 AM - 6 AM)", "High speed", "30 days validity"]
        },
        {
            "name": "International Calling Pack",
            "category": "calling",
            "price": 299,
            "validity_days": 30,
            "description": "100 minutes international calling",
            "features": ["100 minutes to USA/Canada", "50 minutes to UK/Europe", "30 days validity"]
        },
        {
            "name": "SMS Booster",
            "category": "sms",
            "price": 49,
            "validity_days": 30,
            "description": "Additional SMS pack",
            "features": ["1000 SMS", "Local + National", "30 days validity"]
        }
    ]
    
    logger.info(f"Would create {len(sample_addons)} add-ons (placeholder for future module)")
    return sample_addons


def is_database_seeded(db: Session) -> bool:
    """
    Check if database is already seeded with test data.
    
    Args:
        db: Database session
        
    Returns:
        bool: True if database appears to be seeded
    """
    # Check if any test users exist
    test_user = db.query(User).filter(User.email == "admin@mobileplan.com").first()
    return test_user is not None


def main(db: Session) -> Dict[str, Any]:
    """
    Main function to seed the database with test data.
    
    Args:
        db: Database session
        
    Returns:
        Dict with seeding results
    """
    logger.info("Starting database seeding...")
    
    try:
        # Check if database is already seeded
        if is_database_seeded(db):
            logger.info("Database appears to be already seeded, skipping...")
            return {
                "status": "skipped",
                "message": "Database already seeded",
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        
        results = {
            "status": "success",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "data": {}
        }
        
        # Create test users
        users_result = create_test_users(db)
        results["data"]["users"] = users_result
        
        # Create sample plans (placeholder)
        plans_result = create_seed_plans(db)
        results["data"]["plans"] = plans_result
        
        # Create sample add-ons (placeholder)
        addons_result = create_seed_addons(db)
        results["data"]["addons"] = addons_result
        
        logger.info("Database seeding completed successfully")
        return results
        
    except Exception as e:
        logger.error(f"Error during database seeding: {e}")
        db.rollback()
        return {
            "status": "error",
            "message": str(e),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }


if __name__ == "__main__":
    # This allows the module to be run directly for testing
    from database import get_db_session
    
    logging.basicConfig(level=logging.INFO)
    
    with get_db_session() as db:
        result = main(db)
        print(json.dumps(result, indent=2))
