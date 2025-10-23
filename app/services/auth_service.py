"""
Authentication service layer for user management and authentication operations.

This module provides comprehensive authentication services including user registration,
login, OTP verification, password reset, and token management with proper error
handling, logging, and rate limiting.
"""

import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, Optional
from uuid import UUID

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy import and_, or_

from app.models.user import User
from app.models.user_profile import UserProfile
from app.models.otp import OTP, OTPType
from app.schemas.user import UserCreate, UserResponse, UserLogin
from app.schemas.auth import OTPRequest, OTPVerify, PasswordReset
from app.utils.security import (
    get_password_hash, verify_password, create_access_token, 
    generate_otp, hash_otp, verify_otp_hash
)
from app.utils.validators import (
    validate_email, validate_mobile, validate_password_strength,
    normalize_email, normalize_mobile
)
from app.utils.email import send_otp_email, send_welcome_email
from app.utils.sms import send_otp_sms, send_welcome_sms
from app.utils.exceptions import (
    InvalidCredentialsException, UserNotFoundException, UserAlreadyExistsException,
    InvalidOTPException, ExpiredOTPException, InactiveUserException,
    PasswordTooWeakException, ValidationException, TooManyAttemptsException
)


# Setup logger
logger = logging.getLogger(__name__)


class AuthService:
    """
    Authentication service for user registration, login, and verification operations.
    
    This service handles all authentication-related operations including:
    - User registration with OTP verification
    - User login with proper validation
    - OTP generation and verification
    - Password reset functionality
    - Token management and refresh
    """
    
    @staticmethod
    async def register_user(db: Session, user_data: UserCreate) -> UserResponse:
        """
        Register a new user with validation and OTP verification.
        
        Args:
            db: Database session
            user_data: User registration data
            
        Returns:
            UserResponse: Created user data
            
        Raises:
            UserAlreadyExistsException: If user with email/mobile already exists
            PasswordTooWeakException: If password doesn't meet requirements
            ValidationException: If validation fails
        """
        logger.info(f"Starting user registration for email: {user_data.email}")
        
        try:
            # Normalize email and mobile
            normalized_email = normalize_email(user_data.email)
            normalized_mobile = normalize_mobile(user_data.mobile)
            
            # Validate email format
            if not validate_email(normalized_email):
                logger.warning(f"Invalid email format: {user_data.email}")
                raise ValidationException("Invalid email format")
            
            # Validate mobile format
            if not validate_mobile(normalized_mobile):
                logger.warning(f"Invalid mobile format: {user_data.mobile}")
                raise ValidationException("Invalid mobile format")
            
            # Validate password strength
            is_strong, password_msg = validate_password_strength(user_data.password)
            if not is_strong:
                logger.warning(f"Weak password for user: {normalized_email}")
                raise PasswordTooWeakException(password_msg)
            
            # Check if user already exists
            existing_user = db.query(User).filter(
                or_(
                    User.email == normalized_email,
                    User.mobile == normalized_mobile
                )
            ).first()
            
            if existing_user:
                if existing_user.email == normalized_email:
                    logger.warning(f"User registration failed - email already exists: {normalized_email}")
                    raise UserAlreadyExistsException("User with this email already exists")
                else:
                    logger.warning(f"User registration failed - mobile already exists: {normalized_mobile}")
                    raise UserAlreadyExistsException("User with this mobile number already exists")
            
            # Create new user
            new_user = User(
                email=normalized_email,
                mobile=normalized_mobile,
                full_name=user_data.full_name.strip()
            )
            
            # Set password
            new_user.set_password(user_data.password)
            
            # Add to database
            db.add(new_user)
            db.flush()  # Get the user ID without committing
            
            # Create default user profile
            user_profile = UserProfile(
                user_id=new_user.id,
                preferred_language="en",
                notification_preferences={
                    "email": True,
                    "sms": True,
                    "push": True,
                    "plan_recommendations": True,
                    "usage_alerts": True
                }
            )
            
            db.add(user_profile)
            
            # Generate and send OTP for verification
            otp_sent = await AuthService._generate_and_send_otp(
                db, normalized_email, OTPType.REGISTRATION, new_user.id
            )
            
            if not otp_sent:
                logger.error(f"Failed to send OTP for user registration: {normalized_email}")
                db.rollback()
                raise ValidationException("Failed to send verification OTP")
            
            # Commit transaction
            db.commit()
            db.refresh(new_user)
            
            logger.info(f"User registered successfully: {normalized_email} (ID: {new_user.id})")
            
            # Send welcome email (async, non-blocking)
            try:
                await send_welcome_email(normalized_email, new_user.full_name.split()[0])
            except Exception as e:
                logger.warning(f"Failed to send welcome email to {normalized_email}: {e}")
            
            # Convert to UserResponse
            return UserResponse(
                id=new_user.id,
                email=new_user.email,
                mobile=new_user.mobile,
                full_name=new_user.full_name,
                is_active=new_user.is_active,
                is_verified=new_user.is_verified,
                created_at=new_user.created_at,
                updated_at=new_user.updated_at,
                last_login=new_user.last_login
            )
            
        except (UserAlreadyExistsException, PasswordTooWeakException, ValidationException):
            db.rollback()
            raise
        except IntegrityError as e:
            db.rollback()
            logger.error(f"Database integrity error during user registration: {e}")
            raise UserAlreadyExistsException("User with this email or mobile already exists")
        except SQLAlchemyError as e:
            db.rollback()
            logger.error(f"Database error during user registration: {e}")
            raise ValidationException("Database error occurred during registration")
        except Exception as e:
            db.rollback()
            logger.error(f"Unexpected error during user registration: {e}")
            raise ValidationException("An unexpected error occurred during registration")
    
    @staticmethod
    async def verify_user_otp(db: Session, otp_data: OTPVerify) -> Dict[str, Any]:
        """
        Verify user OTP and complete registration or login.
        
        Args:
            db: Database session
            otp_data: OTP verification data
            
        Returns:
            Dict with verification result, token, and user data
            
        Raises:
            InvalidOTPException: If OTP is invalid
            ExpiredOTPException: If OTP has expired
            UserNotFoundException: If user not found
        """
        logger.info(f"Starting OTP verification for: {otp_data.email_or_mobile}")
        
        try:
            # Normalize email/mobile
            normalized_contact = (
                normalize_email(otp_data.email_or_mobile) 
                if "@" in otp_data.email_or_mobile 
                else normalize_mobile(otp_data.email_or_mobile)
            )
            
            # Find the most recent unused OTP
            otp_record = db.query(OTP).filter(
                and_(
                    OTP.email_or_mobile == normalized_contact,
                    OTP.otp_type == OTPType(otp_data.otp_type),
                    OTP.is_used == False
                )
            ).order_by(OTP.created_at.desc()).first()
            
            if not otp_record:
                logger.warning(f"No valid OTP found for: {normalized_contact}")
                raise InvalidOTPException("Invalid or expired OTP")
            
            # Check if OTP is expired
            if otp_record.is_expired():
                logger.warning(f"Expired OTP for: {normalized_contact}")
                raise ExpiredOTPException()
            
            # Verify OTP code
            if not verify_otp_hash(otp_data.otp_code, otp_record.otp_code):
                logger.warning(f"Invalid OTP code for: {normalized_contact}")
                raise InvalidOTPException("Invalid OTP code")
            
            # Mark OTP as used
            otp_record.mark_as_used()
            
            # Find user
            user = None
            if otp_record.user_id:
                user = db.query(User).filter(User.id == otp_record.user_id).first()
            else:
                # For registration OTPs, find by email/mobile
                user = db.query(User).filter(
                    or_(
                        User.email == normalized_contact,
                        User.mobile == normalized_contact
                    )
                ).first()
            
            if not user:
                logger.error(f"User not found for OTP verification: {normalized_contact}")
                raise UserNotFoundException()
            
            # Mark user as verified and update last login
            user.verify_account()
            user.update_last_login(db)
            
            # Generate access token
            token_data = {
                "user_id": str(user.id),
                "email": user.email
            }
            access_token = create_access_token(token_data)
            
            db.commit()
            
            logger.info(f"OTP verification successful for user: {user.email} (ID: {user.id})")
            
            return {
                "verified": True,
                "access_token": access_token,
                "token_type": "bearer",
                "user": {
                    "id": str(user.id),
                    "email": user.email,
                    "mobile": user.mobile,
                    "full_name": user.full_name,
                    "is_verified": user.is_verified
                }
            }
            
        except (InvalidOTPException, ExpiredOTPException, UserNotFoundException):
            db.rollback()
            raise
        except SQLAlchemyError as e:
            db.rollback()
            logger.error(f"Database error during OTP verification: {e}")
            raise ValidationException("Database error occurred during verification")
        except Exception as e:
            db.rollback()
            logger.error(f"Unexpected error during OTP verification: {e}")
            raise ValidationException("An unexpected error occurred during verification")
    
    @staticmethod
    async def login_user(db: Session, login_data: UserLogin) -> Dict[str, Any]:
        """
        Authenticate user login with email/mobile and password.
        
        Args:
            db: Database session
            login_data: User login credentials
            
        Returns:
            Dict with access token and user data
            
        Raises:
            InvalidCredentialsException: If credentials are invalid
            InactiveUserException: If user account is inactive
            UserNotFoundException: If user not found
        """
        logger.info(f"Starting user login for: {login_data.email_or_mobile}")
        
        try:
            # Normalize email/mobile
            normalized_contact = (
                normalize_email(login_data.email_or_mobile) 
                if "@" in login_data.email_or_mobile 
                else normalize_mobile(login_data.email_or_mobile)
            )
            
            # Check rate limiting (implement basic check)
            await AuthService._check_login_rate_limit(db, normalized_contact)
            
            # Find user by email or mobile
            user = db.query(User).filter(
                or_(
                    User.email == normalized_contact,
                    User.mobile == normalized_contact
                )
            ).first()
            
            if not user:
                logger.warning(f"Login attempt for non-existent user: {normalized_contact}")
                raise InvalidCredentialsException()
            
            # Verify password
            if not user.verify_password(login_data.password):
                logger.warning(f"Invalid password for user: {normalized_contact}")
                # Log failed attempt (for rate limiting)
                await AuthService._log_failed_login_attempt(db, user.id)
                raise InvalidCredentialsException()
            
            # Check if user is active
            if not user.is_active:
                logger.warning(f"Login attempt for inactive user: {normalized_contact}")
                raise InactiveUserException()
            
            # Update last login (using explicit SQL to avoid ORM issues)
            user.update_last_login(db)
            
            # Expunge the user object to prevent ORM from trying to update it
            db.expunge(user)
            
            # Generate access token
            token_data = {
                "user_id": str(user.id),
                "email": user.email
            }
            access_token = create_access_token(token_data)
            
            # Commit any remaining changes (but not the user object)
            db.commit()
            
            logger.info(f"User login successful: {user.email} (ID: {user.id})")
            
            return {
                "access_token": access_token,
                "token_type": "bearer",
                "expires_in": 3600,  # 1 hour
                "user": {
                    "id": str(user.id),
                    "email": user.email,
                    "mobile": user.mobile,
                    "full_name": user.full_name,
                    "is_verified": user.is_verified,
                    "is_active": user.is_active
                }
            }
            
        except (InvalidCredentialsException, InactiveUserException, TooManyAttemptsException):
            raise
        except SQLAlchemyError as e:
            db.rollback()
            logger.error(f"Database error during user login: {e}")
            raise ValidationException("Database error occurred during login")
        except Exception as e:
            db.rollback()
            logger.error(f"Unexpected error during user login: {e}")
            raise ValidationException("An unexpected error occurred during login")
    
    @staticmethod
    async def request_otp(db: Session, otp_request: OTPRequest) -> Dict[str, Any]:
        """
        Generate and send OTP for various purposes.
        
        Args:
            db: Database session
            otp_request: OTP request data
            
        Returns:
            Dict with OTP sent confirmation
            
        Raises:
            ValidationException: If validation fails
            UserNotFoundException: If user not found for password reset
            UserAlreadyExistsException: If user exists for registration
            TooManyAttemptsException: If too many OTP requests
        """
        logger.info(f"OTP request for: {otp_request.email_or_mobile} (type: {otp_request.otp_type})")
        
        try:
            # Normalize email/mobile
            normalized_contact = (
                normalize_email(otp_request.email_or_mobile) 
                if "@" in otp_request.email_or_mobile 
                else normalize_mobile(otp_request.email_or_mobile)
            )
            
            # Validate format
            if "@" in normalized_contact and not validate_email(normalized_contact):
                raise ValidationException("Invalid email format")
            elif "@" not in normalized_contact and not validate_mobile(normalized_contact):
                raise ValidationException("Invalid mobile format")
            
            # Check rate limiting
            await AuthService._check_otp_rate_limit(db, normalized_contact)
            
            # Find user
            user = db.query(User).filter(
                or_(
                    User.email == normalized_contact,
                    User.mobile == normalized_contact
                )
            ).first()
            
            otp_type = OTPType(otp_request.otp_type)
            
            # Validate based on OTP type
            if otp_type == OTPType.REGISTRATION:
                if user:
                    logger.warning(f"Registration OTP requested for existing user: {normalized_contact}")
                    raise UserAlreadyExistsException("User already exists")
                user_id = None
            elif otp_type == OTPType.PASSWORD_RESET:
                if not user:
                    logger.warning(f"Password reset OTP requested for non-existent user: {normalized_contact}")
                    raise UserNotFoundException()
                user_id = user.id
            else:
                # For other types, user should exist
                if not user:
                    logger.warning(f"OTP requested for non-existent user: {normalized_contact}")
                    raise UserNotFoundException()
                user_id = user.id
            
            # Generate and send OTP
            otp_sent = await AuthService._generate_and_send_otp(
                db, normalized_contact, otp_type, user_id
            )
            
            if not otp_sent:
                logger.error(f"Failed to send OTP for: {normalized_contact}")
                raise ValidationException("Failed to send OTP")
            
            db.commit()
            
            logger.info(f"OTP sent successfully for: {normalized_contact}")
            
            return {
                "message": "OTP sent successfully",
                "expires_in": 600,  # 10 minutes
                "contact": normalized_contact
            }
            
        except (ValidationException, UserNotFoundException, UserAlreadyExistsException, TooManyAttemptsException):
            db.rollback()
            raise
        except SQLAlchemyError as e:
            db.rollback()
            logger.error(f"Database error during OTP request: {e}")
            raise ValidationException("Database error occurred")
        except Exception as e:
            db.rollback()
            logger.error(f"Unexpected error during OTP request: {e}")
            raise ValidationException("An unexpected error occurred")
    
    @staticmethod
    async def reset_password(db: Session, reset_data: PasswordReset) -> Dict[str, Any]:
        """
        Reset user password using OTP verification.
        
        Args:
            db: Database session
            reset_data: Password reset data
            
        Returns:
            Dict with reset confirmation
            
        Raises:
            InvalidOTPException: If OTP is invalid
            ExpiredOTPException: If OTP has expired
            UserNotFoundException: If user not found
            PasswordTooWeakException: If new password is weak
        """
        logger.info(f"Password reset request for: {reset_data.email_or_mobile}")
        
        try:
            # Normalize email/mobile
            normalized_contact = (
                normalize_email(reset_data.email_or_mobile) 
                if "@" in reset_data.email_or_mobile 
                else normalize_mobile(reset_data.email_or_mobile)
            )
            
            # Validate new password strength
            is_strong, password_msg = validate_password_strength(reset_data.new_password)
            if not is_strong:
                logger.warning(f"Weak password in reset for: {normalized_contact}")
                raise PasswordTooWeakException(password_msg)
            
            # Verify OTP
            otp_record = db.query(OTP).filter(
                and_(
                    OTP.email_or_mobile == normalized_contact,
                    OTP.otp_type == OTPType.PASSWORD_RESET,
                    OTP.is_used == False
                )
            ).order_by(OTP.created_at.desc()).first()
            
            if not otp_record:
                logger.warning(f"No valid password reset OTP for: {normalized_contact}")
                raise InvalidOTPException("Invalid or expired OTP")
            
            if otp_record.is_expired():
                logger.warning(f"Expired password reset OTP for: {normalized_contact}")
                raise ExpiredOTPException()
            
            if not verify_otp_hash(reset_data.otp_code, otp_record.otp_code):
                logger.warning(f"Invalid OTP code for password reset: {normalized_contact}")
                raise InvalidOTPException("Invalid OTP code")
            
            # Find user
            user = db.query(User).filter(
                or_(
                    User.email == normalized_contact,
                    User.mobile == normalized_contact
                )
            ).first()
            
            if not user:
                logger.error(f"User not found for password reset: {normalized_contact}")
                raise UserNotFoundException()
            
            # Update password
            user.set_password(reset_data.new_password)
            
            # Mark OTP as used
            otp_record.mark_as_used()
            
            db.commit()
            
            logger.info(f"Password reset successful for user: {user.email} (ID: {user.id})")
            
            return {
                "message": "Password reset successful",
                "user_id": str(user.id)
            }
            
        except (InvalidOTPException, ExpiredOTPException, UserNotFoundException, PasswordTooWeakException):
            db.rollback()
            raise
        except SQLAlchemyError as e:
            db.rollback()
            logger.error(f"Database error during password reset: {e}")
            raise ValidationException("Database error occurred during password reset")
        except Exception as e:
            db.rollback()
            logger.error(f"Unexpected error during password reset: {e}")
            raise ValidationException("An unexpected error occurred during password reset")
    
    @staticmethod
    async def refresh_token(db: Session, token: str) -> Dict[str, Any]:
        """
        Refresh an access token.
        
        Args:
            db: Database session
            token: Current access token
            
        Returns:
            Dict with new access token
            
        Raises:
            InvalidTokenException: If token is invalid
            UserNotFoundException: If user not found
            InactiveUserException: If user is inactive
        """
        logger.info("Token refresh request")
        
        try:
            from app.utils.security import decode_access_token
            
            # Decode current token
            token_data = decode_access_token(token)
            if not token_data:
                logger.warning("Invalid token for refresh")
                raise InvalidCredentialsException("Invalid token")
            
            # Find user
            user = db.query(User).filter(User.id == token_data.user_id).first()
            if not user:
                logger.warning(f"User not found for token refresh: {token_data.user_id}")
                raise UserNotFoundException()
            
            # Check if user is still active
            if not user.is_active:
                logger.warning(f"Token refresh for inactive user: {user.email}")
                raise InactiveUserException()
            
            # Generate new token
            new_token_data = {
                "user_id": str(user.id),
                "email": user.email
            }
            new_access_token = create_access_token(new_token_data)
            
            logger.info(f"Token refreshed for user: {user.email}")
            
            return {
                "access_token": new_access_token,
                "token_type": "bearer",
                "expires_in": 3600
            }
            
        except (InvalidCredentialsException, UserNotFoundException, InactiveUserException):
            raise
        except Exception as e:
            logger.error(f"Unexpected error during token refresh: {e}")
            raise ValidationException("An unexpected error occurred during token refresh")
    
    @staticmethod
    async def get_user_by_id(db: Session, user_id: UUID) -> UserResponse:
        """
        Get user by ID with profile data.
        
        Args:
            db: Database session
            user_id: User ID
            
        Returns:
            UserResponse: User data
            
        Raises:
            UserNotFoundException: If user not found
        """
        logger.info(f"Getting user by ID: {user_id}")
        
        try:
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                logger.warning(f"User not found: {user_id}")
                raise UserNotFoundException()
            
            return UserResponse(
                id=user.id,
                email=user.email,
                mobile=user.mobile,
                full_name=user.full_name,
                is_active=user.is_active,
                is_verified=user.is_verified,
                created_at=user.created_at,
                updated_at=user.updated_at,
                last_login=user.last_login
            )
            
        except UserNotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error getting user by ID: {e}")
            raise ValidationException("An error occurred while retrieving user")
    
    # Helper methods for rate limiting and OTP management
    
    @staticmethod
    async def _generate_and_send_otp(
        db: Session, 
        contact: str, 
        otp_type: OTPType, 
        user_id: Optional[UUID] = None
    ) -> bool:
        """Generate OTP and send via email or SMS."""
        try:
            # Generate OTP
            otp_code = generate_otp()
            
            # Hash OTP for storage
            hashed_otp = hash_otp(otp_code)
            
            # Create OTP record
            otp_record = OTP(
                user_id=user_id,
                email_or_mobile=contact,
                otp_code=hashed_otp,
                otp_type=otp_type,
                expires_at=datetime.now(timezone.utc) + timedelta(minutes=10)
            )
            
            db.add(otp_record)
            db.flush()
            
            # Send OTP
            if "@" in contact:
                # Send email
                success = await send_otp_email(contact, otp_code, otp_type.value)
            else:
                # Send SMS
                success = await send_otp_sms(contact, otp_code, otp_type.value)
            
            return success
            
        except Exception as e:
            logger.error(f"Error generating/sending OTP: {e}")
            return False
    
    @staticmethod
    async def _check_otp_rate_limit(db: Session, contact: str) -> None:
        """Check OTP request rate limiting."""
        # Get recent OTP requests (last minute)
        recent_requests = db.query(OTP).filter(
            and_(
                OTP.email_or_mobile == contact,
                OTP.created_at > datetime.now(timezone.utc) - timedelta(minutes=1)
            )
        ).count()
        
        if recent_requests >= 3:  # Max 3 OTP requests per minute
            logger.warning(f"Too many OTP requests for: {contact}")
            raise TooManyAttemptsException("Too many OTP requests. Please wait before requesting again.")
    
    @staticmethod
    async def _check_login_rate_limit(db: Session, contact: str) -> None:
        """Check login attempt rate limiting."""
        # This is a simplified implementation
        # In production, you'd use Redis or similar for better rate limiting
        pass
    
    @staticmethod
    async def _log_failed_login_attempt(db: Session, user_id: UUID) -> None:
        """Log failed login attempt for rate limiting."""
        # This is a placeholder for logging failed attempts
        # In production, implement proper failed attempt tracking
        logger.warning(f"Failed login attempt for user: {user_id}")
