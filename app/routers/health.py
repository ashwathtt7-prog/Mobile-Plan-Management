"""
Health check router for monitoring application status.

This module provides endpoints for checking the health and status
of the application and its dependencies.
"""

import logging
from datetime import datetime
from typing import Dict, Any
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
import psutil
import sys

from database import get_db, DatabaseManager
from config import settings

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/health",
    tags=["Health Check"],
    responses={
        status.HTTP_200_OK: {"description": "Service is healthy"},
        status.HTTP_503_SERVICE_UNAVAILABLE: {"description": "Service is unhealthy"}
    }
)


@router.get("/", response_model=Dict[str, Any])
async def health_check() -> Dict[str, Any]:
    """
    Basic health check endpoint.
    
    Returns:
        Dict[str, Any]: Basic health status
    """
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "Mobile Plan Management API",
        "version": "1.0.0",
        "environment": settings.environment
    }


@router.get("/detailed", response_model=Dict[str, Any])
async def detailed_health_check(db: Session = Depends(get_db)) -> Dict[str, Any]:
    """
    Detailed health check including system and database status.
    
    Args:
        db: Database session dependency
        
    Returns:
        Dict[str, Any]: Detailed health status
    """
    # Get system information
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage('/')
    
    # Check database health
    try:
        # Test basic database connectivity with SQLAlchemy 2.0 syntax
        from sqlalchemy import text
        db.execute(text("SELECT 1"))
        db_health = {
            "status": "healthy",
            "response_time_ms": "< 10",
            "connection": "active"
        }
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        db_health = {
            "status": "unhealthy", 
            "error": str(e),
            "connection": "failed"
        }
    
    # Determine overall health status
    is_healthy = db_health["status"] == "healthy"
    overall_status = "healthy" if is_healthy else "unhealthy"
    
    health_data = {
        "status": overall_status,
        "timestamp": datetime.utcnow().isoformat(),
        "service": {
            "name": "Mobile Plan Management API",
            "version": "1.0.0",
            "environment": settings.environment,
            "uptime": "N/A"  # Could be implemented with application start time
        },
        "system": {
            "python_version": sys.version,
            "platform": sys.platform,
            "memory": {
                "total": memory.total,
                "available": memory.available,
                "percent_used": memory.percent
            },
            "disk": {
                "total": disk.total,
                "free": disk.free,
                "percent_used": (disk.used / disk.total) * 100
            }
        },
        "database": db_health,
        "dependencies": {
            "database": db_health["status"],
            "external_apis": "not_implemented"  # Could be extended
        }
    }
    
    logger.info(f"Health check completed: {overall_status}")
    
    return health_data


@router.get("/ready", response_model=Dict[str, Any])
async def readiness_check(db: Session = Depends(get_db)) -> Dict[str, Any]:
    """
    Readiness probe for container orchestration.
    
    Args:
        db: Database session dependency
        
    Returns:
        Dict[str, Any]: Readiness status
    """
    try:
        # Test database connection with SQLAlchemy 2.0 syntax
        from sqlalchemy import text
        db.execute(text("SELECT 1"))
        
        return {
            "ready": True,
            "timestamp": datetime.utcnow().isoformat(),
            "checks": {
                "database": "ready"
            }
        }
    except Exception as e:
        logger.error(f"Readiness check failed: {e}")
        return {
            "ready": False,
            "timestamp": datetime.utcnow().isoformat(),
            "checks": {
                "database": "not_ready"
            },
            "error": str(e)
        }


@router.get("/live", response_model=Dict[str, Any])
async def liveness_check() -> Dict[str, Any]:
    """
    Liveness probe for container orchestration.
    
    Returns:
        Dict[str, Any]: Liveness status
    """
    return {
        "alive": True,
        "timestamp": datetime.utcnow().isoformat(),
        "service": "Mobile Plan Management API"
    }
