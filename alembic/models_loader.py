"""
Alembic models import helper.

This module imports all models to ensure they're registered with SQLAlchemy Base.
"""

# Import SQLAlchemy base first
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from database import Base

# Force import all models by importing them directly without circular dependencies
# We'll use dynamic imports to avoid circular import issues

import importlib.util

def load_models():
    """Load all models to register them with Base."""
    # Define model files
    model_files = [
        'app/models/user.py',
        'app/models/user_profile.py', 
        'app/models/payment_method.py',
        'app/models/otp.py'
    ]
    
    for model_file in model_files:
        try:
            spec = importlib.util.spec_from_file_location("temp_module", model_file)
            if spec and spec.loader:
                module = importlib.util.module_from_spec(spec)
                # Make sure database Base is available
                module.Base = Base
                spec.loader.exec_module(module)
        except Exception as e:
            print(f"Warning: Could not load {model_file}: {e}")
            
    return Base

# Load all models
Base = load_models()
