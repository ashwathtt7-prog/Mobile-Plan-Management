#!/usr/bin/env python3
"""
Test the exact login flow to debug the SQLAlchemy issue.
"""
import sys
import os
import asyncio

# Add the project root to Python path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

from sqlalchemy.orm import Session
from sqlalchemy import or_
from database import SessionLocal

# Import only what we need to avoid circular imports
try:
    from app.utils.validation import normalize_email
    from app.utils.security import verify_password  
except ImportError:
    print("❌ Import error - will test basic flow only")
    normalize_email = lambda x: x.lower().strip()
    verify_password = lambda stored, plain: stored == plain

def test_login_flow():
    print("🔍 Testing Login Flow")
    print("=" * 50)
    
    db = SessionLocal()
    
    try:
        # Import User model (after session creation to avoid some circular imports)
        from app.models.user import User
        
        # Simulate login flow
        email = "admin@mobileplan.com"
        normalized_email = normalize_email(email)
        
        print(f"🔐 Testing login for: {normalized_email}")
        
        # Find user (exact same query as in auth_service)
        user = db.query(User).filter(
            or_(
                User.email == normalized_email,
                User.mobile == normalized_email
            )
        ).first()
        
        if not user:
            print("❌ User not found!")
            return
        
        print(f"✅ User found: {user.email} (ID: {user.id})")
        print(f"   - Is Active: {user.is_active}")
        print(f"   - Current last_login: {user.last_login}")
        
        # Check if user is attached to session
        from sqlalchemy.orm import object_session
        session = object_session(user)
        print(f"   - Object session: {session}")
        print(f"   - Session is our session: {session is db}")
        
        # Test update_last_login
        print("\n🧪 Testing update_last_login()...")
        old_last_login = user.last_login
        user.update_last_login()
        new_last_login = user.last_login
        
        print(f"   - Before: {old_last_login}")
        print(f"   - After: {new_last_login}")
        print(f"   - Changed: {old_last_login != new_last_login}")
        
        # Check if object is dirty (should be true if changes are tracked)
        from sqlalchemy.orm import attributes
        print(f"   - Object is dirty: {attributes.instance_state(user).modified}")
        print(f"   - Session dirty objects: {len(db.dirty)}")
        
        # Try commit
        print("\n💾 Attempting commit...")
        try:
            db.commit()
            print("   - ✅ Commit successful!")
            
            # Refresh and check
            db.refresh(user)
            print(f"   - After refresh: {user.last_login}")
            
        except Exception as commit_error:
            print(f"   - ❌ Commit failed: {commit_error}")
            db.rollback()
        
    except Exception as e:
        print(f"❌ Error in test: {e}")
        import traceback
        traceback.print_exc()
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    test_login_flow()
