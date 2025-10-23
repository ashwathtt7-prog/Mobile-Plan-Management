"""
Email utilities for sending notifications and OTP emails.

This module provides email sending functionality. Currently implemented as mock
functions that log to console. In production, integrate with actual email service
like SendGrid, AWS SES, or SMTP server.
"""

import logging
from typing import Optional

from config import settings


# Setup logger for email operations
logger = logging.getLogger(__name__)


async def send_otp_email(email: str, otp: str, purpose: str = "verification") -> bool:
    """
    Send OTP email to user for verification purposes.
    
    Args:
        email (str): Recipient email address
        otp (str): 6-digit OTP code
        purpose (str): Purpose of OTP (verification, password_reset, etc.)
        
    Returns:
        bool: True if email sent successfully, False otherwise
        
    Example:
        >>> success = await send_otp_email("user@example.com", "123456", "login")
        >>> success
        True
    """
    try:
        # Mock implementation - log to console
        logger.info(f"📧 MOCK EMAIL SERVICE 📧")
        logger.info(f"To: {email}")
        logger.info(f"Subject: Your OTP for {purpose}")
        logger.info(f"=" * 50)
        logger.info(f"Your OTP Code: {otp}")
        logger.info(f"")
        logger.info(f"This code is valid for 10 minutes.")
        logger.info(f"Please do not share this code with anyone.")
        logger.info(f"=" * 50)
        
        # In production, replace with actual email service:
        # await email_service.send_email(
        #     to=email,
        #     subject=f"Your OTP for {purpose}",
        #     html_content=generate_otp_email_template(otp, purpose)
        # )
        
        return True
        
    except Exception as e:
        logger.error(f"Failed to send OTP email to {email}: {str(e)}")
        return False


async def send_welcome_email(email: str, name: str) -> bool:
    """
    Send welcome email to newly registered user.
    
    Args:
        email (str): Recipient email address
        name (str): User's first name
        
    Returns:
        bool: True if email sent successfully, False otherwise
        
    Example:
        >>> success = await send_welcome_email("user@example.com", "John")
        >>> success
        True
    """
    try:
        # Mock implementation - log to console
        logger.info(f"📧 MOCK EMAIL SERVICE 📧")
        logger.info(f"To: {email}")
        logger.info(f"Subject: Welcome to Mobile Plan Advisor!")
        logger.info(f"=" * 50)
        logger.info(f"Hello {name}!")
        logger.info(f"")
        logger.info(f"Welcome to Mobile Plan Advisor! 🎉")
        logger.info(f"")
        logger.info(f"Thank you for joining our platform. You can now:")
        logger.info(f"• Compare mobile plans from different providers")
        logger.info(f"• Get AI-powered plan recommendations")
        logger.info(f"• Manage your profile and preferences")
        logger.info(f"• Track your usage and savings")
        logger.info(f"")
        logger.info(f"Get started by exploring our plan comparison tool!")
        logger.info(f"")
        logger.info(f"Best regards,")
        logger.info(f"The Mobile Plan Advisor Team")
        logger.info(f"=" * 50)
        
        return True
        
    except Exception as e:
        logger.error(f"Failed to send welcome email to {email}: {str(e)}")
        return False


async def send_password_reset_email(email: str, otp: str) -> bool:
    """
    Send password reset OTP email to user.
    
    Args:
        email (str): Recipient email address
        otp (str): 6-digit OTP for password reset
        
    Returns:
        bool: True if email sent successfully, False otherwise
        
    Example:
        >>> success = await send_password_reset_email("user@example.com", "654321")
        >>> success
        True
    """
    try:
        # Mock implementation - log to console
        logger.info(f"📧 MOCK EMAIL SERVICE 📧")
        logger.info(f"To: {email}")
        logger.info(f"Subject: Password Reset Request")
        logger.info(f"=" * 50)
        logger.info(f"Password Reset Request")
        logger.info(f"")
        logger.info(f"We received a request to reset your password.")
        logger.info(f"")
        logger.info(f"Your password reset OTP: {otp}")
        logger.info(f"")
        logger.info(f"This code is valid for 10 minutes.")
        logger.info(f"")
        logger.info(f"If you didn't request this, please ignore this email.")
        logger.info(f"Your password will remain unchanged.")
        logger.info(f"")
        logger.info(f"Best regards,")
        logger.info(f"The Mobile Plan Advisor Team")
        logger.info(f"=" * 50)
        
        return True
        
    except Exception as e:
        logger.error(f"Failed to send password reset email to {email}: {str(e)}")
        return False


