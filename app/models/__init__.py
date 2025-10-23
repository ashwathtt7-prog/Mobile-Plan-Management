"""
Database models for the mobile plan management application.

This module imports all database models and provides utilities
for database operations and table creation.
"""

import logging
from sqlalchemy.exc import SQLAlchemyError

# Import Base from database module
from database import Base, engine

# Import all model classes
from .user import User
from .user_profile import UserProfile
from .otp import OTP, OTPType
from .payment_method import PaymentMethod, PaymentType

# Make models available at package level
__all__ = [
    "Base",
    "User",
    "UserProfile", 
    "OTP",
    "OTPType",
    "PaymentMethod",
    "PaymentType",
    "create_all_tables",
    "drop_all_tables",
]

logger = logging.getLogger(__name__)


def create_all_tables() -> bool:
    """
    Create all database tables.
    
    This function creates all tables defined by the models.
    Should be used for development or initial setup.
    
    Returns:
        bool: True if tables were created successfully, False otherwise
    """
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("All database tables created successfully")
        return True
    except SQLAlchemyError as e:
        logger.error(f"Failed to create database tables: {e}")
        return False
    except Exception as e:
        logger.error(f"Unexpected error creating database tables: {e}")
        return False


def drop_all_tables() -> bool:
    """
    Drop all database tables.
    
    WARNING: This will delete all data in the database!
    Should only be used for testing or development.
    
    Returns:
        bool: True if tables were dropped successfully, False otherwise
    """
    try:
        Base.metadata.drop_all(bind=engine)
        logger.warning("All database tables dropped successfully")
        return True
    except SQLAlchemyError as e:
        logger.error(f"Failed to drop database tables: {e}")
        return False
    except Exception as e:
        logger.error(f"Unexpected error dropping database tables: {e}")
        return False


def get_table_names() -> list[str]:
    """
    Get list of all table names defined by models.
    
    Returns:
        list[str]: List of table names
    """
    return list(Base.metadata.tables.keys())


def table_exists(table_name: str) -> bool:
    """
    Check if a specific table exists in the database.
    
    Args:
        table_name: Name of the table to check
        
    Returns:
        bool: True if table exists, False otherwise
    """
    try:
        return engine.dialect.has_table(engine.connect(), table_name)
    except Exception as e:
        logger.error(f"Error checking if table '{table_name}' exists: {e}")
        return False
