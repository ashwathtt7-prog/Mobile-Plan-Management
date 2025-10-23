"""
SMS utilities for sending OTP and notifications via SMS.

This module provides SMS sending functionality. Currently implemented as mock
functions that log to console. In production, integrate with actual SMS service
like Twilio, AWS SNS, or other SMS gateway providers.
"""

import logging
from typing import Optional

from config import settings
from app.utils.validators import normalize_mobile


# Setup logger for SMS operations
logger = logging.getLogger(__name__)


async def send_otp_sms(mobile: str, otp: str, purpose: str = "verification") -> bool:
    """
    Send OTP SMS to user for verification purposes.
    
    Args:
        mobile (str): Recipient mobile number
        otp (str): 6-digit OTP code
        purpose (str): Purpose of OTP (verification, password_reset, etc.)
        
    Returns:
        bool: True if SMS sent successfully, False otherwise
        
    Example:
        >>> success = await send_otp_sms("9876543210", "123456", "login")
        >>> success
        True
    """
    try:
        # Normalize mobile number
        normalized_mobile = normalize_mobile(mobile)
        
        if not normalized_mobile:
            logger.error(f"Invalid mobile number: {mobile}")
            return False
        
        # Mock implementation - log to console
        logger.info(f"📱 MOCK SMS SERVICE 📱")
        logger.info(f"To: +91{normalized_mobile}")
        logger.info(f"=" * 40)
        logger.info(f"Your OTP for {purpose}: {otp}")
        logger.info(f"")
        logger.info(f"Valid for 10 minutes. Do not share.")
        logger.info(f"- Mobile Plan Advisor")
        logger.info(f"=" * 40)
        
        # In production, replace with actual SMS service:
        # await sms_service.send_sms(
        #     to=f"+91{normalized_mobile}",
        #     message=f"Your OTP for {purpose}: {otp}. Valid for 10 minutes. Do not share. - Mobile Plan Advisor"
        # )
        
        return True
        
    except Exception as e:
        logger.error(f"Failed to send OTP SMS to {mobile}: {str(e)}")
        return False


async def send_notification_sms(mobile: str, message: str) -> bool:
    """
    Send general notification SMS to user.
    
    Args:
        mobile (str): Recipient mobile number
        message (str): SMS message content
        
    Returns:
        bool: True if SMS sent successfully, False otherwise
        
    Example:
        >>> success = await send_notification_sms(
        ...     "9876543210", 
        ...     "Your mobile plan recommendation is ready!"
        ... )
        >>> success
        True
    """
    try:
        # Normalize mobile number
        normalized_mobile = normalize_mobile(mobile)
        
        if not normalized_mobile:
            logger.error(f"Invalid mobile number: {mobile}")
            return False
        
        # Mock implementation - log to console
        logger.info(f"📱 MOCK SMS SERVICE 📱")
        logger.info(f"To: +91{normalized_mobile}")
        logger.info(f"=" * 40)
        logger.info(message)
        logger.info(f"- Mobile Plan Advisor")
        logger.info(f"=" * 40)
        
        # In production, replace with actual SMS service:
        # await sms_service.send_sms(
        #     to=f"+91{normalized_mobile}",
        #     message=f"{message} - Mobile Plan Advisor"
        # )
        
        return True
        
    except Exception as e:
        logger.error(f"Failed to send notification SMS to {mobile}: {str(e)}")
        return False


async def send_welcome_sms(mobile: str, name: str) -> bool:
    """
    Send welcome SMS to newly registered user.
    
    Args:
        mobile (str): Recipient mobile number
        name (str): User's first name
        
    Returns:
        bool: True if SMS sent successfully, False otherwise
        
    Example:
        >>> success = await send_welcome_sms("9876543210", "John")
        >>> success
        True
    """
    try:
        welcome_message = f"Welcome {name}! Thanks for joining Mobile Plan Advisor. Find the best mobile plans at our portal."
        return await send_notification_sms(mobile, welcome_message)
        
    except Exception as e:
        logger.error(f"Failed to send welcome SMS to {mobile}: {str(e)}")
        return False


