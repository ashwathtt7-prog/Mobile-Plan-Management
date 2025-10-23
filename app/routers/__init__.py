"""
Main API router for the Telecom Application.

This module consolidates all API routes for the application including:
- Authentication routes (registration, login, OTP verification)
- Profile management routes (profile updates, payment methods)
"""

import logging
from datetime import datetime
from fastapi import APIRouter

from app.routers import auth, profile

# Setup logger
logger = logging.getLogger(__name__)

# Create main API router
api_router = APIRouter(prefix="/api/v1")

# Include sub-routers
api_router.include_router(auth.router, tags=["Authentication"])
api_router.include_router(profile.router, tags=["Profile Management"])


# Health check endpoint
@api_router.get(
    "/health",
    tags=["Health Check"],
    summary="Health check",
    description="Check API health status",
    responses={
        200: {
            "description": "API is healthy",
            "content": {
                "application/json": {
                    "example": {
                        "status": "healthy",
                        "version": "1.0.0",
                        "timestamp": "2023-01-01T00:00:00Z"
                    }
                }
            }
        }
    }
)
async def health_check():
    """
    Health check endpoint to verify API status.
    
    Returns:
        Dict containing health status information
    """
    return {
        "status": "healthy",
        "version": "1.0.0",
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }


# Root endpoint
@api_router.get(
    "/",
    tags=["Root"],
    summary="API root",
    description="Get API information and available endpoints",
    responses={
        200: {
            "description": "API information",
            "content": {
                "application/json": {
                    "example": {
                        "message": "Telecom Application API",
                        "version": "1.0.0",
                        "docs_url": "/docs",
                        "redoc_url": "/redoc",
                        "available_endpoints": [
                            "/api/v1/auth/",
                            "/api/v1/profile/",
                            "/api/v1/health"
                        ]
                    }
                }
            }
        }
    }
)
async def root():
    """
    API root endpoint with basic information.
    
    Returns:
        Dict containing API information and available endpoints
    """
    return {
        "message": "Telecom Application API",
        "version": "1.0.0",
        "docs_url": "/docs",
        "redoc_url": "/redoc",
        "available_endpoints": [
            "/api/v1/auth/register",
            "/api/v1/auth/login",
            "/api/v1/auth/verify-otp",
            "/api/v1/auth/request-otp",
            "/api/v1/auth/reset-password",
            "/api/v1/auth/refresh-token",
            "/api/v1/auth/me",
            "/api/v1/profile/",
            "/api/v1/profile/notifications",
            "/api/v1/profile/payment-methods",
            "/api/v1/health"
        ]
    }
