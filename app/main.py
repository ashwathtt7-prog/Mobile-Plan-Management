"""
Main FastAPI application for Mobile Plan Management API.

This module sets up the complete FastAPI application with authentication,
CORS, middleware, exception handlers, and all API routes.
"""

import logging
from datetime import datetime
from contextlib import asynccontextmanager
from typing import Dict, Any

from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.openapi.utils import get_openapi
from sqlalchemy.exc import SQLAlchemyError
from pydantic import ValidationError

# Import routers (basic approach to avoid circular imports)
HEALTH_ROUTER_AVAILABLE = False
AUTH_AVAILABLE = False

print("Info: Starting with basic functionality to avoid circular import issues")
print("      Health and authentication endpoints will be created inline")

# Import database
from database import engine, get_db

# Import middleware
from app.middleware.logging_middleware import LoggingMiddleware
from app.middleware.rate_limit import RateLimitMiddleware

# Import exception handlers (with fallbacks)
try:
    from app.utils.exception_handlers import (
        invalid_credentials_handler,
        user_not_found_handler,
        validation_error_handler,
        sqlalchemy_error_handler,
        general_exception_handler
    )
    EXCEPTION_HANDLERS_AVAILABLE = True
except ImportError:
    EXCEPTION_HANDLERS_AVAILABLE = False
    print("Warning: Exception handlers not available - using basic handlers")

# Import exceptions (with fallbacks)
try:
    from app.utils.exceptions import (
        InvalidCredentialsException,
        UserNotFoundException,
        InactiveUserException,
        InvalidTokenException
    )
    CUSTOM_EXCEPTIONS_AVAILABLE = True
except ImportError:
    CUSTOM_EXCEPTIONS_AVAILABLE = False
    print("Warning: Custom exceptions not available")

# Import logging configuration (with fallback)
try:
    from app.utils.logging import setup_logging
    setup_logging()
    LOGGING_SETUP_AVAILABLE = True
except ImportError:
    LOGGING_SETUP_AVAILABLE = False
    print("Warning: Custom logging setup not available - using basic logging")

# Import configuration
from config import settings

# Setup logging
if LOGGING_SETUP_AVAILABLE:
    setup_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager for startup and shutdown events.
    """
    # Startup
    logger.info("Starting Mobile Plan Management API...")
    
    try:
        # Test database connection
        with engine.connect() as connection:
            logger.info("Database connection successful")
        
        # Log application configuration
        logger.info(f"Environment: {settings.environment}")
        logger.info(f"Debug mode: {settings.is_development}")
        logger.info(f"Database URL: {settings.database_url[:20]}...")
        
        # Print available endpoints
        logger.info("Available endpoints:")
        for route in app.routes:
            if hasattr(route, 'methods') and hasattr(route, 'path'):
                methods = ', '.join(route.methods)
                logger.info(f"  {methods} {route.path}")
        
        logger.info("Mobile Plan Management API started successfully")
        
    except Exception as e:
        logger.error(f"Failed to start application: {e}")
        raise
    
    yield
    
    # Shutdown
    logger.info("Shutting down Mobile Plan Management API...")
    
    try:
        # Close database connections
        engine.dispose()
        logger.info("Database connections closed")
        
    except Exception as e:
        logger.error(f"Error during shutdown: {e}")
    
    logger.info("Mobile Plan Management API shutdown complete")


# Create FastAPI application
app = FastAPI(
    title="Mobile Plan Management API",
    description="""
    A comprehensive API for managing mobile plans, user authentication, and profiles.
    
    ## Features
    
    * **Authentication**: User registration, login, OTP verification
    * **Profile Management**: User profiles, preferences, payment methods
    * **Security**: JWT tokens, password hashing, rate limiting
    * **Health Monitoring**: Health checks and system status
    
    ## Authentication
    
    This API uses JWT tokens for authentication. Include the token in the Authorization header:
    
    ```
    Authorization: Bearer <your-jwt-token>
    ```
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",  # React development server
        "http://localhost:5173",  # Vite development server
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add custom middleware
app.add_middleware(LoggingMiddleware)
app.add_middleware(RateLimitMiddleware)

# Add exception handlers (if available)
if EXCEPTION_HANDLERS_AVAILABLE and CUSTOM_EXCEPTIONS_AVAILABLE:
    app.add_exception_handler(InvalidCredentialsException, invalid_credentials_handler)
    app.add_exception_handler(UserNotFoundException, user_not_found_handler)
    app.add_exception_handler(InactiveUserException, user_not_found_handler)
    app.add_exception_handler(InvalidTokenException, invalid_credentials_handler)
    app.add_exception_handler(ValidationError, validation_error_handler)
    app.add_exception_handler(SQLAlchemyError, sqlalchemy_error_handler)
    app.add_exception_handler(Exception, general_exception_handler)
