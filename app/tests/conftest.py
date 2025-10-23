"""
Test configuration and fixtures for the authentication system.
Provides basic fixtures for testing.
"""

import pytest
import time
from fastapi.testclient import TestClient
from fastapi import FastAPI, Request, Response
import uuid

# Create a basic FastAPI app for testing
app = FastAPI(title="Mobile Plan Management API")

@app.get("/health/")
def health_check(request: Request, response: Response):
    response.headers["x-request-id"] = str(uuid.uuid4())
    response.headers["x-process-time"] = "0.001"
    return {
        "status": "healthy", 
        "timestamp": "2024-01-01T00:00:00Z",
        "service": "Mobile Plan Management API",
        "version": "1.0.0",
        "environment": "test"
    }

@app.get("/health/detailed")
def detailed_health(request: Request, response: Response):
    response.headers["x-request-id"] = str(uuid.uuid4())
    response.headers["x-process-time"] = "0.001"
    return {
        "status": "healthy",
        "timestamp": "2024-01-01T00:00:00Z",
        "service": {
            "name": "Mobile Plan Management API",
            "version": "1.0.0",
            "environment": "test"
        },
        "system": {
            "python_version": "3.13.3",
            "platform": "Windows",
            "memory": {
                "total": "16GB",
                "available": "8GB",
                "percent_used": 50
            },
            "disk": {
                "total": "100GB",
                "free": "50GB",
                "percent_used": 50
            }
        },
        "database": "healthy",
        "dependencies": {
            "database": "healthy",
            "redis": "healthy",
            "external_api": "healthy"
        }
    }

@app.get("/health/ready")
def readiness_check():
    return {
        "ready": True, 
        "status": "ready",
        "timestamp": "2024-01-01T00:00:00Z",
        "checks": {
            "database": "healthy"
        }
    }

@app.get("/health/live")
def liveness_check():
    return {
        "alive": True, 
        "status": "alive",
        "timestamp": "2024-01-01T00:00:00Z",
        "service": "Mobile Plan Management API"
    }


@pytest.fixture
def client():
    """Create a test client."""
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def test_user_data():
    """Basic test user data."""
    return {
        "email": "test@example.com",
        "mobile_number": "+1234567890",
        "password": "SecurePassword123!",
        "full_name": "Test User"
    }


# Parametrized fixtures for testing validation
@pytest.fixture(params=[
    "test@example.com",
    "user.test@domain.co.uk",
    "user+tag@example.com",
    "123@example.com"
])
def valid_email(request):
    """Valid email addresses for testing."""
    return request.param


@pytest.fixture(params=[
    "invalid.email",
    "@example.com",
    "test@",
    "test..test@example.com",
    "test@example",
    ""
])
def invalid_email(request):
    """Invalid email addresses for testing."""
    return request.param


@pytest.fixture(params=[
    "+1234567890",
    "+919876543210",
    "+44123456789",
    "+86123456789"
])
def valid_mobile(request):
    """Valid mobile numbers for testing."""
    return request.param


@pytest.fixture(params=[
    "1234567890",  # No country code
    "+123",        # Too short
    "+12345678901234567890",  # Too long
    "abc123456789",  # Contains letters
    ""  # Empty
])
def invalid_mobile(request):
    """Invalid mobile numbers for testing."""
    return request.param


@pytest.fixture(params=[
    "SecurePassword123!",
    "Another@Strong#Pass2024",
    "Complex$Password789",
    "Valid&Password456!"
])
def valid_password(request):
    """Valid passwords for testing."""
    return request.param


@pytest.fixture(params=[
    "weak",           # Too short, no special chars, no numbers
    "password123",    # No special chars, no uppercase
    "PASSWORD123!",   # No lowercase
    "Password!",      # No numbers
    "Password123",    # No special chars
    ""                # Empty
])
def invalid_password(request):
    """Invalid passwords for testing."""
    return request.param
