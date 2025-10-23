"""
Profile management API routes for user profile and payment method operations.

This module provides comprehensive profile management endpoints including:
- User profile retrieval and updates
- Notification preference management
- Payment method management (CRUD operations)
- Address and personal information management
"""

import logging
from typing import Any, Dict, List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session

from database import get_db
from app.services.profile_service import ProfileService
from app.schemas.profile import (
    UserProfileResponse, UserProfileUpdate, UserProfileCreate
)
from app.schemas.payment import (
    PaymentMethodCreate, PaymentMethodUpdate, PaymentMethodResponse
)
from app.utils.dependencies import get_current_user, get_current_active_user, CurrentUser
from app.utils.exceptions import (
    UserNotFoundException, ValidationException, ConflictException,
    NotFoundException
)


# Setup logger
logger = logging.getLogger(__name__)

# Create router
router = APIRouter(
    prefix="/profile",
    tags=["Profile Management"],
    dependencies=[Depends(get_current_active_user)],
    responses={
        401: {"description": "Unauthorized"},
        403: {"description": "Forbidden"},
        404: {"description": "Not Found"},
        422: {"description": "Validation Error"},
        500: {"description": "Internal Server Error"}
    }
)


@router.get(
    "",
    response_model=UserProfileResponse,
    status_code=status.HTTP_200_OK,
    summary="Get user profile",
    description="Get current user's profile information including address and preferences",
    responses={
        200: {
            "description": "User profile information",
            "content": {
                "application/json": {
                    "example": {
                        "id": "123e4567-e89b-12d3-a456-426614174000",
                        "user_id": "456e1234-e89b-12d3-a456-426614174001",
                        "address": "123 Main Street, Apartment 4B",
                        "city": "Mumbai",
                        "state": "Maharashtra",
                        "pincode": "400001",
                        "preferred_language": "en",
                        "notification_preferences": {
                            "email": True,
                            "sms": True,
                            "push": True,
                            "plan_recommendations": True,
                            "usage_alerts": True
                        },
                        "created_at": "2023-01-01T00:00:00Z",
                        "updated_at": "2023-01-01T00:00:00Z"
                    }
                }
            }
        },
        404: {
            "description": "Profile not found",
            "content": {
                "application/json": {
                    "example": {"detail": "User profile not found"}
                }
            }
        }
    }
)
async def get_user_profile(
    current_user: CurrentUser,
    db: Session = Depends(get_db)
) -> UserProfileResponse:
    """
    Get current user's profile information.
    
    This endpoint returns the complete profile information including
    address, preferences, and notification settings.
    
    Args:
        current_user: Current authenticated user from dependency
        db: Database session
        
    Returns:
        UserProfileResponse: User profile data
        
    Raises:
        HTTPException: 404 if profile not found
    """
    logger.info(f"Profile retrieval request for user: {current_user.email}")
    
    try:
        # Get user profile
        profile = await ProfileService.get_user_profile(db, current_user.id)
        
        logger.info(f"Profile retrieved successfully for user: {current_user.email}")
        
        return profile
        
    except NotFoundException as e:
        logger.warning(f"Profile not found for user: {current_user.email}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Unexpected error during profile retrieval: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while retrieving profile"
        )


