"""
FastAPI dependency utilities for authentication and authorization.

This module provides dependency injection functions for user authentication,
authorization, and database session management in FastAPI endpoints.
"""

from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from database import get_db
from app.models.user import User
from app.schemas.auth import TokenData
from app.utils.security import decode_access_token
from app.utils.exceptions import (
    InvalidTokenException,
    UserNotFoundException,
    InactiveUserException,
    InvalidCredentialsException,
)


# OAuth2 scheme for token authentication
oauth2_scheme = HTTPBearer(scheme_name="JWT")


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(oauth2_scheme)],
    db: Annotated[Session, Depends(get_db)]
) -> User:
    """
    Dependency to get the current authenticated user from JWT token.
    
    Args:
        credentials: JWT token from Authorization header
        db: Database session
        
    Returns:
        User: Current authenticated user
        
    Raises:
        InvalidTokenException: If token is invalid or expired
        UserNotFoundException: If user doesn't exist in database
        
    Example:
        ```python
        @app.get("/profile")
        async def get_profile(user: User = Depends(get_current_user)):
            return {"user_id": user.id, "email": user.email}
        ```
    """
    # Extract token from credentials
    token = credentials.credentials
    
    # Decode token
    token_data: TokenData = decode_access_token(token)
    if token_data is None:
        raise InvalidTokenException()
    
    # Fetch user from database
    user = db.query(User).filter(User.id == token_data.user_id).first()
    if user is None:
        raise UserNotFoundException()
    
    return user


async def get_current_active_user(
    current_user: Annotated[User, Depends(get_current_user)]
) -> User:
    """
    Dependency to get the current authenticated and active user.
    
    Args:
        current_user: Current authenticated user from get_current_user
        
    Returns:
        User: Current active user
        
    Raises:
        InactiveUserException: If user account is deactivated
        
    Example:
        ```python
        @app.get("/dashboard")
        async def get_dashboard(user: User = Depends(get_current_active_user)):
            return {"message": f"Welcome {user.first_name}!"}
        ```
    """
    if not current_user.is_active:
        raise InactiveUserException()
    
    return current_user


async def verify_admin(
    current_user: Annotated[User, Depends(get_current_user)]
) -> User:
    """
    Dependency to verify that the current user has admin privileges.
    
    Args:
        current_user: Current authenticated user from get_current_user
        
    Returns:
        User: Current user if they have admin role
        
    Raises:
        HTTPException: If user doesn't have admin privileges
        
    Example:
        ```python
        @app.delete("/users/{user_id}")
        async def delete_user(
            user_id: int, 
            admin: User = Depends(verify_admin)
        ):
            # Only admins can delete users
            pass
        ```
    """
    if not hasattr(current_user, 'role') or current_user.role != 'admin':
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions. Admin access required."
        )
    
    return current_user


async def verify_admin_or_self(
    user_id: int,
    current_user: Annotated[User, Depends(get_current_user)]
) -> User:
    """
    Dependency to verify that the current user is either an admin or accessing their own data.
    
    Args:
        user_id: ID of the user being accessed
        current_user: Current authenticated user
        
    Returns:
        User: Current user if they have permission
        
    Raises:
        HTTPException: If user doesn't have permission
        
    Example:
        ```python
        @app.get("/users/{user_id}/profile")
        async def get_user_profile(
            user_id: int,
            authorized_user: User = Depends(verify_admin_or_self)
        ):
            # User can access their own profile or admin can access any profile
            pass
        ```
    """
    # Check if user is admin
    if hasattr(current_user, 'role') and current_user.role == 'admin':
        return current_user
    
    # Check if user is accessing their own data
    if current_user.id == user_id:
        return current_user
    
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Not enough permissions. You can only access your own data."
    )


async def get_optional_user(
    credentials: HTTPAuthorizationCredentials = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> User | None:
    """
    Dependency to optionally get the current user (doesn't raise exception if no token).
    Useful for endpoints that work for both authenticated and anonymous users.
    
    Args:
        credentials: Optional JWT token from Authorization header
        db: Database session
        
    Returns:
        User | None: Current user if authenticated, None otherwise
        
    Example:
        ```python
        @app.get("/products")
        async def get_products(user: User | None = Depends(get_optional_user)):
            if user:
                # Show personalized products
                pass
            else:
                # Show general products
                pass
        ```
    """
    if not credentials:
        return None
    
    try:
        token = credentials.credentials
        token_data: TokenData = decode_access_token(token)
        
        if token_data is None:
            return None
        
        user = db.query(User).filter(User.id == token_data.user_id).first()
        return user if user and user.is_active else None
        
    except Exception:
        # If any error occurs, just return None instead of raising exception
        return None


# Type aliases for cleaner dependency injection
CurrentUser = Annotated[User, Depends(get_current_user)]
CurrentActiveUser = Annotated[User, Depends(get_current_active_user)]
AdminUser = Annotated[User, Depends(verify_admin)]
OptionalUser = Annotated[User | None, Depends(get_optional_user)]
DatabaseSession = Annotated[Session, Depends(get_db)]