async def send_notification_email(
    email: str, 
    subject: str, 
    message: str, 
    user_name: Optional[str] = None
) -> bool:
    """
    Send general notification email to user.
    
    Args:
        email (str): Recipient email address
        subject (str): Email subject
        message (str): Email message content
        user_name (Optional[str]): User's name for personalization
        
    Returns:
        bool: True if email sent successfully, False otherwise
        
    Example:
        >>> success = await send_notification_email(
        ...     "user@example.com", 
        ...     "Plan Recommendation", 
        ...     "We found a better plan for you!",
        ...     "John"
        ... )
        >>> success
        True
    """
    try:
        # Mock implementation - log to console
        logger.info(f"📧 MOCK EMAIL SERVICE 📧")
        logger.info(f"To: {email}")
        logger.info(f"Subject: {subject}")
        logger.info(f"=" * 50)
        
        if user_name:
            logger.info(f"Hello {user_name}!")
            logger.info(f"")
        
        logger.info(message)
        logger.info(f"")
        logger.info(f"Best regards,")
        logger.info(f"The Mobile Plan Advisor Team")
        logger.info(f"=" * 50)
        
        return True
        
    except Exception as e:
        logger.error(f"Failed to send notification email to {email}: {str(e)}")
        return False


def generate_otp_email_template(otp: str, purpose: str) -> str:
    """
    Generate HTML email template for OTP emails.
    
    Args:
        otp (str): OTP code
        purpose (str): Purpose of the OTP
        
    Returns:
        str: HTML email template
    """
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Your OTP Code</title>
    </head>
    <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
        <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
            <div style="background: #f8f9fa; padding: 20px; border-radius: 8px;">
                <h2 style="color: #007bff; margin-bottom: 20px;">Your OTP Code</h2>
                
                <p>You requested an OTP for {purpose}.</p>
                
                <div style="background: #007bff; color: white; padding: 15px; text-align: center; border-radius: 4px; margin: 20px 0;">
                    <h3 style="margin: 0; font-size: 24px; letter-spacing: 3px;">{otp}</h3>
                </div>
                
                <p><strong>This code is valid for 10 minutes.</strong></p>
                <p>Please do not share this code with anyone.</p>
                
                <hr style="margin: 30px 0; border: none; border-top: 1px solid #ddd;">
                
                <p style="color: #666; font-size: 14px;">
                    If you didn't request this code, please ignore this email.
                </p>
                
                <p style="color: #666; font-size: 14px;">
                    Best regards,<br>
                    The Mobile Plan Advisor Team
                </p>
            </div>
        </div>
    </body>
    </html>
    """


def generate_welcome_email_template(name: str) -> str:
    """
    Generate HTML email template for welcome emails.
    
    Args:
        name (str): User's name
        
    Returns:
        str: HTML email template
    """
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Welcome to Mobile Plan Advisor</title>
    </head>
    <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
        <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
            <div style="background: #f8f9fa; padding: 20px; border-radius: 8px;">
                <h2 style="color: #007bff; margin-bottom: 20px;">Welcome to Mobile Plan Advisor! 🎉</h2>
                
                <p>Hello {name}!</p>
                
                <p>Thank you for joining our platform. You can now:</p>
                
                <ul style="padding-left: 20px;">
                    <li>Compare mobile plans from different providers</li>
                    <li>Get AI-powered plan recommendations</li>
                    <li>Manage your profile and preferences</li>
                    <li>Track your usage and savings</li>
                </ul>
                
                <div style="text-align: center; margin: 30px 0;">
                    <a href="#" style="background: #007bff; color: white; padding: 12px 24px; text-decoration: none; border-radius: 4px; display: inline-block;">
                        Get Started
                    </a>
                </div>
                
                <hr style="margin: 30px 0; border: none; border-top: 1px solid #ddd;">
                
                <p style="color: #666; font-size: 14px;">
                    Best regards,<br>
                    The Mobile Plan Advisor Team
                </p>
            </div>
        </div>
    </body>
    </html>
    """
