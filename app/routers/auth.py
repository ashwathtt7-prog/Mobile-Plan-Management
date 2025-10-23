"""
Authentication API routes for user registration, login, and OTP verification.

This module provides comprehensive authentication endpoints including:
- User registration with OTP verification
- User login with credential validation
- OTP request and verification
- Password reset functionality
- Token refresh and user profile access
"""

import logging
from typing import Any, Dict
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer
from sqlalchemy.orm import Session

from database import get_db
from app.services.auth_service import AuthService
from app.schemas.user import UserCreate, UserLogin, UserResponse
from app.schemas.auth import (
    OTPRequest, OTPVerify, PasswordReset, Token, TokenData
)
from app.utils.dependencies import get_current_user, get_current_active_user, CurrentUser
from app.utils.exceptions import (
    InvalidCredentialsException, UserNotFoundException, UserAlreadyExistsException,
    InvalidOTPException, ExpiredOTPException, InactiveUserException,
    PasswordTooWeakException, ValidationException, TooManyAttemptsException,
    InvalidTokenException
)


# Setup logger
logger = logging.getLogger(__name__)

# Create router
router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
    responses={
        401: {"description": "Unauthorized"},
        403: {"description": "Forbidden"},
        422: {"description": "Validation Error"},
        500: {"description": "Internal Server Error"}
    }
)

# Security scheme
security = HTTPBearer()


