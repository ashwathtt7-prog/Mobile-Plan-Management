"""
Global exception handlers for the FastAPI application.

This module defines custom exception handlers for different types of errors
that can occur in the application, providing consistent error responses.
"""

import logging
from typing import Dict, Any, Union
from fastapi import Request, HTTPException, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
from pydantic import ValidationError

from app.utils.exceptions import (
    MobilePlanException,
    ValidationException,
    AuthenticationException,
    AuthorizationException,
    NotFoundException,
    ConflictException,
    DatabaseException,
    ExternalServiceException,
    RateLimitException
)

logger = logging.getLogger(__name__)


def create_error_response(
    status_code: int,
    message: str,
    detail: Union[str, Dict[str, Any], None] = None,
    request_id: str = None
) -> Dict[str, Any]:
    """
    Create a standardized error response.
    
    Args:
        status_code: HTTP status code
        message: Error message
        detail: Additional error details
        request_id: Unique request identifier
        
    Returns:
        Dict[str, Any]: Standardized error response
    """
    error_response = {
        "error": True,
        "status_code": status_code,
        "message": message,
        "timestamp": None,  # Will be set by middleware if available
    }
    
    if detail:
        error_response["detail"] = detail
    
    if request_id:
        error_response["request_id"] = request_id
    
    return error_response


async def mobile_plan_exception_handler(
    request: Request,
    exc: MobilePlanException
) -> JSONResponse:
    """
    Handle custom MobilePlanException and its subclasses.
    
    Args:
        request: FastAPI request object
        exc: MobilePlanException instance
        
    Returns:
        JSONResponse: Error response
    """
    logger.error(f"MobilePlanException: {exc.message} | Detail: {exc.detail}")
    
    response = create_error_response(
        status_code=exc.status_code,
        message=exc.message,
        detail=exc.detail,
        request_id=getattr(request.state, "request_id", None)
    )
    
    return JSONResponse(
        status_code=exc.status_code,
        content=response
    )


async def http_exception_handler(
    request: Request,
    exc: HTTPException
) -> JSONResponse:
    """
    Handle FastAPI HTTPException.
    
    Args:
        request: FastAPI request object
        exc: HTTPException instance
        
    Returns:
        JSONResponse: Error response
    """
    logger.warning(f"HTTPException: {exc.status_code} | {exc.detail}")
    
    response = create_error_response(
        status_code=exc.status_code,
        message="HTTP error occurred",
        detail=exc.detail,
        request_id=getattr(request.state, "request_id", None)
    )
    
    return JSONResponse(
        status_code=exc.status_code,
        content=response
    )


async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError
) -> JSONResponse:
    """
    Handle Pydantic validation errors.
    
    Args:
        request: FastAPI request object
        exc: RequestValidationError instance
        
    Returns:
        JSONResponse: Error response
    """
    logger.warning(f"Validation error: {exc.errors()}")
    
    # Format validation errors
    formatted_errors = []
    for error in exc.errors():
        formatted_errors.append({
            "field": " -> ".join(str(loc) for loc in error["loc"]),
            "message": error["msg"],
            "type": error["type"]
        })
    
    response = create_error_response(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        message="Validation failed",
        detail={"validation_errors": formatted_errors},
        request_id=getattr(request.state, "request_id", None)
    )
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=response
    )


async def sqlalchemy_exception_handler(
    request: Request,
    exc: SQLAlchemyError
) -> JSONResponse:
    """
    Handle SQLAlchemy database errors.
    
    Args:
        request: FastAPI request object
        exc: SQLAlchemyError instance
        
    Returns:
        JSONResponse: Error response
    """
    logger.error(f"Database error: {str(exc)}")
    
    # Handle specific database errors
    if isinstance(exc, IntegrityError):
        message = "Data integrity constraint violation"
        status_code = status.HTTP_409_CONFLICT
    else:
        message = "Database operation failed"
        status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    
    response = create_error_response(
        status_code=status_code,
        message=message,
        detail={"database_error": str(exc)} if logger.level <= logging.DEBUG else None,
        request_id=getattr(request.state, "request_id", None)
    )
    
    return JSONResponse(
        status_code=status_code,
        content=response
    )


async def general_exception_handler(
    request: Request,
    exc: Exception
) -> JSONResponse:
    """
    Handle unexpected exceptions.
    
    Args:
        request: FastAPI request object
        exc: Exception instance
        
    Returns:
        JSONResponse: Error response
    """
    logger.error(f"Unexpected error: {type(exc).__name__}: {str(exc)}", exc_info=True)
    
    response = create_error_response(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        message="Internal server error",
        detail={"error_type": type(exc).__name__} if logger.level <= logging.DEBUG else None,
        request_id=getattr(request.state, "request_id", None)
    )
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=response
    )


# Exception handlers mapping
exception_handlers = {
    MobilePlanException: mobile_plan_exception_handler,
    HTTPException: http_exception_handler,
    RequestValidationError: validation_exception_handler,
    SQLAlchemyError: sqlalchemy_exception_handler,
    Exception: general_exception_handler,
}
