#!/usr/bin/env python3
"""
Database reset script.

This script backs up existing data (optional), drops all tables,
recreates all tables, and reseeds the database with fresh test data.
"""

import logging
import sys
import os
import shutil
from datetime import datetime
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
            logging.FileHandler('logs/db_reset.log', mode='a')
        ]
    )


def backup_database(backup_dir: str = "backups") -> bool:
    """
    Create a backup of the existing database.
    
    Args:
        backup_dir: Directory to store backups
        
    Returns:
        bool: True if backup was successful
    """
    logger = logging.getLogger(__name__)
    
    try:
        # Create backup directory if it doesn't exist
        os.makedirs(backup_dir, exist_ok=True)
        
        # Source database file
        db_file = "app.db"
        
        if not os.path.exists(db_file):
            logger.info("ℹ️ No existing database file to backup")
            return True
        
        # Create backup filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_filename = f"app_backup_{timestamp}.db"
        backup_path = os.path.join(backup_dir, backup_filename)
        
        # Copy database file
        shutil.copy2(db_file, backup_path)
        
        logger.info(f"💾 Database backed up to: {backup_path}")
        
        # Keep only last 5 backups
        cleanup_old_backups(backup_dir, max_backups=5)
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Database backup failed: {e}")
        return False


def cleanup_old_backups(backup_dir: str, max_backups: int = 5):
    """
    Remove old backup files, keeping only the most recent ones.
    
    Args:
        backup_dir: Directory containing backups
        max_backups: Maximum number of backups to keep
    """
    logger = logging.getLogger(__name__)
    
    try:
        # Get all backup files
        backup_files = []
        for file in os.listdir(backup_dir):
            if file.startswith("app_backup_") and file.endswith(".db"):
                file_path = os.path.join(backup_dir, file)
                backup_files.append((file_path, os.path.getctime(file_path)))
        
        # Sort by creation time (newest first)
        backup_files.sort(key=lambda x: x[1], reverse=True)
        
        # Remove old backups if we have more than max_backups
        if len(backup_files) > max_backups:
            for file_path, _ in backup_files[max_backups:]:
                os.remove(file_path)
                logger.info(f"🗑️ Removed old backup: {os.path.basename(file_path)}")
        
    except Exception as e:
        logger.warning(f"⚠️ Failed to cleanup old backups: {e}")


def reset_database(create_backup: bool = True):
    """
    Reset database completely.
    
    This function:
    1. Optionally creates a backup of existing data
    2. Drops all existing tables
    3. Creates all tables from models
    4. Seeds the database with fresh test data
    
    Args:
        create_backup: Whether to create a backup before reset
    """
    logger = logging.getLogger(__name__)
    
    try:
        logger.info("🔄 Starting database reset...")
        
        # Step 1: Create backup (optional)
        if create_backup:
            logger.info("💾 Creating database backup...")
            if not backup_database():
                logger.warning("⚠️ Backup failed, but continuing with reset...")
        else:
            logger.info("ℹ️ Skipping database backup")
        
        # Step 2: Drop all tables
        logger.info("🗑️ Dropping all existing tables...")
        drop_all_tables()
        logger.info("✅ All tables dropped successfully")
        
        # Step 3: Create all tables
        logger.info("🏗️ Creating all tables...")
        create_tables()
        logger.info("✅ All tables created successfully")
        
        # Step 4: Seed database with fresh test data
        logger.info("🌱 Seeding database with fresh test data...")
        with get_db_session() as db:
            seed_result = seed_database(db)
            
            if seed_result["status"] == "success":
                logger.info("✅ Database seeded successfully")
                
                # Log created users
                users = seed_result["data"]["users"]
                created_users = [u for u in users if u.get("status") == "created"]
                logger.info(f"📊 Created {len(created_users)} fresh test users:")
                for user in created_users:
                    logger.info(f"   - {user['email']} ({user['full_name']})")
                
            else:
                logger.error(f"❌ Database seeding failed: {seed_result['message']}")
                return False
        
        logger.info("🎉 Database reset completed successfully!")
        logger.info("")
        logger.info("📋 Reset Summary:")
        logger.info("   - Database: Completely reset")
        logger.info("   - Tables: Recreated from models")
        logger.info("   - Test data: Fresh seed data loaded")
        logger.info("   - Backup: Created (if requested)")
        logger.info("")
        logger.info("🚀 Database is ready for use!")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Database reset failed: {e}")
        logger.exception("Full error traceback:")
        return False


def main():
    """Main entry point."""
    setup_logging()
    logger = logging.getLogger(__name__)
    
    logger.info("Database Reset Script")
    logger.info("=" * 50)
    
    # Parse command line arguments
    create_backup = True
    if len(sys.argv) > 1 and sys.argv[1] == "--no-backup":
        create_backup = False
        logger.info("⚠️ Running without backup creation")
    
    # Ensure required directories exist
    os.makedirs("logs", exist_ok=True)
    os.makedirs("backups", exist_ok=True)
    
    # Confirm reset operation
    logger.info("⚠️ This will completely reset the database!")
    if create_backup:
        logger.info("💾 A backup will be created before reset")
    else:
        logger.info("🚨 NO BACKUP will be created!")
    
    response = input("Are you sure you want to continue? (y/N): ")
    if response.lower() != 'y':
        logger.info("❌ Database reset cancelled by user")
        sys.exit(0)
    
    success = reset_database(create_backup)
    
    if success:
        logger.info("✅ Database reset successful!")
        sys.exit(0)
    else:
        logger.error("❌ Database reset failed!")
        sys.exit(1)


if __name__ == "__main__":
    main()
