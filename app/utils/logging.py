"""
Logging configuration for the mobile plan management application.

This module sets up comprehensive logging with console and file output,
log rotation, and different configurations for development and production.
"""

import logging
import logging.handlers
import os
import sys
from pathlib import Path
from typing import Dict, Any

from config import settings


def setup_logging() -> Dict[str, Any]:
    """
    Setup logging configuration for the application.
    
    Returns:
        Dict[str, Any]: Logging configuration dictionary
    """
    # Create logs directory if it doesn't exist
    log_dir = Path(settings.log_file).parent
    log_dir.mkdir(parents=True, exist_ok=True)
    
    # Define log format
    log_format = {
        "development": "%(asctime)s | %(name)s | %(levelname)s | %(message)s",
        "production": "%(asctime)s | %(name)s | %(levelname)s | %(funcName)s:%(lineno)d | %(message)s"
    }
    
    formatter_class = logging.Formatter
    current_format = log_format.get(settings.environment, log_format["development"])
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, settings.log_level))
    
    # Clear existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, settings.log_level))
    console_formatter = formatter_class(current_format)
    console_handler.setFormatter(console_formatter)
    root_logger.addHandler(console_handler)
    
    # File handler with rotation
    file_handler = logging.handlers.RotatingFileHandler(
        filename=settings.log_file,
        maxBytes=10 * 1024 * 1024,  # 10 MB
        backupCount=5,
        encoding="utf-8"
    )
    file_handler.setLevel(getattr(logging, settings.log_level))
    file_formatter = formatter_class(current_format)
    file_handler.setFormatter(file_formatter)
    root_logger.addHandler(file_handler)
    
    # Configure specific loggers
    configure_specific_loggers()
    
    logging.info(f"Logging configured for {settings.environment} environment")
    logging.info(f"Log level: {settings.log_level}")
    logging.info(f"Log file: {settings.log_file}")
    
    return {
        "level": settings.log_level,
        "format": current_format,
        "file": settings.log_file,
        "environment": settings.environment
    }


def configure_specific_loggers() -> None:
    """Configure specific loggers for different modules."""
    
    # SQLAlchemy logger
    sqlalchemy_logger = logging.getLogger("sqlalchemy.engine")
    if settings.is_development and settings.log_level == "DEBUG":
        sqlalchemy_logger.setLevel(logging.INFO)
    else:
        sqlalchemy_logger.setLevel(logging.WARNING)
    
    # Uvicorn logger
    uvicorn_logger = logging.getLogger("uvicorn")
    uvicorn_logger.setLevel(logging.INFO)
    
    # FastAPI logger
    fastapi_logger = logging.getLogger("fastapi")
    fastapi_logger.setLevel(logging.INFO)
    
    # HTTP client logger
    httpx_logger = logging.getLogger("httpx")
    httpx_logger.setLevel(logging.WARNING)
    
    # Application loggers
    app_logger = logging.getLogger("app")
    app_logger.setLevel(getattr(logging, settings.log_level))


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance for a specific module.
    
    Args:
        name: Logger name (usually __name__)
        
    Returns:
        logging.Logger: Configured logger instance
    """
    return logging.getLogger(name)


class LoggerMixin:
    """Mixin class to add logging capability to any class."""
    
    @property
    def logger(self) -> logging.Logger:
        """Get logger instance for the class."""
        return logging.getLogger(self.__class__.__module__ + "." + self.__class__.__name__)


# Context manager for temporary log level changes
class TemporaryLogLevel:
    """Context manager to temporarily change log level."""
    
    def __init__(self, logger: logging.Logger, level: str):
        self.logger = logger
        self.new_level = getattr(logging, level.upper())
        self.old_level = logger.level
    
    def __enter__(self):
        self.logger.setLevel(self.new_level)
        return self.logger
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.logger.setLevel(self.old_level)