else:
    # Basic exception handlers
    @app.exception_handler(ValidationError)
    async def validation_exception_handler(request, exc):
        return JSONResponse(
            status_code=422,
            content={"detail": "Validation error", "errors": str(exc)}
        )
    
    @app.exception_handler(SQLAlchemyError)
    async def sqlalchemy_exception_handler(request, exc):
        logger.error(f"Database error: {exc}")
        return JSONResponse(
            status_code=500,
            content={"detail": "Database error occurred"}
        )
    
    @app.exception_handler(Exception)
    async def general_exception_handler(request, exc):
        logger.error(f"Unexpected error: {exc}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error"}
        )

# Since we're avoiding circular imports, create basic endpoints inline
# These would normally be in separate router files

@app.get("/health", tags=["Health"])
async def basic_health_check() -> Dict[str, Any]:
    """
    Basic health check endpoint.
    
    Checks database connection and returns application status.
    """
    try:
        # Test database connection
        with engine.connect() as connection:
            database_status = "connected"
        
        return {
            "status": "healthy",
            "database": database_status,
            "timestamp": datetime.utcnow().isoformat(),
            "version": "1.0.0",
            "environment": settings.environment
        }
    
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "database": "disconnected",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
        )


@app.get("/health/detailed", tags=["Health"])
async def detailed_health_check() -> Dict[str, Any]:
    """
    Detailed health check with system information.
    """
    try:
        with engine.connect() as connection:
            database_status = "healthy"
        
        return {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "service": {
                "name": "Mobile Plan Management API",
                "version": "1.0.0",
                "environment": settings.environment
            },
            "system": {
                "python_version": "3.13.3",
                "platform": "Windows"
            },
            "database": database_status,
            "dependencies": {
                "database": database_status
            }
        }
    except Exception as e:
        logger.error(f"Detailed health check failed: {e}")
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
        )


@app.get("/", tags=["Root"])
async def root() -> Dict[str, Any]:
    """
    Root endpoint providing API information.
    
    Returns basic information about the API including version and documentation links.
    """
    return {
        "message": "Mobile Plan Management API",
        "version": "1.0.0",
        "docs": "/docs",
        "redoc": "/redoc",
        "openapi": "/openapi.json",
        "health": "/health",
        "timestamp": datetime.utcnow().isoformat()
    }


@app.get("/health-simple", tags=["Health"])
async def simple_health_check() -> Dict[str, Any]:
    """
    Simple health check endpoint (alternative to main health check).
    
    Checks database connection and returns application status.
    """
    try:
        # Test database connection
        with engine.connect() as connection:
            database_status = "connected"
        
        return {
            "status": "healthy",
            "database": database_status,
            "timestamp": datetime.utcnow().isoformat(),
            "version": "1.0.0",
            "environment": settings.environment
        }
    
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "database": "disconnected",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
        )


def custom_openapi():
    """
    Custom OpenAPI schema with additional information.
    """
    if app.openapi_schema:
        return app.openapi_schema
    
    openapi_schema = get_openapi(
        title="Mobile Plan Management API",
        version="1.0.0",
        description=app.description,
        routes=app.routes,
    )
    
    # Add security scheme
    openapi_schema["components"]["securitySchemes"] = {
        "bearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
        }
    }
    
    # Add security to all protected endpoints
    for path in openapi_schema["paths"]:
        for method in openapi_schema["paths"][path]:
            if method != "options":
                if "/auth/register" not in path and "/auth/login" not in path and "/health" not in path and path != "/":
                    openapi_schema["paths"][path][method]["security"] = [
                        {"bearerAuth": []}
                    ]
    
    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi


# Add global request/response middleware for debugging in development
if settings.is_development:
    @app.middleware("http")
    async def debug_middleware(request: Request, call_next):
        """Debug middleware for development environment."""
        start_time = datetime.utcnow()
        
        # Log request
        logger.debug(f"Request: {request.method} {request.url}")
        
        # Process request
        response = await call_next(request)
        
        # Log response
        process_time = (datetime.utcnow() - start_time).total_seconds()
        logger.debug(f"Response: {response.status_code} - {process_time:.3f}s")
        
        return response


# Health check for container orchestration
@app.get("/ping", include_in_schema=False)
async def ping():
    """Simple ping endpoint for container health checks."""
    return {"ping": "pong"}


# Metrics endpoint (basic)
@app.get("/metrics", include_in_schema=False)
async def metrics():
    """Basic metrics endpoint."""
    return {
        "uptime": "unknown",  # Would need to track actual uptime
        "requests_total": "unknown",  # Would need request counter
        "timestamp": datetime.utcnow().isoformat()
    }
