"""
Security utilities for authentication and authorization.

This module provides password hashing, JWT token management, and OTP handling
functionality for secure user authentication.
"""

import secrets
import hashlib
import base64
from datetime import datetime, timedelta, timezone
from typing import Optional
from uuid import UUID

from jose import JWTError, jwt
try:
    # Temporarily disable passlib due to bcrypt 5.x compatibility issues
    # from passlib.context import CryptContext
    PASSLIB_AVAILABLE = False
except ImportError:
    PASSLIB_AVAILABLE = False

from config import settings
from app.schemas.auth import TokenData


# Fallback password hashing using hashlib + salt if passlib fails
def _fallback_hash_password(password: str) -> str:
    """Fallback password hashing using PBKDF2 with SHA256."""
    salt = secrets.token_bytes(32)
    key = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 100000)
    return base64.b64encode(salt + key).decode('ascii')


def _fallback_verify_password(password: str, hashed: str) -> bool:
    """Fallback password verification."""
    try:
        decoded = base64.b64decode(hashed.encode('ascii'))
        salt = decoded[:32]
        stored_key = decoded[32:]
        key = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 100000)
        return secrets.compare_digest(stored_key, key)
    except Exception:
        return False


# Try to initialize passlib, fall back to custom implementation if it fails
# Temporarily disable passlib due to bcrypt 5.x compatibility issues
USE_PASSLIB = False
pwd_context = None

# Original initialization code (disabled for now):
# try:
#     if PASSLIB_AVAILABLE:
#         # Suppress warnings for bcrypt version compatibility
#         import warnings
#         with warnings.catch_warnings():
#             warnings.simplefilter("ignore")
#             pwd_context = CryptContext(
#                 schemes=["bcrypt"], 
#                 deprecated="auto", 
#                 bcrypt__rounds=12,
#                 bcrypt__ident="2b"
#             )
#             # Test if bcrypt works with a dummy password
#             test_hash = pwd_context.hash("test")
#             USE_PASSLIB = True
#     else:
#         USE_PASSLIB = False
# except Exception as e:
#     # If there's any error with passlib/bcrypt, use fallback
#     print(f"Warning: Passlib/bcrypt initialization failed ({str(e)}), using fallback password hashing")
#     USE_PASSLIB = False


def get_password_hash(password: str) -> str:
    """
    Hash a plain password using bcrypt with 12 rounds or fallback to PBKDF2.
    
    Args:
        password (str): Plain text password to hash
        
    Returns:
        str: Hashed password
        
    Example:
        >>> hashed = get_password_hash("mypassword123")
        >>> len(hashed) > 50
        True
    """
    if USE_PASSLIB:
        # Truncate password to 72 bytes to comply with bcrypt limits
        if len(password.encode('utf-8')) > 72:
            password = password.encode('utf-8')[:72].decode('utf-8', errors='ignore')
        return pwd_context.hash(password)
    else:
        # Use fallback implementation
        return _fallback_hash_password(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a plain password against its hash.
    
    Args:
        plain_password (str): Plain text password to verify
        hashed_password (str): Hashed password to compare against
        
    Returns:
        bool: True if password matches, False otherwise
        
    Example:
        >>> hashed = get_password_hash("mypassword123")
        >>> verify_password("mypassword123", hashed)
        True
        >>> verify_password("wrongpassword", hashed)
        False
    """
    if USE_PASSLIB:
        # Truncate password to 72 bytes to comply with bcrypt limits
        if len(plain_password.encode('utf-8')) > 72:
            plain_password = plain_password.encode('utf-8')[:72].decode('utf-8', errors='ignore')
        try:
            return pwd_context.verify(plain_password, hashed_password)
        except Exception:
            # If passlib fails, try fallback method
            return _fallback_verify_password(plain_password, hashed_password)
    else:
        # Use fallback implementation
        return _fallback_verify_password(plain_password, hashed_password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    Create a JWT access token with user data and expiration.
    
    Args:
        data (dict): User data to encode in token (should include user_id, email)
        expires_delta (Optional[timedelta]): Custom expiration time
        
    Returns:
        str: Encoded JWT token
        
    Raises:
        ValueError: If required fields are missing from data
        
    Example:
        >>> token_data = {"user_id": "123", "email": "user@example.com"}
        >>> token = create_access_token(token_data)
        >>> isinstance(token, str)
        True
    """
    # Validate required fields
    if "user_id" not in data:
        raise ValueError("user_id is required in token data")
    if "email" not in data:
        raise ValueError("email is required in token data")
    
    to_encode = data.copy()
    
    # Set expiration time
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
    
    # Add claims
    to_encode.update({
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "sub": str(data["user_id"])  # Subject (user identifier)
    })
    
    # Encode token
    encoded_jwt = jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)
    return encoded_jwt