@router.post(
    "/register",
    response_model=Dict[str, Any],
    status_code=status.HTTP_201_CREATED,
    summary="Register new user",
    description="Register a new user account with email and mobile verification",
    responses={
        201: {
            "description": "User registered successfully, OTP sent for verification",
            "content": {
                "application/json": {
                    "example": {
                        "message": "User registered successfully. Please check your email/SMS for OTP verification.",
                        "user": {
                            "id": "123e4567-e89b-12d3-a456-426614174000",
                            "email": "user@example.com",
                            "mobile": "9876543210",
                            "full_name": "John Doe",
                            "is_active": True,
                            "is_verified": False
                        }
                    }
                }
            }
        },
        409: {
            "description": "User already exists",
            "content": {
                "application/json": {
                    "example": {"detail": "User with this email or mobile already exists"}
                }
            }
        },
        422: {
            "description": "Validation error",
            "content": {
                "application/json": {
                    "example": {"detail": "Password must contain at least 8 characters, one uppercase letter, one lowercase letter, one digit, and one special character"}
                }
            }
        }
    }
)
async def register_user(
    user_data: UserCreate,
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Register a new user account.
    
    This endpoint creates a new user account and sends an OTP for verification.
    The user must verify their email or mobile number before they can log in.
    
    Args:
        user_data: User registration data including email, mobile, name, and password
        db: Database session
        
    Returns:
        Dict containing success message and user data
        
    Raises:
        HTTPException: 409 if user already exists, 422 for validation errors
    """
    logger.info(f"User registration attempt for email: {user_data.email}")
    
    try:
        # Register user
        new_user = await AuthService.register_user(db, user_data)
        
        logger.info(f"User registered successfully: {new_user.email}")
        
        return {
            "message": "User registered successfully. Please check your email/SMS for OTP verification.",
            "user": {
                "id": str(new_user.id),
                "email": new_user.email,
                "mobile": new_user.mobile,
                "full_name": new_user.full_name,
                "is_active": new_user.is_active,
                "is_verified": new_user.is_verified
            }
        }
        
    except UserAlreadyExistsException as e:
        logger.warning(f"Registration failed - user exists: {user_data.email}")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e)
        )
    except PasswordTooWeakException as e:
        logger.warning(f"Registration failed - weak password: {user_data.email}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )
    except ValidationException as e:
        logger.warning(f"Registration failed - validation error: {user_data.email}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Unexpected error during registration: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred during registration"
        )


@router.post(
    "/verify-otp",
    response_model=Dict[str, Any],
    status_code=status.HTTP_200_OK,
    summary="Verify OTP and complete registration",
    description="Verify OTP code sent via email or SMS and complete user registration",
    responses={
        200: {
            "description": "OTP verified successfully",
            "content": {
                "application/json": {
                    "example": {
                        "verified": True,
                        "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                        "token_type": "bearer",
                        "user": {
                            "id": "123e4567-e89b-12d3-a456-426614174000",
                            "email": "user@example.com",
                            "mobile": "9876543210",
                            "full_name": "John Doe",
                            "is_verified": True
                        }
                    }
                }
            }
        },
        400: {
            "description": "Invalid or expired OTP",
            "content": {
                "application/json": {
                    "example": {"detail": "Invalid OTP code"}
                }
            }
        }
    }
)
async def verify_otp(
    otp_data: OTPVerify,
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Verify OTP and complete user verification.
    
    This endpoint verifies the OTP sent to user's email or mobile and
    marks the user account as verified, returning an access token.
    
    Args:
        otp_data: OTP verification data including contact and OTP code
        db: Database session
        
    Returns:
        Dict containing verification status, access token, and user data
        
    Raises:
        HTTPException: 400 for invalid/expired OTP, 404 if user not found
    """
    logger.info(f"OTP verification attempt for: {otp_data.email_or_mobile}")
    
    try:
        # Verify OTP
        result = await AuthService.verify_user_otp(db, otp_data)
        
        logger.info(f"OTP verified successfully for: {otp_data.email_or_mobile}")
        
        return result
        
    except InvalidOTPException as e:
        logger.warning(f"OTP verification failed - invalid OTP: {otp_data.email_or_mobile}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except ExpiredOTPException as e:
        logger.warning(f"OTP verification failed - expired OTP: {otp_data.email_or_mobile}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except UserNotFoundException as e:
        logger.warning(f"OTP verification failed - user not found: {otp_data.email_or_mobile}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except ValidationException as e:
        logger.warning(f"OTP verification failed - validation error: {otp_data.email_or_mobile}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Unexpected error during OTP verification: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred during OTP verification"
        )


@router.post(
    "/login",
    response_model=Dict[str, Any],
    status_code=status.HTTP_200_OK,
    summary="User login",
    description="Authenticate user with email/mobile and password",
    responses={
        200: {
            "description": "Login successful",
            "content": {
                "application/json": {
                    "example": {
                        "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                        "token_type": "bearer",
                        "expires_in": 3600,
                        "user": {
                            "id": "123e4567-e89b-12d3-a456-426614174000",
                            "email": "user@example.com",
                            "mobile": "9876543210",
                            "full_name": "John Doe",
                            "is_verified": True,
                            "is_active": True
                        }
                    }
                }
            }
        },
        401: {
            "description": "Invalid credentials",
            "content": {
                "application/json": {
                    "example": {"detail": "Invalid email or password"}
                }
            }
        },
        403: {
            "description": "Account inactive",
            "content": {
                "application/json": {
                    "example": {"detail": "User account is deactivated"}
                }
            }
        }
    }
)
async def login_user(
    login_data: UserLogin,
    request: Request,
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Authenticate user login.
    
    This endpoint validates user credentials and returns an access token
    if authentication is successful.
    
    Args:
        login_data: Login credentials (email/mobile and password)
        request: FastAPI request object (for IP logging)
        db: Database session
        
    Returns:
        Dict containing access token and user data
        
    Raises:
        HTTPException: 401 for invalid credentials, 403 for inactive account
    """
    client_ip = request.client.host if request.client else "unknown"
    logger.info(f"Login attempt for: {login_data.email_or_mobile} from IP: {client_ip}")
    
    try:
        # Authenticate user
        result = await AuthService.login_user(db, login_data)
        
        logger.info(f"Login successful for: {login_data.email_or_mobile}")
        
        return result
        
    except InvalidCredentialsException as e:
        logger.warning(f"Login failed - invalid credentials: {login_data.email_or_mobile}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
            headers={"WWW-Authenticate": "Bearer"}
        )
    except InactiveUserException as e:
        logger.warning(f"Login failed - inactive account: {login_data.email_or_mobile}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    except TooManyAttemptsException as e:
        logger.warning(f"Login failed - too many attempts: {login_data.email_or_mobile}")
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(e)
        )
    except ValidationException as e:
        logger.warning(f"Login failed - validation error: {login_data.email_or_mobile}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Unexpected error during login: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred during login"
        )


@router.post(
    "/request-otp",
    response_model=Dict[str, Any],
    status_code=status.HTTP_200_OK,
    summary="Request OTP",
    description="Request OTP for registration, password reset, or verification",
    responses={
        200: {
            "description": "OTP sent successfully",
            "content": {
                "application/json": {
                    "example": {
                        "message": "OTP sent successfully",
                        "expires_in": 600,
                        "contact": "user@example.com"
                    }
                }
            }
        },
        429: {
            "description": "Too many OTP requests",
            "content": {
                "application/json": {
                    "example": {"detail": "Too many OTP requests. Please wait before requesting again."}
                }
            }
        }
    }
)
async def request_otp(
    otp_request: OTPRequest,
    request: Request,
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Request OTP for various purposes.
    
    This endpoint generates and sends an OTP to the specified email or mobile
    for registration, password reset, or other verification purposes.
    
    Args:
        otp_request: OTP request data including contact and purpose
        request: FastAPI request object (for rate limiting)
        db: Database session
        
    Returns:
        Dict containing success message and expiration info
        
    Raises:
        HTTPException: 429 for rate limiting, 422 for validation errors
    """
    client_ip = request.client.host if request.client else "unknown"
    logger.info(f"OTP request for: {otp_request.email_or_mobile} (type: {otp_request.otp_type}) from IP: {client_ip}")
    
    try:
        # Request OTP
        result = await AuthService.request_otp(db, otp_request)
        
        logger.info(f"OTP sent successfully for: {otp_request.email_or_mobile}")
        
        return result
        
    except TooManyAttemptsException as e:
        logger.warning(f"OTP request failed - rate limit: {otp_request.email_or_mobile}")
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(e)
        )
    except UserNotFoundException as e:
        logger.warning(f"OTP request failed - user not found: {otp_request.email_or_mobile}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except UserAlreadyExistsException as e:
        logger.warning(f"OTP request failed - user exists: {otp_request.email_or_mobile}")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e)
        )
    except ValidationException as e:
        logger.warning(f"OTP request failed - validation error: {otp_request.email_or_mobile}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Unexpected error during OTP request: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred during OTP request"
        )


@router.post(
    "/reset-password",
    response_model=Dict[str, Any],
    status_code=status.HTTP_200_OK,
    summary="Reset password",
    description="Reset user password using OTP verification",
    responses={
        200: {
            "description": "Password reset successful",
            "content": {
                "application/json": {
                    "example": {
                        "message": "Password reset successful",
                        "user_id": "123e4567-e89b-12d3-a456-426614174000"
                    }
                }
            }
        },
        400: {
            "description": "Invalid or expired OTP",
            "content": {
                "application/json": {
                    "example": {"detail": "Invalid OTP code"}
                }
            }
        }
    }
)
async def reset_password(
    reset_data: PasswordReset,
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Reset user password.
    
    This endpoint allows users to reset their password using OTP verification.
    The user must first request a password reset OTP.
    
    Args:
        reset_data: Password reset data including contact, OTP, and new password
        db: Database session
        
    Returns:
        Dict containing success message
        
    Raises:
        HTTPException: 400 for invalid/expired OTP, 422 for validation errors
    """
    logger.info(f"Password reset attempt for: {reset_data.email_or_mobile}")
    
    try:
        # Reset password
        result = await AuthService.reset_password(db, reset_data)
        
        logger.info(f"Password reset successful for: {reset_data.email_or_mobile}")
        
        return result
        
    except InvalidOTPException as e:
        logger.warning(f"Password reset failed - invalid OTP: {reset_data.email_or_mobile}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except ExpiredOTPException as e:
        logger.warning(f"Password reset failed - expired OTP: {reset_data.email_or_mobile}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except UserNotFoundException as e:
        logger.warning(f"Password reset failed - user not found: {reset_data.email_or_mobile}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except PasswordTooWeakException as e:
        logger.warning(f"Password reset failed - weak password: {reset_data.email_or_mobile}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )
    except ValidationException as e:
        logger.warning(f"Password reset failed - validation error: {reset_data.email_or_mobile}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Unexpected error during password reset: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred during password reset"
        )


@router.post(
    "/refresh-token",
    response_model=Dict[str, Any],
    status_code=status.HTTP_200_OK,
    summary="Refresh access token",
    description="Get a new access token using current valid token",
    responses={
        200: {
            "description": "Token refreshed successfully",
            "content": {
                "application/json": {
                    "example": {
                        "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                        "token_type": "bearer",
                        "expires_in": 3600
                    }
                }
            }
        },
        401: {
            "description": "Invalid token",
            "content": {
                "application/json": {
                    "example": {"detail": "Invalid or expired token"}
                }
            }
        }
    }
)
async def refresh_token(
    current_user: CurrentUser,
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Refresh access token.
    
    This endpoint generates a new access token for the authenticated user.
    The current token must be valid but can be close to expiration.
    
    Args:
        current_user: Current authenticated user from dependency
        db: Database session
        
    Returns:
        Dict containing new access token
        
    Raises:
        HTTPException: 401 for invalid token, 403 for inactive user
    """
    logger.info(f"Token refresh request for user: {current_user.email}")
    
    try:
        # Generate new token
        from app.utils.security import create_access_token
        
        token_data = {
            "user_id": str(current_user.id),
            "email": current_user.email
        }
        new_access_token = create_access_token(token_data)
        
        logger.info(f"Token refreshed successfully for user: {current_user.email}")
        
        return {
            "access_token": new_access_token,
            "token_type": "bearer",
            "expires_in": 3600
        }
        
    except Exception as e:
        logger.error(f"Unexpected error during token refresh: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred during token refresh"
        )


@router.get(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Get current user",
    description="Get current authenticated user information with profile",
    responses={
        200: {
            "description": "Current user information",
            "content": {
                "application/json": {
                    "example": {
                        "id": "123e4567-e89b-12d3-a456-426614174000",
                        "email": "user@example.com",
                        "mobile": "9876543210",
                        "full_name": "John Doe",
                        "is_active": True,
                        "is_verified": True,
                        "created_at": "2023-01-01T00:00:00Z",
                        "updated_at": "2023-01-01T00:00:00Z",
                        "last_login": "2023-01-01T12:00:00Z"
                    }
                }
            }
        },
        401: {
            "description": "Unauthorized - Invalid or missing token",
            "content": {
                "application/json": {
                    "example": {"detail": "Invalid or expired token"}
                }
            }
        }
    }
)
async def get_current_user_info(
    current_user: CurrentUser,
    db: Session = Depends(get_db)
) -> UserResponse:
    """
    Get current authenticated user information.
    
    This endpoint returns the complete profile information for the
    currently authenticated user.
    
    Args:
        current_user: Current authenticated user from dependency
        db: Database session
        
    Returns:
        UserResponse: Current user data
        
    Raises:
        HTTPException: 401 for unauthorized access
    """
    logger.info(f"User info request for: {current_user.email}")
    
    try:
        # Get user by ID to ensure fresh data
        user_data = await AuthService.get_user_by_id(db, current_user.id)
        
        logger.info(f"User info retrieved for: {current_user.email}")
        
        return user_data
        
    except UserNotFoundException as e:
        logger.warning(f"User info failed - user not found: {current_user.id}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Unexpected error during user info retrieval: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while retrieving user information"
        )