async def send_password_reset_sms(mobile: str, otp: str) -> bool:
    """
    Send password reset OTP SMS to user.
    
    Args:
        mobile (str): Recipient mobile number
        otp (str): 6-digit OTP for password reset
        
    Returns:
        bool: True if SMS sent successfully, False otherwise
        
    Example:
        >>> success = await send_password_reset_sms("9876543210", "654321")
        >>> success
        True
    """
    try:
        # Mock implementation - log to console
        normalized_mobile = normalize_mobile(mobile)
        
        if not normalized_mobile:
            logger.error(f"Invalid mobile number: {mobile}")
            return False
        
        logger.info(f"📱 MOCK SMS SERVICE 📱")
        logger.info(f"To: +91{normalized_mobile}")
        logger.info(f"=" * 40)
        logger.info(f"Password reset OTP: {otp}")
        logger.info(f"")
        logger.info(f"Valid for 10 minutes. If you didn't request this, ignore this message.")
        logger.info(f"- Mobile Plan Advisor")
        logger.info(f"=" * 40)
        
        return True
        
    except Exception as e:
        logger.error(f"Failed to send password reset SMS to {mobile}: {str(e)}")
        return False


async def send_plan_alert_sms(mobile: str, plan_name: str, savings: float) -> bool:
    """
    Send plan recommendation alert SMS to user.
    
    Args:
        mobile (str): Recipient mobile number
        plan_name (str): Name of the recommended plan
        savings (float): Potential savings amount
        
    Returns:
        bool: True if SMS sent successfully, False otherwise
        
    Example:
        >>> success = await send_plan_alert_sms(
        ...     "9876543210", 
        ...     "Jio 2GB Daily", 
        ...     250.50
        ... )
        >>> success
        True
    """
    try:
        alert_message = f"New recommendation: {plan_name} plan could save you ₹{savings:.0f}/month! Check details in your dashboard."
        return await send_notification_sms(mobile, alert_message)
        
    except Exception as e:
        logger.error(f"Failed to send plan alert SMS to {mobile}: {str(e)}")
        return False


async def send_usage_alert_sms(mobile: str, usage_percent: int, plan_name: str) -> bool:
    """
    Send data usage alert SMS to user.
    
    Args:
        mobile (str): Recipient mobile number
        usage_percent (int): Usage percentage (0-100)
        plan_name (str): Current plan name
        
    Returns:
        bool: True if SMS sent successfully, False otherwise
        
    Example:
        >>> success = await send_usage_alert_sms(
        ...     "9876543210", 
        ...     85, 
        ...     "Airtel 1.5GB Daily"
        ... )
        >>> success
        True
    """
    try:
        if usage_percent >= 90:
            alert_message = f"Alert: {usage_percent}% data used in {plan_name}. Consider upgrading to avoid charges."
        elif usage_percent >= 75:
            alert_message = f"Notice: {usage_percent}% data used in {plan_name}. Monitor usage to avoid overage."
        else:
            alert_message = f"Update: {usage_percent}% data used in {plan_name}. You're on track!"
        
        return await send_notification_sms(mobile, alert_message)
        
    except Exception as e:
        logger.error(f"Failed to send usage alert SMS to {mobile}: {str(e)}")
        return False


def format_indian_mobile(mobile: str) -> str:
    """
    Format mobile number for display in Indian format.
    
    Args:
        mobile (str): Mobile number to format
        
    Returns:
        str: Formatted mobile number (+91 XXXXX XXXXX)
        
    Example:
        >>> format_indian_mobile("9876543210")
        '+91 98765 43210'
        >>> format_indian_mobile("+919876543210")
        '+91 98765 43210'
    """
    normalized = normalize_mobile(mobile)
    if len(normalized) == 10:
        return f"+91 {normalized[:5]} {normalized[5:]}"
    return mobile


def validate_sms_content(message: str) -> tuple[bool, str]:
    """
    Validate SMS content for length and character restrictions.
    
    Args:
        message (str): SMS message content
        
    Returns:
        tuple[bool, str]: (is_valid, error_message)
        
    Example:
        >>> valid, error = validate_sms_content("Hello World!")
        >>> valid
        True
        >>> valid, error = validate_sms_content("A" * 200)
        >>> valid
        False
    """
    if not message:
        return False, "Message cannot be empty"
    
    # SMS length limit (160 characters for single SMS)
    if len(message) > 160:
        return False, f"Message too long ({len(message)}/160 characters). Consider shortening."
    
    # Check for invalid characters (basic check)
    invalid_chars = ['\x00', '\x01', '\x02', '\x03', '\x04', '\x05', '\x06', '\x07', '\x08']
    if any(char in message for char in invalid_chars):
        return False, "Message contains invalid characters"
    
    return True, "Message is valid"