@router.put(
    "",
    response_model=UserProfileResponse,
    status_code=status.HTTP_200_OK,
    summary="Update user profile",
    description="Update user profile information including address and preferences",
    responses={
        200: {
            "description": "Profile updated successfully",
            "content": {
                "application/json": {
                    "example": {
                        "id": "123e4567-e89b-12d3-a456-426614174000",
                        "user_id": "456e1234-e89b-12d3-a456-426614174001",
                        "address": "456 Updated Street, Suite 2A",
                        "city": "Delhi",
                        "state": "Delhi",
                        "pincode": "110001",
                        "preferred_language": "hi",
                        "notification_preferences": {
                            "email": True,
                            "sms": False,
                            "push": True,
                            "plan_recommendations": False,
                            "usage_alerts": True
                        },
                        "created_at": "2023-01-01T00:00:00Z",
                        "updated_at": "2023-01-02T12:00:00Z"
                    }
                }
            }
        },
        404: {
            "description": "Profile not found",
            "content": {
                "application/json": {
                    "example": {"detail": "User profile not found"}
                }
            }
        },
        422: {
            "description": "Validation error",
            "content": {
                "application/json": {
                    "example": {"detail": "Invalid PIN code format"}
                }
            }
        }
    }
)
async def update_user_profile(
    profile_data: UserProfileUpdate,
    current_user: CurrentUser,
    db: Session = Depends(get_db)
) -> UserProfileResponse:
    """
    Update current user's profile information.
    
    This endpoint allows users to update their profile information
    including address, city, state, pincode, and language preferences.
    
    Args:
        profile_data: Profile update data (all fields optional)
        current_user: Current authenticated user from dependency
        db: Database session
        
    Returns:
        UserProfileResponse: Updated profile data
        
    Raises:
        HTTPException: 404 if profile not found, 422 for validation errors
    """
    logger.info(f"Profile update request for user: {current_user.email}")
    
    try:
        # Update user profile
        updated_profile = await ProfileService.update_user_profile(
            db, current_user.id, profile_data
        )
        
        logger.info(f"Profile updated successfully for user: {current_user.email}")
        
        return updated_profile
        
    except NotFoundException as e:
        logger.warning(f"Profile update failed - not found for user: {current_user.email}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except ValidationException as e:
        logger.warning(f"Profile update failed - validation error for user: {current_user.email}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Unexpected error during profile update: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while updating profile"
        )


@router.put(
    "/notifications",
    response_model=Dict[str, Any],
    status_code=status.HTTP_200_OK,
    summary="Update notification preferences",
    description="Update user's notification preferences for email, SMS, and push notifications",
    responses={
        200: {
            "description": "Notification preferences updated successfully",
            "content": {
                "application/json": {
                    "example": {
                        "message": "Notification preferences updated successfully",
                        "preferences": {
                            "email": True,
                            "sms": False,
                            "push": True,
                            "plan_recommendations": True,
                            "usage_alerts": False,
                            "promotional": False,
                            "security_alerts": True
                        }
                    }
                }
            }
        },
        404: {
            "description": "Profile not found",
            "content": {
                "application/json": {
                    "example": {"detail": "User profile not found"}
                }
            }
        },
        422: {
            "description": "Invalid preference structure",
            "content": {
                "application/json": {
                    "example": {"detail": "Invalid preference key: invalid_key"}
                }
            }
        }
    }
)
async def update_notification_preferences(
    preferences: Dict[str, bool],
    current_user: CurrentUser,
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Update user's notification preferences.
    
    This endpoint allows users to update their notification preferences
    for various types of communications.
    
    Args:
        preferences: Dictionary of notification preferences (key: bool)
        current_user: Current authenticated user from dependency
        db: Database session
        
    Returns:
        Dict containing success message and updated preferences
        
    Raises:
        HTTPException: 404 if profile not found, 422 for validation errors
    """
    logger.info(f"Notification preferences update for user: {current_user.email}")
    
    try:
        # Update notification preferences
        result = await ProfileService.update_notification_preferences(
            db, current_user.id, preferences
        )
        
        logger.info(f"Notification preferences updated for user: {current_user.email}")
        
        return result
        
    except NotFoundException as e:
        logger.warning(f"Preferences update failed - profile not found for user: {current_user.email}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except ValidationException as e:
        logger.warning(f"Preferences update failed - validation error for user: {current_user.email}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Unexpected error during preferences update: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while updating preferences"
        )


@router.get(
    "/payment-methods",
    response_model=List[PaymentMethodResponse],
    status_code=status.HTTP_200_OK,
    summary="Get payment methods",
    description="Get all active payment methods for the current user",
    responses={
        200: {
            "description": "List of user's payment methods",
            "content": {
                "application/json": {
                    "example": [
                        {
                            "id": "123e4567-e89b-12d3-a456-426614174000",
                            "user_id": "456e1234-e89b-12d3-a456-426614174001",
                            "payment_type": "credit_card",
                            "provider_name": "Visa",
                            "last_four_digits": "1234",
                            "upi_id": None,
                            "is_default": True,
                            "is_active": True,
                            "created_at": "2023-01-01T00:00:00Z",
                            "updated_at": "2023-01-01T00:00:00Z"
                        },
                        {
                            "id": "789e4567-e89b-12d3-a456-426614174002",
                            "user_id": "456e1234-e89b-12d3-a456-426614174001",
                            "payment_type": "upi",
                            "provider_name": "PhonePe",
                            "last_four_digits": None,
                            "upi_id": "user@phonepe",
                            "is_default": False,
                            "is_active": True,
                            "created_at": "2023-01-02T00:00:00Z",
                            "updated_at": "2023-01-02T00:00:00Z"
                        }
                    ]
                }
            }
        }
    }
)
async def get_payment_methods(
    current_user: CurrentUser,
    db: Session = Depends(get_db)
) -> List[PaymentMethodResponse]:
    """
    Get all active payment methods for the current user.
    
    This endpoint returns a list of all active payment methods
    ordered by default status and creation date.
    
    Args:
        current_user: Current authenticated user from dependency
        db: Database session
        
    Returns:
        List[PaymentMethodResponse]: List of payment methods
        
    Raises:
        HTTPException: 500 for unexpected errors
    """
    logger.info(f"Payment methods retrieval for user: {current_user.email}")
    
    try:
        # Get payment methods
        payment_methods = await ProfileService.get_payment_methods(db, current_user.id)
        
        logger.info(f"Retrieved {len(payment_methods)} payment methods for user: {current_user.email}")
        
        return payment_methods
        
    except Exception as e:
        logger.error(f"Unexpected error during payment methods retrieval: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while retrieving payment methods"
        )


@router.post(
    "/payment-methods",
    response_model=PaymentMethodResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add payment method",
    description="Add a new payment method for the current user",
    responses={
        201: {
            "description": "Payment method created successfully",
            "content": {
                "application/json": {
                    "example": {
                        "id": "123e4567-e89b-12d3-a456-426614174000",
                        "user_id": "456e1234-e89b-12d3-a456-426614174001",
                        "payment_type": "credit_card",
                        "provider_name": "Visa",
                        "last_four_digits": "1234",
                        "upi_id": None,
                        "is_default": True,
                        "is_active": True,
                        "created_at": "2023-01-01T00:00:00Z",
                        "updated_at": "2023-01-01T00:00:00Z"
                    }
                }
            }
        },
        422: {
            "description": "Validation error",
            "content": {
                "application/json": {
                    "example": {"detail": "Last four digits are required for card payments"}
                }
            }
        }
    }
)
async def add_payment_method(
    payment_data: PaymentMethodCreate,
    current_user: CurrentUser,
    db: Session = Depends(get_db)
) -> PaymentMethodResponse:
    """
    Add a new payment method for the current user.
    
    This endpoint allows users to add various types of payment methods
    including credit cards, debit cards, UPI, wallets, and net banking.
    
    Args:
        payment_data: Payment method creation data
        current_user: Current authenticated user from dependency
        db: Database session
        
    Returns:
        PaymentMethodResponse: Created payment method data
        
    Raises:
        HTTPException: 422 for validation errors
    """
    logger.info(f"Adding payment method for user: {current_user.email} (type: {payment_data.payment_type})")
    
    try:
        # Add payment method
        new_payment_method = await ProfileService.add_payment_method(
            db, current_user.id, payment_data
        )
        
        logger.info(f"Payment method added successfully for user: {current_user.email}")
        
        return new_payment_method
        
    except ValidationException as e:
        logger.warning(f"Payment method creation failed - validation error for user: {current_user.email}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Unexpected error during payment method creation: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding payment method"
        )


@router.put(
    "/payment-methods/{payment_id}/set-default",
    response_model=Dict[str, Any],
    status_code=status.HTTP_200_OK,
    summary="Set default payment method",
    description="Set the specified payment method as the default for the current user",
    responses={
        200: {
            "description": "Default payment method updated successfully",
            "content": {
                "application/json": {
                    "example": {
                        "message": "Default payment method updated successfully",
                        "payment_method_id": "123e4567-e89b-12d3-a456-426614174000"
                    }
                }
            }
        },
        404: {
            "description": "Payment method not found",
            "content": {
                "application/json": {
                    "example": {"detail": "Payment method not found"}
                }
            }
        }
    }
)
async def set_default_payment_method(
    payment_id: UUID,
    current_user: CurrentUser,
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Set the specified payment method as default.
    
    This endpoint sets the specified payment method as the default
    for the current user and unsets all other default flags.
    
    Args:
        payment_id: UUID of the payment method to set as default
        current_user: Current authenticated user from dependency
        db: Database session
        
    Returns:
        Dict containing success message and payment method ID
        
    Raises:
        HTTPException: 404 if payment method not found
    """
    logger.info(f"Setting default payment method for user: {current_user.email} (payment_id: {payment_id})")
    
    try:
        # Set default payment method
        result = await ProfileService.set_default_payment_method(
            db, current_user.id, payment_id
        )
        
        logger.info(f"Default payment method set for user: {current_user.email}")
        
        return result
        
    except NotFoundException as e:
        logger.warning(f"Set default failed - payment method not found for user: {current_user.email}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Unexpected error during set default payment method: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while setting default payment method"
        )


@router.put(
    "/payment-methods/{payment_id}",
    response_model=PaymentMethodResponse,
    status_code=status.HTTP_200_OK,
    summary="Update payment method",
    description="Update an existing payment method for the current user",
    responses={
        200: {
            "description": "Payment method updated successfully",
            "content": {
                "application/json": {
                    "example": {
                        "id": "123e4567-e89b-12d3-a456-426614174000",
                        "user_id": "456e1234-e89b-12d3-a456-426614174001",
                        "payment_type": "credit_card",
                        "provider_name": "Updated Bank",
                        "last_four_digits": "5678",
                        "upi_id": None,
                        "is_default": True,
                        "is_active": True,
                        "created_at": "2023-01-01T00:00:00Z",
                        "updated_at": "2023-01-02T12:00:00Z"
                    }
                }
            }
        },
        404: {
            "description": "Payment method not found",
            "content": {
                "application/json": {
                    "example": {"detail": "Payment method not found"}
                }
            }
        }
    }
)
async def update_payment_method(
    payment_id: UUID,
    payment_data: PaymentMethodUpdate,
    current_user: CurrentUser,
    db: Session = Depends(get_db)
) -> PaymentMethodResponse:
    """
    Update an existing payment method.
    
    This endpoint allows users to update details of their existing
    payment methods such as provider name or default status.
    
    Args:
        payment_id: UUID of the payment method to update
        payment_data: Payment method update data
        current_user: Current authenticated user from dependency
        db: Database session
        
    Returns:
        PaymentMethodResponse: Updated payment method data
        
    Raises:
        HTTPException: 404 if payment method not found, 422 for validation errors
    """
    logger.info(f"Updating payment method for user: {current_user.email} (payment_id: {payment_id})")
    
    try:
        # Update payment method
        updated_payment_method = await ProfileService.update_payment_method(
            db, current_user.id, payment_id, payment_data
        )
        
        logger.info(f"Payment method updated for user: {current_user.email}")
        
        return updated_payment_method
        
    except NotFoundException as e:
        logger.warning(f"Payment method update failed - not found for user: {current_user.email}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except ValidationException as e:
        logger.warning(f"Payment method update failed - validation error for user: {current_user.email}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Unexpected error during payment method update: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while updating payment method"
        )


@router.delete(
    "/payment-methods/{payment_id}",
    response_model=Dict[str, Any],
    status_code=status.HTTP_200_OK,
    summary="Delete payment method",
    description="Delete (deactivate) a payment method for the current user",
    responses={
        200: {
            "description": "Payment method deleted successfully",
            "content": {
                "application/json": {
                    "example": {
                        "message": "Payment method deleted successfully",
                        "payment_method_id": "123e4567-e89b-12d3-a456-426614174000"
                    }
                }
            }
        },
        404: {
            "description": "Payment method not found",
            "content": {
                "application/json": {
                    "example": {"detail": "Payment method not found"}
                }
            }
        }
    }
)
async def delete_payment_method(
    payment_id: UUID,
    current_user: CurrentUser,
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Delete (deactivate) a payment method.
    
    This endpoint deactivates the specified payment method for the current user.
    The payment method is not physically deleted but marked as inactive.
    
    Args:
        payment_id: UUID of the payment method to delete
        current_user: Current authenticated user from dependency
        db: Database session
        
    Returns:
        Dict containing success message and payment method ID
        
    Raises:
        HTTPException: 404 if payment method not found
    """
    logger.info(f"Deleting payment method for user: {current_user.email} (payment_id: {payment_id})")
    
    try:
        # Delete payment method
        result = await ProfileService.delete_payment_method(
            db, current_user.id, payment_id
        )
        
        logger.info(f"Payment method deleted for user: {current_user.email}")
        
        return result
        
    except NotFoundException as e:
        logger.warning(f"Payment method deletion failed - not found for user: {current_user.email}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Unexpected error during payment method deletion: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while deleting payment method"
        )
