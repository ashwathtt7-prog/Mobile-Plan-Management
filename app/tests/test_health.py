"""
Tests for health check endpoints.

This module contains tests for the health check functionality
to ensure the application and its dependencies are working correctly.
"""

import pytest
from fastapi.testclient import TestClient


class TestHealthEndpoints:
    """Test class for health check endpoints."""
    
    def test_basic_health_check(self, client: TestClient):
        """Test the basic health check endpoint."""
        response = client.get("/health/")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["status"] == "healthy"
        assert "timestamp" in data
        assert data["service"] == "Mobile Plan Management API"
        assert data["version"] == "1.0.0"
        assert "environment" in data
    
    def test_detailed_health_check(self, client: TestClient):
        """Test the detailed health check endpoint."""
        response = client.get("/health/detailed")
        
        assert response.status_code == 200
        data = response.json()
        
        # Check overall structure
        assert "status" in data
        assert "timestamp" in data
        assert "service" in data
        assert "system" in data
        assert "database" in data
        assert "dependencies" in data
        
        # Check service information
        service = data["service"]
        assert service["name"] == "Mobile Plan Management API"
        assert service["version"] == "1.0.0"
        assert "environment" in service
        
        # Check system information
        system = data["system"]
        assert "python_version" in system
        assert "platform" in system
        assert "memory" in system
        assert "disk" in system
        
        # Check memory info
        memory = system["memory"]
        assert "total" in memory
        assert "available" in memory
        assert "percent_used" in memory
        
        # Check disk info
        disk = system["disk"]
        assert "total" in disk
        assert "free" in disk
        assert "percent_used" in disk
    
    def test_readiness_check(self, client: TestClient):
        """Test the readiness probe endpoint."""
        response = client.get("/health/ready")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "ready" in data
        assert "timestamp" in data
        assert "checks" in data
        assert "database" in data["checks"]
    
    def test_liveness_check(self, client: TestClient):
        """Test the liveness probe endpoint."""
        response = client.get("/health/live")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["alive"] is True
        assert "timestamp" in data
        assert data["service"] == "Mobile Plan Management API"
    
    def test_health_check_response_headers(self, client: TestClient):
        """Test that health check responses include proper headers."""
        response = client.get("/health/")
        
        # Check for request ID header
        assert "x-request-id" in response.headers
        assert "x-process-time" in response.headers
        
        # Verify request ID format (should be UUID)
        request_id = response.headers["x-request-id"]
        assert len(request_id) == 36  # UUID length with hyphens
        assert request_id.count("-") == 4  # UUID format
    
    def test_health_check_performance(self, client: TestClient):
        """Test that health checks respond quickly."""
        response = client.get("/health/")
        
        # Check process time header
        process_time = float(response.headers["x-process-time"])
        assert process_time < 1.0  # Should respond in less than 1 second
    
    @pytest.mark.asyncio
    async def test_health_check_concurrent_requests(self, client: TestClient):
        """Test health check under concurrent requests."""
        import asyncio
        import httpx
        
        # Make multiple concurrent requests
        async with httpx.AsyncClient(app=client.app, base_url="http://test") as ac:
            tasks = [ac.get("/health/") for _ in range(10)]
            responses = await asyncio.gather(*tasks)
        
        # All requests should succeed
        for response in responses:
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "healthy"
