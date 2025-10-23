#!/usr/bin/env python3
"""
Simple database query test script.
"""
import sqlite3
from datetime import datetime, timezone

def main():
    print("🔍 Direct Database Query Test")
    print("=" * 50)
    
    # Connect directly to SQLite
    conn = sqlite3.connect('app.db')
    cursor = conn.cursor()
    
    try:
        # Check users
        cursor.execute("SELECT id, email, is_active, last_login FROM users")
        users = cursor.fetchall()
        
        print(f"📊 Found {len(users)} users:")
        for user in users:
            user_id, email, is_active, last_login = user
            print(f"   - ID: {user_id}")
            print(f"     Email: {email}")
            print(f"     Active: {is_active}")
            print(f"     Last Login: {last_login}")
            print()
        
        if users:
            # Test updating first user's last_login
            test_user_id = users[0][0]
            test_email = users[0][1]
            current_time = datetime.now(timezone.utc).isoformat()
            
            print(f"🧪 Testing UPDATE on user: {test_email}")
            print(f"   - New timestamp: {current_time}")
            
            # Try the UPDATE
            cursor.execute(
                "UPDATE users SET last_login = ? WHERE id = ?",
                (current_time, test_user_id)
            )
            
            # Check how many rows were affected
            rows_affected = cursor.rowcount
            print(f"   - Rows affected: {rows_affected}")
            
            if rows_affected > 0:
                print("   - ✅ UPDATE successful!")
                conn.commit()
                
                # Verify the change
                cursor.execute("SELECT last_login FROM users WHERE id = ?", (test_user_id,))
                new_last_login = cursor.fetchone()[0]
                print(f"   - Verified new value: {new_last_login}")
            else:
                print("   - ❌ UPDATE failed - no rows affected!")
        
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    main()
