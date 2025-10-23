"""
Main entry point for running the Mobile Plan Management API server.

This script starts the FastAPI application using uvicorn with appropriate
configuration based on the environment settings.
"""

import uvicorn
import sys
import os

# Add the project root to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config import settings


def main():
    """
    Main function to start the server.
    """
    print("🚀 Starting Mobile Plan Management API...")
    print(f"📊 Environment: {settings.environment}")
    print(f"🔧 Debug mode: {settings.is_development}")
    print(f"🌐 Server will be available at: http://0.0.0.0:8000")
    print(f"📚 API documentation: http://localhost:8000/docs")
    print(f"🔍 Alternative docs: http://localhost:8000/redoc")
    print("=" * 50)
    
    # Configure uvicorn based on environment
    config = {
        "app": "app.main:app",
        "host": "0.0.0.0",
        "port": 8000,
        "reload": settings.is_development,
        "log_level": settings.log_level.lower(),
        "access_log": True,
        "loop": "auto"
    }
    
    # Add reload directories for development
    if settings.is_development:
        config["reload_dirs"] = ["app", "config.py"]
        config["reload_excludes"] = ["*.pyc", "*.pyo", "*~", "*.log"]
    
    try:
        uvicorn.run(**config)
    except KeyboardInterrupt:
        print("\n🛑 Server stopped by user")
    except Exception as e:
        print(f"❌ Failed to start server: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
