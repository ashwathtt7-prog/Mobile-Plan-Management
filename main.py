"""
Main FastAPI application entry point.

This module initializes the FastAPI application with all middleware,
routers, exception handlers, and startup/shutdown events.
"""

import logging
import uvicorn
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
import time
import uuid

from config import settings
from database import test_database_connection, create_tables
from app.utils.logging import setup_logging
from app.utils.exception_handlers import exception_handlers
from app.routers import health
from app.routers import api_router  # Main API router with auth and profile

# Setup logging before importing other modules
setup_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager for startup and shutdown events.
    
    Args:
        app: FastAPI application instance
    """
    # Startup events
    logger.info("Starting Mobile Plan Management API...")
    
    # Test database connection
    logger.info("Testing database connection...")
    db_connected = await test_database_connection()
    if not db_connected:
        logger.error("Failed to connect to database on startup")
        # In production, you might want to exit here
        raise Exception("Database connection failed")
    else:
        logger.info("Database connection successful")
    
    # Create database tables (in production, use Alembic migrations)
    if settings.is_development:
        try:
            create_tables()
            logger.info("Database tables created/verified")
        except Exception as e:
            logger.error(f"Failed to create database tables: {e}")
            raise Exception(f"Database table creation failed: {e}")
    
    # Initialize database health monitoring
    app.state.db_healthy = True
    app.state.startup_time = time.time()
    
    logger.info("Application startup completed")
    
    yield
    
    # Shutdown events
    logger.info("Shutting down Mobile Plan Management API...")
    
    # Clean up database connections
    try:
        from database import engine
        if engine:
            engine.dispose()
            logger.info("Database connections closed")
    except Exception as e:
        logger.warning(f"Error closing database connections: {e}")
    
    logger.info("Application shutdown completed")


# Create FastAPI application
app = FastAPI(
    title="Mobile Plan Management API",
    description="A comprehensive API for managing mobile plans and related services",
    version="1.0.0",
    docs_url="/docs" if settings.is_development else None,
    redoc_url="/redoc" if settings.is_development else None,
    openapi_url="/openapi.json" if settings.is_development else None,
    lifespan=lifespan
)

# Add trusted host middleware (security)
if settings.is_production:
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["*"]  # Configure appropriately for production
    )

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request middleware for logging and request ID
@app.middleware("http")
async def request_middleware(request: Request, call_next):
    """
    Middleware for request logging and request ID generation.
    
    Args:
        request: FastAPI request object
        call_next: Next middleware function
        
    Returns:
        Response: FastAPI response object
    """
    # Generate unique request ID
    request_id = str(uuid.uuid4())
    request.state.request_id = request_id
    
    # Log request
    start_time = time.time()
    logger.info(
        f"Request started: {request.method} {request.url.path} | "
        f"Request ID: {request_id} | "
        f"Client: {request.client.host if request.client else 'unknown'}"
    )
    
    # Process request
    response = await call_next(request)
    
    # Calculate processing time
    process_time = time.time() - start_time
    
    # Add request ID to response headers
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Process-Time"] = str(process_time)
    
    # Log response
    logger.info(
        f"Request completed: {request.method} {request.url.path} | "
        f"Status: {response.status_code} | "
        f"Duration: {process_time:.4f}s | "
        f"Request ID: {request_id}"
    )
    
    return response


# Add exception handlers
for exception_class, handler in exception_handlers.items():
    app.add_exception_handler(exception_class, handler)


# Include routers
app.include_router(
    health.router,
    tags=["Health Check"]
)

# Include main API router with all authentication and profile endpoints
app.include_router(api_router)

# Root endpoint
@app.get("/", tags=["Root"])
async def root():
    """
    Root endpoint providing basic API information.
    
    Returns:
        dict: Basic API information
    """
    return {
        "message": "Welcome to Telecom Application API",
        "version": "1.0.0",
        "docs": "/docs" if settings.is_development else "Documentation not available in production",
        "health": "/health",
        "api_endpoints": {
            "authentication": "/api/v1/auth/",
            "profile": "/api/v1/profile/",
            "health": "/api/v1/health"
        },
        "environment": settings.environment
    }


# Additional utility endpoints
@app.get("/info", tags=["Information"])
async def app_info():
    """
    Get application information.
    
    Returns:
        dict: Application information
    """
    return {
        "name": "Telecom Application API",
        "version": "1.0.0",
        "environment": settings.environment,
        "python_version": "3.8+",
        "fastapi_version": "0.104.1",
        "features": [
            "User Authentication & Registration",
            "OTP Verification (Email & SMS)",
            "User Profile Management",
            "Payment Method Management",
            "JWT Token Authentication",
            "Rate Limiting Protection",
            "Comprehensive Error Handling",
            "API Documentation"
        ],
        "endpoints": {
            "auth": [
                "POST /api/v1/auth/register",
                "POST /api/v1/auth/login", 
                "POST /api/v1/auth/verify-otp",
                "POST /api/v1/auth/request-otp",
                "POST /api/v1/auth/reset-password",
                "POST /api/v1/auth/refresh-token",
                "GET /api/v1/auth/me"
            ],
            "profile": [
                "GET /api/v1/profile",
                "PUT /api/v1/profile",
                "PUT /api/v1/profile/notifications",
                "GET /api/v1/profile/payment-methods",
                "POST /api/v1/profile/payment-methods",
                "PUT /api/v1/profile/payment-methods/{id}",
                "PUT /api/v1/profile/payment-methods/{id}/set-default",
                "DELETE /api/v1/profile/payment-methods/{id}"
            ]
        }
    }


if __name__ == "__main__":
    """
    Run the application directly with uvicorn.
    
    For production deployment, use a proper ASGI server configuration.
    """
    logger.info(f"Starting Telecom Application API server on {settings.host}:{settings.port}")
    
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=False,  # Disable reload to stop continuous file watching
        log_level=settings.log_level.lower(),
        access_log=True
    )
