#!/usr/bin/env python3
"""
Simple database initialization script without circular imports.

This script drops all existing tables, creates new tables,
and seeds the database with test data.
"""

import logging
import sys
import os
from pathlib import Path
import uuid
from datetime import datetime, timezone, date

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from database import engine, drop_all_tables, create_tables, get_db_session
from sqlalchemy import text
from app.utils.security import get_password_hash


def setup_logging():
    """Setup logging configuration."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s | %(name)s | %(levelname)s | %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler('logs/db_init_simple.log', mode='a')
        ]
    )


def hash_password(password: str) -> str:
    """Hash password using the application's method."""
    return get_password_hash(password)


def create_test_users(db):
    """Create test users using raw SQL to avoid import issues."""
    logger = logging.getLogger(__name__)
    
    test_users = [
        {
            "id": str(uuid.uuid4()),
            "email": "admin@mobileplan.com",
            "mobile": "9876543001",
            "full_name": "Admin User",
            "password": "AdminPass123!@#",
            "profile": {
                "address": "123 Admin Street, Mumbai",
                "city": "Mumbai",
                "state": "Maharashtra",
                "pincode": "400001"
            }
        },
        {
            "id": str(uuid.uuid4()),
            "email": "user1@example.com", 
            "mobile": "9876543002",
            "full_name": "Priya Sharma",
            "password": "UserPass123!@#",
            "profile": {
                "address": "456 User Colony, Near Metro Station, Delhi",
                "city": "Delhi",
                "state": "Delhi",
                "pincode": "110001"
            }
        },
        {
            "id": str(uuid.uuid4()),
            "email": "user2@example.com",
            "mobile": "9876543003", 
            "full_name": "Rajesh Kumar",
            "password": "UserPass123!@#",
            "profile": {
                "address": "789 Tech Park, Bangalore",
                "city": "Bangalore",
                "state": "Karnataka",
                "pincode": "560001"
            }
        }
    ]
    
    for user_data in test_users:
        try:
            # Check if user exists
            result = db.execute(text("SELECT id FROM users WHERE email = :email"), 
                              {"email": user_data["email"]})
            existing = result.fetchone()
            
            if existing:
                logger.info(f"User {user_data['email']} already exists, skipping...")
                continue
            
            # Hash password
            password_hash = hash_password(user_data["password"])
            now = datetime.now(timezone.utc)
            
            # Insert user
            db.execute(text("""
                INSERT INTO users (id, email, mobile, full_name, password_hash, 
                                 is_active, is_verified, created_at, updated_at)
                VALUES (:id, :email, :mobile, :full_name, :password_hash, 
                        :is_active, :is_verified, :created_at, :updated_at)
            """), {
                "id": user_data["id"],
                "email": user_data["email"],
                "mobile": user_data["mobile"],
                "full_name": user_data["full_name"],
                "password_hash": password_hash,
                "is_active": True,
                "is_verified": True,
                "created_at": now,
                "updated_at": now
            })
            
            # Insert user profile
            profile_id = str(uuid.uuid4())
            profile = user_data["profile"]
            db.execute(text("""
                INSERT INTO user_profiles (id, user_id, address, city, state, 
                                         pincode, preferred_language, notification_preferences,
                                         created_at, updated_at)
                VALUES (:id, :user_id, :address, :city, :state, :pincode,
                        :preferred_language, :notification_preferences, 
                        :created_at, :updated_at)
            """), {
                "id": profile_id,
                "user_id": user_data["id"],
                "address": profile["address"],
                "city": profile["city"],
                "state": profile["state"],
                "pincode": profile["pincode"],
                "preferred_language": "en",
                "notification_preferences": '{"email": true, "sms": true, "push": true}',
                "created_at": now,
                "updated_at": now
            })
            
            # Insert sample payment method
            payment_id = str(uuid.uuid4())
            db.execute(text("""
                INSERT INTO payment_methods (id, user_id, payment_type, provider_name,
                                           upi_id, is_default, is_active,
                                           created_at, updated_at)
                VALUES (:id, :user_id, :payment_type, :provider_name, :upi_id,
                        :is_default, :is_active, :created_at, :updated_at)
            """), {
                "id": payment_id,
                "user_id": user_data["id"],
                "payment_type": "upi",
                "provider_name": "Google Pay",
                "upi_id": f"{user_data['mobile']}@gpay",
                "is_default": True,
                "is_active": True,
                "created_at": now,
                "updated_at": now
            })
            
            logger.info(f"Created user: {user_data['email']} ({user_data['full_name']})")
            
        except Exception as e:
            logger.error(f"Error creating user {user_data['email']}: {e}")
            raise
    
    db.commit()
    logger.info("Test users created successfully")


def init_database():
    """
    Initialize database from scratch.
    """
    logger = logging.getLogger(__name__)
    
    try:
        logger.info("Starting database initialization...")
        
        # Step 1: Drop all tables
        logger.info("Dropping all existing tables...")
        drop_all_tables()
        logger.info("All tables dropped successfully")
        
        # Step 2: Create all tables
        logger.info("Creating all tables...")
        create_tables()
        logger.info("All tables created successfully")
        
        # Step 3: Seed database with test data
        logger.info("Seeding database with test data...")
        with next(get_db_session()) as db:
            create_test_users(db)
        
        logger.info("Database initialization completed successfully!")
        logger.info("")
        logger.info("Summary:")
        logger.info("   - Database: SQLite (app.db)")
        logger.info("   - Tables: users, user_profiles, payment_methods, otps")
        logger.info("   - Test users: 3 (admin + 2 regular users)")
        logger.info("   - Authentication: Ready")
        logger.info("")
        logger.info("You can now start the application server!")
        
        return True
        
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        logger.exception("Full error traceback:")
        return False


def main():
    """Main entry point."""
    setup_logging()
    logger = logging.getLogger(__name__)
    
    logger.info("Simple Database Initialization Script")
    logger.info("=" * 50)
    
    # Ensure logs directory exists
    os.makedirs("logs", exist_ok=True)
    
    success = init_database()
    
    if success:
        logger.info("Database initialization successful!")
        sys.exit(0)
    else:
        logger.error("Database initialization failed!")
        sys.exit(1)


if __name__ == "__main__":
    main()
