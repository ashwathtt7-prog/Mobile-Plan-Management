#!/usr/bin/env python3
"""
Debug UUID comparison between SQLAlchemy object and database.
"""
import sys
import os
import sqlite3

# Add the project root to Python path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

from sqlalchemy.orm import Session
from sqlalchemy import or_, text
from database import SessionLocal

def debug_uuid_issue():
    print("🔍 Debugging UUID Storage Issue")
    print("=" * 50)
    
    db = SessionLocal()
    
    try:
        from app.models.user import User
        
        # Get user via SQLAlchemy
        user = db.query(User).filter(User.email == "admin@mobileplan.com").first()
        
        if not user:
            print("❌ User not found!")
            return
        
        print(f"✅ User found via SQLAlchemy:")
        print(f"   - ID: {user.id}")
        print(f"   - ID type: {type(user.id)}")
        print(f"   - ID string: '{str(user.id)}'")
        print(f"   - Email: {user.email}")
        
        # Get same user via raw SQL to see how ID is stored
        result = db.execute(text("SELECT id, email FROM users WHERE email = :email"), 
                          {"email": "admin@mobileplan.com"}).fetchone()
        
        if result:
            raw_id, raw_email = result
            print(f"\n✅ Same user via raw SQL:")
            print(f"   - ID: {raw_id}")
            print(f"   - ID type: {type(raw_id)}")
            print(f"   - ID string: '{str(raw_id)}'")
            print(f"   - Email: {raw_email}")
            
            # Compare IDs
            print(f"\n🔍 ID Comparison:")
            print(f"   - IDs equal: {user.id == raw_id}")
            print(f"   - String comparison: {str(user.id) == str(raw_id)}")
        
        # Try a test update using raw SQL to confirm the ID works
        print(f"\n🧪 Testing raw SQL UPDATE...")
        result = db.execute(
            text("UPDATE users SET full_name = :name WHERE id = :id"),
            {"name": user.full_name, "id": str(user.id)}
        )
        print(f"   - Rows affected by raw SQL: {result.rowcount}")
        
        # Rollback to avoid actual changes
        db.rollback()
        
        # Try the SQLAlchemy update again but with debugging
        print(f"\n🧪 Testing SQLAlchemy UPDATE with debug...")
        
        # Manual update using SQLAlchemy but bypassing the ORM
        result = db.execute(
            text("UPDATE users SET last_login = :timestamp WHERE id = :id"),
            {
                "timestamp": "2025-10-23T08:40:00.000000+00:00",
                "id": str(user.id)
            }
        )
        print(f"   - Rows affected by SQLAlchemy text(): {result.rowcount}")
        
        db.rollback()
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    debug_uuid_issue()
