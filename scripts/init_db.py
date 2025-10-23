#!/usr/bin/env python3
"""
Database initialization script.

This script drops all existing tables, creates new tables,
and seeds the database with test data.
"""

import logging
import sys
import os
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from database import engine, drop_all_tables, create_tables, get_db_session
from app.database.seed_data import main as seed_database


def setup_logging():
    """Setup logging configuration."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s | %(name)s | %(levelname)s | %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler('logs/db_init.log', mode='a')
        ]
    )


def init_database():
    """
    Initialize database from scratch.
    
    This function:
    1. Drops all existing tables
    2. Creates all tables from models
    3. Seeds the database with test data
    """
    logger = logging.getLogger(__name__)
    
    try:
        logger.info("🚀 Starting database initialization...")
        
        # Step 1: Drop all tables
        logger.info("🗑️ Dropping all existing tables...")
        drop_all_tables()
        logger.info("✅ All tables dropped successfully")
        
        # Step 2: Create all tables
        logger.info("🏗️ Creating all tables...")
        create_tables()
        logger.info("✅ All tables created successfully")
        
        # Step 3: Seed database with test data
        logger.info("🌱 Seeding database with test data...")
        with get_db_session() as db:
            seed_result = seed_database(db)
            
            if seed_result["status"] == "success":
                logger.info("✅ Database seeded successfully")
                
                # Log created users
                users = seed_result["data"]["users"]
                created_users = [u for u in users if u.get("status") == "created"]
                logger.info(f"📊 Created {len(created_users)} test users:")
                for user in created_users:
                    logger.info(f"   - {user['email']} ({user['full_name']})")
                
            elif seed_result["status"] == "skipped":
                logger.info("ℹ️ Database seeding skipped (already seeded)")
            else:
                logger.error(f"❌ Database seeding failed: {seed_result['message']}")
                return False
        
        logger.info("🎉 Database initialization completed successfully!")
        logger.info("")
        logger.info("📋 Summary:")
        logger.info("   - Database: SQLite (app.db)")
        logger.info("   - Tables: users, user_profiles, payment_methods, otps")
        logger.info("   - Test users: 3 (admin + 2 regular users)")
        logger.info("   - Authentication: Ready")
        logger.info("")
        logger.info("🚀 You can now start the application server!")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Database initialization failed: {e}")
        logger.exception("Full error traceback:")
        return False


def main():
    """Main entry point."""
    setup_logging()
    logger = logging.getLogger(__name__)
    
    logger.info("Database Initialization Script")
    logger.info("=" * 50)
    
    # Ensure logs directory exists
    os.makedirs("logs", exist_ok=True)
    
    success = init_database()
    
    if success:
        logger.info("✅ Database initialization successful!")
        sys.exit(0)
    else:
        logger.error("❌ Database initialization failed!")
        sys.exit(1)


if __name__ == "__main__":
    main()
