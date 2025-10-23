"""
Profile service layer for user profile and payment method management.

This module provides comprehensive profile management services including user profile
updates, notification preferences, and payment method management with proper error
handling and validation.
"""

import logging
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from uuid import UUID

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy import and_, or_

from app.models.user_profile import UserProfile
from app.models.payment_method import PaymentMethod, PaymentType
from app.models.user import User
from app.schemas.profile import (
    UserProfileResponse, UserProfileUpdate, UserProfileCreate
)
from app.schemas.payment import (
    PaymentMethodCreate, PaymentMethodUpdate, PaymentMethodResponse
)
from app.utils.validators import validate_pincode, sanitize_input
from app.utils.exceptions import (
    UserNotFoundException, ValidationException, ConflictException,
    NotFoundException
)


# Setup logger
logger = logging.getLogger(__name__)


class ProfileService:
    """
    Profile service for user profile and payment method management.
    
    This service handles all profile-related operations including:
    - User profile creation and updates
    - Notification preference management
    - Payment method management
    - Address validation and updates
    """
    
    @staticmethod
    async def get_user_profile(db: Session, user_id: UUID) -> UserProfileResponse:
        """
        Get user profile by user ID.
        
        Args:
            db: Database session
            user_id: User ID
            
        Returns:
            UserProfileResponse: User profile data
            
        Raises:
            UserNotFoundException: If user not found
            NotFoundException: If profile not found
        """
        logger.info(f"Getting user profile for user ID: {user_id}")
        
        try:
            # Check if user exists
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                logger.warning(f"User not found: {user_id}")
                raise UserNotFoundException()
            
            # Get profile
            profile = db.query(UserProfile).filter(UserProfile.user_id == user_id).first()
            if not profile:
                logger.warning(f"Profile not found for user: {user_id}")
                raise NotFoundException("User profile not found")
            
            logger.info(f"Profile retrieved successfully for user: {user_id}")
            
            return UserProfileResponse(
                id=profile.id,
                user_id=profile.user_id,
                address=profile.address,
                city=profile.city,
                state=profile.state,
                pincode=profile.pincode,
                preferred_language=profile.preferred_language,
                notification_preferences=profile.notification_preferences,
                created_at=profile.created_at,
                updated_at=profile.updated_at
            )
            
        except (UserNotFoundException, NotFoundException):
            raise
        except Exception as e:
            logger.error(f"Error getting user profile: {e}")
            raise ValidationException("An error occurred while retrieving profile")
    
    @staticmethod
    async def create_user_profile(db: Session, user_id: UUID, profile_data: UserProfileCreate) -> UserProfileResponse:
        """
        Create user profile.
        
        Args:
            db: Database session
            user_id: User ID
            profile_data: Profile creation data
            
        Returns:
            UserProfileResponse: Created profile data
            
        Raises:
            UserNotFoundException: If user not found
            ConflictException: If profile already exists
            ValidationException: If validation fails
        """
        logger.info(f"Creating user profile for user ID: {user_id}")
        
        try:
            # Check if user exists
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                logger.warning(f"User not found: {user_id}")
                raise UserNotFoundException()
            
            # Check if profile already exists
            existing_profile = db.query(UserProfile).filter(UserProfile.user_id == user_id).first()
            if existing_profile:
                logger.warning(f"Profile already exists for user: {user_id}")
                raise ConflictException("User profile already exists")
            
            # Validate data
            if profile_data.pincode and not validate_pincode(profile_data.pincode):
                raise ValidationException("Invalid PIN code format")
            
            # Sanitize inputs
            address = sanitize_input(profile_data.address) if profile_data.address else None
            city = sanitize_input(profile_data.city) if profile_data.city else None
            state = sanitize_input(profile_data.state) if profile_data.state else None
            
            # Create profile
            new_profile = UserProfile(
                user_id=user_id,
                address=address,
                city=city,
                state=state,
                pincode=profile_data.pincode,
                preferred_language=profile_data.preferred_language or "en",
                notification_preferences=profile_data.notification_preferences or {
                    "email": True,
                    "sms": True,
                    "push": True,
                    "plan_recommendations": True,
                    "usage_alerts": True
                }
            )
            
            db.add(new_profile)
            db.commit()
            db.refresh(new_profile)
            
            logger.info(f"Profile created successfully for user: {user_id}")
            
            return UserProfileResponse(
                id=new_profile.id,
                user_id=new_profile.user_id,
                address=new_profile.address,
                city=new_profile.city,
                state=new_profile.state,
                pincode=new_profile.pincode,
                preferred_language=new_profile.preferred_language,
                notification_preferences=new_profile.notification_preferences,
                created_at=new_profile.created_at,
                updated_at=new_profile.updated_at
            )
            
        except (UserNotFoundException, ConflictException, ValidationException):
            db.rollback()
            raise
        except IntegrityError as e:
            db.rollback()
            logger.error(f"Database integrity error during profile creation: {e}")
            raise ConflictException("Profile already exists for this user")
        except SQLAlchemyError as e:
            db.rollback()
            logger.error(f"Database error during profile creation: {e}")
            raise ValidationException("Database error occurred during profile creation")
        except Exception as e:
            db.rollback()
            logger.error(f"Unexpected error during profile creation: {e}")
            raise ValidationException("An unexpected error occurred during profile creation")
    
    @staticmethod
    async def update_user_profile(db: Session, user_id: UUID, profile_data: UserProfileUpdate) -> UserProfileResponse:
        """
        Update user profile with provided data.
        
        Args:
            db: Database session
            user_id: User ID
            profile_data: Profile update data
            
        Returns:
            UserProfileResponse: Updated profile data
            
        Raises:
            UserNotFoundException: If user not found
            NotFoundException: If profile not found
            ValidationException: If validation fails
        """
        logger.info(f"Updating user profile for user ID: {user_id}")
        
        try:
            # Check if user exists
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                logger.warning(f"User not found: {user_id}")
                raise UserNotFoundException()
            
            # Get existing profile
            profile = db.query(UserProfile).filter(UserProfile.user_id == user_id).first()
            if not profile:
                logger.warning(f"Profile not found for user: {user_id}")
                raise NotFoundException("User profile not found")
            
            # Validate data
            if profile_data.pincode and not validate_pincode(profile_data.pincode):
                raise ValidationException("Invalid PIN code format")
            
            # Update only provided fields
            update_data = profile_data.model_dump(exclude_unset=True)
            
            for field, value in update_data.items():
                if field in ["address", "city", "state"] and value:
                    # Sanitize text inputs
                    setattr(profile, field, sanitize_input(value))
                elif hasattr(profile, field):
                    setattr(profile, field, value)
            
            # Update timestamp
            profile.updated_at = datetime.now(timezone.utc)
            
            db.commit()
            db.refresh(profile)
            
            logger.info(f"Profile updated successfully for user: {user_id}")
            
            return UserProfileResponse(
                id=profile.id,
                user_id=profile.user_id,
                address=profile.address,
                city=profile.city,
                state=profile.state,
                pincode=profile.pincode,
                preferred_language=profile.preferred_language,
                notification_preferences=profile.notification_preferences,
                created_at=profile.created_at,
                updated_at=profile.updated_at
            )
            
        except (UserNotFoundException, NotFoundException, ValidationException):
            db.rollback()
            raise
        except SQLAlchemyError as e:
            db.rollback()
            logger.error(f"Database error during profile update: {e}")
            raise ValidationException("Database error occurred during profile update")
        except Exception as e:
            db.rollback()
            logger.error(f"Unexpected error during profile update: {e}")
            raise ValidationException("An unexpected error occurred during profile update")
    
    @staticmethod
    async def update_notification_preferences(db: Session, user_id: UUID, preferences: Dict[str, bool]) -> Dict[str, Any]:
        """
        Update user notification preferences.
        
        Args:
            db: Database session
            user_id: User ID
            preferences: Notification preferences dictionary
            
        Returns:
            Dict with updated preferences
            
        Raises:
            UserNotFoundException: If user not found
            NotFoundException: If profile not found
            ValidationException: If validation fails
        """
        logger.info(f"Updating notification preferences for user ID: {user_id}")
        
        try:
            # Check if user exists
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                logger.warning(f"User not found: {user_id}")
                raise UserNotFoundException()
            
            # Get profile
            profile = db.query(UserProfile).filter(UserProfile.user_id == user_id).first()
            if not profile:
                logger.warning(f"Profile not found for user: {user_id}")
                raise NotFoundException("User profile not found")
            
            # Validate preferences structure
            valid_preference_keys = {
                "email", "sms", "push", "plan_recommendations", 
                "usage_alerts", "promotional", "security_alerts"
            }
            
            for key, value in preferences.items():
                if key not in valid_preference_keys:
                    raise ValidationException(f"Invalid preference key: {key}")
                if not isinstance(value, bool):
                    raise ValidationException(f"Preference value must be boolean: {key}")
            
            # Update preferences
            current_prefs = profile.notification_preferences or {}
            current_prefs.update(preferences)
            profile.notification_preferences = current_prefs
            profile.updated_at = datetime.now(timezone.utc)
            
            db.commit()
            
            logger.info(f"Notification preferences updated for user: {user_id}")
            
            return {
                "message": "Notification preferences updated successfully",
                "preferences": profile.notification_preferences
            }
            
        except (UserNotFoundException, NotFoundException, ValidationException):
            db.rollback()
            raise
        except SQLAlchemyError as e:
            db.rollback()
            logger.error(f"Database error during preference update: {e}")
            raise ValidationException("Database error occurred during preference update")
        except Exception as e:
            db.rollback()
            logger.error(f"Unexpected error during preference update: {e}")
            raise ValidationException("An unexpected error occurred during preference update")
    
    @staticmethod
    async def add_payment_method(db: Session, user_id: UUID, payment_data: PaymentMethodCreate) -> PaymentMethodResponse:
        """
        Add new payment method for user.
        
        Args:
            db: Database session
            user_id: User ID
            payment_data: Payment method data
            
        Returns:
            PaymentMethodResponse: Created payment method
            
        Raises:
            UserNotFoundException: If user not found
            ValidationException: If validation fails
        """
        logger.info(f"Adding payment method for user ID: {user_id}")
        
        try:
            # Check if user exists
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                logger.warning(f"User not found: {user_id}")
                raise UserNotFoundException()
            
            # Validate payment method data
            payment_type = PaymentType(payment_data.payment_type)
            
            # Validate based on payment type
            if payment_type in [PaymentType.CREDIT_CARD, PaymentType.DEBIT_CARD]:
                if not payment_data.last_four_digits or len(payment_data.last_four_digits) != 4:
                    raise ValidationException("Last four digits are required for card payments")
                if not payment_data.last_four_digits.isdigit():
                    raise ValidationException("Last four digits must be numeric")
            
            elif payment_type == PaymentType.UPI:
                if not payment_data.upi_id or "@" not in payment_data.upi_id:
                    raise ValidationException("Valid UPI ID is required for UPI payments")
            
            # If this is being set as default, unset other default methods
            if payment_data.is_default:
                db.query(PaymentMethod).filter(
                    and_(
                        PaymentMethod.user_id == user_id,
                        PaymentMethod.is_default == True
                    )
                ).update({"is_default": False})
            
            # Create payment method
            new_payment_method = PaymentMethod(
                user_id=user_id,
                payment_type=payment_type,
                provider_name=sanitize_input(payment_data.provider_name),
                last_four_digits=payment_data.last_four_digits,
                upi_id=payment_data.upi_id,
                is_default=payment_data.is_default
            )
            
            db.add(new_payment_method)
            db.commit()
            db.refresh(new_payment_method)
            
            logger.info(f"Payment method added successfully for user: {user_id}")
            
            return PaymentMethodResponse(
                id=new_payment_method.id,
                user_id=new_payment_method.user_id,
                payment_type=new_payment_method.payment_type.value,
                provider_name=new_payment_method.provider_name,
                last_four_digits=new_payment_method.last_four_digits,
                upi_id=new_payment_method.upi_id,
                is_default=new_payment_method.is_default,
                is_active=new_payment_method.is_active,
                created_at=new_payment_method.created_at,
                updated_at=new_payment_method.updated_at
            )
            
        except (UserNotFoundException, ValidationException):
            db.rollback()
            raise
        except ValueError as e:
            db.rollback()
            logger.error(f"Invalid payment type: {e}")
            raise ValidationException("Invalid payment type")
        except SQLAlchemyError as e:
            db.rollback()
            logger.error(f"Database error during payment method creation: {e}")
            raise ValidationException("Database error occurred during payment method creation")
        except Exception as e:
            db.rollback()
            logger.error(f"Unexpected error during payment method creation: {e}")
            raise ValidationException("An unexpected error occurred during payment method creation")
    
    @staticmethod
    async def get_payment_methods(db: Session, user_id: UUID) -> List[PaymentMethodResponse]:
        """
        Get all active payment methods for user.
        
        Args:
            db: Database session
            user_id: User ID
            
        Returns:
            List[PaymentMethodResponse]: List of payment methods
            
        Raises:
            UserNotFoundException: If user not found
        """
        logger.info(f"Getting payment methods for user ID: {user_id}")
        
        try:
            # Check if user exists
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                logger.warning(f"User not found: {user_id}")
                raise UserNotFoundException()
            
            # Get payment methods
            payment_methods = db.query(PaymentMethod).filter(
                and_(
                    PaymentMethod.user_id == user_id,
                    PaymentMethod.is_active == True
                )
            ).order_by(
                PaymentMethod.is_default.desc(),
                PaymentMethod.created_at.desc()
            ).all()
            
            logger.info(f"Retrieved {len(payment_methods)} payment methods for user: {user_id}")
            
            return [
                PaymentMethodResponse(
                    id=pm.id,
                    user_id=pm.user_id,
                    payment_type=pm.payment_type.value,
                    provider_name=pm.provider_name,
                    last_four_digits=pm.last_four_digits,
                    upi_id=pm.upi_id,
                    is_default=pm.is_default,
                    is_active=pm.is_active,
                    created_at=pm.created_at,
                    updated_at=pm.updated_at
                )
                for pm in payment_methods
            ]
            
        except UserNotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error getting payment methods: {e}")
            raise ValidationException("An error occurred while retrieving payment methods")
    
    @staticmethod
    async def set_default_payment_method(db: Session, user_id: UUID, payment_id: UUID) -> Dict[str, Any]:
        """
        Set specified payment method as default.
        
        Args:
            db: Database session
            user_id: User ID
            payment_id: Payment method ID
            
        Returns:
            Dict with success message
            
        Raises:
            UserNotFoundException: If user not found
            NotFoundException: If payment method not found
            ValidationException: If validation fails
        """
        logger.info(f"Setting default payment method for user ID: {user_id}, payment ID: {payment_id}")
        
        try:
            # Check if user exists
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                logger.warning(f"User not found: {user_id}")
                raise UserNotFoundException()
            
            # Find payment method
            payment_method = db.query(PaymentMethod).filter(
                and_(
                    PaymentMethod.id == payment_id,
                    PaymentMethod.user_id == user_id,
                    PaymentMethod.is_active == True
                )
            ).first()
            
            if not payment_method:
                logger.warning(f"Payment method not found: {payment_id} for user: {user_id}")
                raise NotFoundException("Payment method not found")
            
            # Unset all other default flags for this user
            db.query(PaymentMethod).filter(
                and_(
                    PaymentMethod.user_id == user_id,
                    PaymentMethod.is_default == True
                )
            ).update({"is_default": False})
            
            # Set this one as default
            payment_method.set_as_default()
            
            db.commit()
            
            logger.info(f"Default payment method set successfully for user: {user_id}")
            
            return {
                "message": "Default payment method updated successfully",
                "payment_method_id": str(payment_id)
            }
            
        except (UserNotFoundException, NotFoundException):
            db.rollback()
            raise
        except SQLAlchemyError as e:
            db.rollback()
            logger.error(f"Database error during default payment method update: {e}")
            raise ValidationException("Database error occurred during update")
        except Exception as e:
            db.rollback()
            logger.error(f"Unexpected error during default payment method update: {e}")
            raise ValidationException("An unexpected error occurred during update")
    
    @staticmethod
    async def update_payment_method(db: Session, user_id: UUID, payment_id: UUID, payment_data: PaymentMethodUpdate) -> PaymentMethodResponse:
        """
        Update existing payment method.
        
        Args:
            db: Database session
            user_id: User ID
            payment_id: Payment method ID
            payment_data: Payment method update data
            
        Returns:
            PaymentMethodResponse: Updated payment method
            
        Raises:
            UserNotFoundException: If user not found
            NotFoundException: If payment method not found
            ValidationException: If validation fails
        """
        logger.info(f"Updating payment method for user ID: {user_id}, payment ID: {payment_id}")
        
        try:
            # Check if user exists
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                logger.warning(f"User not found: {user_id}")
                raise UserNotFoundException()
            
            # Find payment method
            payment_method = db.query(PaymentMethod).filter(
                and_(
                    PaymentMethod.id == payment_id,
                    PaymentMethod.user_id == user_id
                )
            ).first()
            
            if not payment_method:
                logger.warning(f"Payment method not found: {payment_id} for user: {user_id}")
                raise NotFoundException("Payment method not found")
            
            # Update only provided fields
            update_data = payment_data.model_dump(exclude_unset=True)
            
            # Handle default flag change
            if "is_default" in update_data and update_data["is_default"]:
                # Unset other default methods
                db.query(PaymentMethod).filter(
                    and_(
                        PaymentMethod.user_id == user_id,
                        PaymentMethod.is_default == True,
                        PaymentMethod.id != payment_id
                    )
                ).update({"is_default": False})
            
            # Update fields
            for field, value in update_data.items():
                if field == "provider_name" and value:
                    setattr(payment_method, field, sanitize_input(value))
                elif hasattr(payment_method, field):
                    setattr(payment_method, field, value)
            
            # Update timestamp
            payment_method.updated_at = datetime.now(timezone.utc)
            
            db.commit()
            db.refresh(payment_method)
            
            logger.info(f"Payment method updated successfully for user: {user_id}")
            
            return PaymentMethodResponse(
                id=payment_method.id,
                user_id=payment_method.user_id,
                payment_type=payment_method.payment_type.value,
                provider_name=payment_method.provider_name,
                last_four_digits=payment_method.last_four_digits,
                upi_id=payment_method.upi_id,
                is_default=payment_method.is_default,
                is_active=payment_method.is_active,
                created_at=payment_method.created_at,
                updated_at=payment_method.updated_at
            )
            
        except (UserNotFoundException, NotFoundException, ValidationException):
            db.rollback()
            raise
        except SQLAlchemyError as e:
            db.rollback()
            logger.error(f"Database error during payment method update: {e}")
            raise ValidationException("Database error occurred during payment method update")
        except Exception as e:
            db.rollback()
            logger.error(f"Unexpected error during payment method update: {e}")
            raise ValidationException("An unexpected error occurred during payment method update")
    
    @staticmethod
    async def delete_payment_method(db: Session, user_id: UUID, payment_id: UUID) -> Dict[str, Any]:
        """
        Delete (deactivate) payment method.
        
        Args:
            db: Database session
            user_id: User ID
            payment_id: Payment method ID
            
        Returns:
            Dict with success message
            
        Raises:
            UserNotFoundException: If user not found
            NotFoundException: If payment method not found
            ValidationException: If validation fails
        """
        logger.info(f"Deleting payment method for user ID: {user_id}, payment ID: {payment_id}")
        
        try:
            # Check if user exists
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                logger.warning(f"User not found: {user_id}")
                raise UserNotFoundException()
            
            # Find payment method
            payment_method = db.query(PaymentMethod).filter(
                and_(
                    PaymentMethod.id == payment_id,
                    PaymentMethod.user_id == user_id,
                    PaymentMethod.is_active == True
                )
            ).first()
            
            if not payment_method:
                logger.warning(f"Payment method not found: {payment_id} for user: {user_id}")
                raise NotFoundException("Payment method not found")
            
            # Deactivate payment method
            payment_method.deactivate()
            
            db.commit()
            
            logger.info(f"Payment method deleted successfully for user: {user_id}")
            
            return {
                "message": "Payment method deleted successfully",
                "payment_method_id": str(payment_id)
            }
            
        except (UserNotFoundException, NotFoundException):
            db.rollback()
            raise
        except SQLAlchemyError as e:
            db.rollback()
            logger.error(f"Database error during payment method deletion: {e}")
            raise ValidationException("Database error occurred during deletion")
        except Exception as e:
            db.rollback()
            logger.error(f"Unexpected error during payment method deletion: {e}")
            raise ValidationException("An unexpected error occurred during deletion")