def decode_access_token(token: str) -> Optional[TokenData]:
    """
    Decode and validate a JWT access token.
    
    Args:
        token (str): JWT token to decode
        
    Returns:
        Optional[TokenData]: Token data if valid, None if invalid
        
    Example:
        >>> token_data = {"user_id": "123e4567-e89b-12d3-a456-426614174000", "email": "user@example.com"}
        >>> token = create_access_token(token_data)
        >>> decoded = decode_access_token(token)
        >>> str(decoded.user_id) == "123e4567-e89b-12d3-a456-426614174000"
        True
    """
    try:
        # Decode the token
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        
        # Extract user information
        user_id_str: str = payload.get("sub")
        email: str = payload.get("email")
        
        if user_id_str is None or email is None:
            return None
        
        # Convert user_id string to UUID
        try:
            user_id = UUID(user_id_str)
        except (ValueError, TypeError):
            return None
            
        # Create TokenData object
        token_data = TokenData(user_id=user_id, email=email)
        return token_data
        
    except JWTError:
        # Token is invalid or expired
        return None


def generate_otp() -> str:
    """
    Generate a 6-digit random OTP.
    
    Returns:
        str: 6-digit OTP string
        
    Example:
        >>> otp = generate_otp()
        >>> len(otp) == 6
        True
        >>> otp.isdigit()
        True
    """
    return f"{secrets.randbelow(1000000):06d}"


def hash_otp(otp: str) -> str:
    """
    Hash an OTP before storing in database.
    
    Args:
        otp (str): Plain OTP to hash
        
    Returns:
        str: Hashed OTP
        
    Example:
        >>> otp = "123456"
        >>> hashed = hash_otp(otp)
        >>> len(hashed) > 50
        True
    """
    if USE_PASSLIB:
        # OTPs are short, so no need to truncate, but let's be safe
        if len(otp.encode('utf-8')) > 72:
            otp = otp.encode('utf-8')[:72].decode('utf-8', errors='ignore')
        try:
            return pwd_context.hash(otp)
        except Exception:
            return _fallback_hash_password(otp)
    else:
        return _fallback_hash_password(otp)


def verify_otp_hash(plain_otp: str, hashed_otp: str) -> bool:
    """
    Verify a plain OTP against its hash.
    
    Args:
        plain_otp (str): Plain OTP to verify
        hashed_otp (str): Hashed OTP to compare against
        
    Returns:
        bool: True if OTP matches, False otherwise
        
    Example:
        >>> otp = "123456"
        >>> hashed = hash_otp(otp)
        >>> verify_otp_hash("123456", hashed)
        True
        >>> verify_otp_hash("654321", hashed)
        False
    """
    if USE_PASSLIB:
        # OTPs are short, so no need to truncate, but let's be safe
        if len(plain_otp.encode('utf-8')) > 72:
            plain_otp = plain_otp.encode('utf-8')[:72].decode('utf-8', errors='ignore')
        try:
            return pwd_context.verify(plain_otp, hashed_otp)
        except Exception:
            return _fallback_verify_password(plain_otp, hashed_otp)
    else:
        return _fallback_verify_password(plain_otp, hashed_otp)
