#!/usr/bin/env python3
"""
Debug script to test user updates directly in the database.
"""
import sys
import os

# Add the project root to Python path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

from datetime import datetime, timezone
from sqlalchemy.orm import Session
from database import engine, SessionLocal
from app.models.user import User

def main():
    print("🔍 Debug User Update Test")
    print("=" * 50)
    
    # Create a direct database session
    db = SessionLocal()
    
    try:
        # Query all users
        users = db.query(User).all()
        print(f"📊 Found {len(users)} users in database:")
        
        for user in users:
            print(f"   - ID: {user.id}")
            print(f"     Email: {user.email}")
            print(f"     Active: {user.is_active}")
            print(f"     Last Login: {user.last_login}")
            print()
        
        if users:
            print("🧪 Testing update_last_login() on first user...")
            test_user = users[0]
            print(f"   - Before: {test_user.last_login}")
            
            # Test the update method
            test_user.update_last_login()
            print(f"   - After update_last_login(): {test_user.last_login}")
            
            # Commit the change
            print("   - Committing change...")
            db.commit()
            print("   - ✅ Commit successful!")
            
            # Refresh and check
            db.refresh(test_user)
            print(f"   - After refresh: {test_user.last_login}")
            
        else:
            print("❌ No users found in database!")
            
    except Exception as e:
        print(f"❌ Error: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    main()
