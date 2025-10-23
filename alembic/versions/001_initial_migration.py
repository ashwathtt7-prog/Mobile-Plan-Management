"""Initial migration: users, profiles, otp, payment_methods

Revision ID: 001_initial_migration
Revises: 
Create Date: 2025-10-23 13:33:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import sqlite

# revision identifiers, used by Alembic.
revision: str = '001_initial_migration'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create initial database schema."""
    # Create users table
    op.create_table('users',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('mobile', sa.String(length=20), nullable=False),
        sa.Column('full_name', sa.String(length=255), nullable=False),
        sa.Column('password_hash', sa.String(length=255), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, default=True),
        sa.Column('is_verified', sa.Boolean(), nullable=False, default=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('last_login', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('email'),
        sa.UniqueConstraint('mobile')
    )
    
    # Create indexes for users table
    op.create_index('idx_users_email', 'users', ['email'], unique=False)
    op.create_index('idx_users_mobile', 'users', ['mobile'], unique=False)
    op.create_index('idx_users_active_verified', 'users', ['is_active', 'is_verified'], unique=False)
    op.create_index('idx_users_created_at', 'users', ['created_at'], unique=False)

    # Create user_profiles table
    op.create_table('user_profiles',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('user_id', sa.UUID(), nullable=False),
        sa.Column('date_of_birth', sa.Date(), nullable=True),
        sa.Column('gender', sa.String(length=10), nullable=True),
        sa.Column('address_line1', sa.String(length=255), nullable=True),
        sa.Column('address_line2', sa.String(length=255), nullable=True),
        sa.Column('city', sa.String(length=100), nullable=True),
        sa.Column('state', sa.String(length=100), nullable=True),
        sa.Column('postal_code', sa.String(length=10), nullable=True),
        sa.Column('country', sa.String(length=100), nullable=False, default='India'),
        sa.Column('preferred_language', sa.String(length=10), nullable=False, default='en'),
        sa.Column('notification_preferences', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.UniqueConstraint('user_id')
    )
    
    # Create indexes for user_profiles table
    op.create_index('idx_user_profiles_user_id', 'user_profiles', ['user_id'], unique=False)
    op.create_index('idx_user_profiles_city_state', 'user_profiles', ['city', 'state'], unique=False)
    op.create_index('idx_user_profiles_postal_code', 'user_profiles', ['postal_code'], unique=False)

    # Create payment_methods table
    op.create_table('payment_methods',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('user_id', sa.UUID(), nullable=False),
        sa.Column('method_type', sa.String(length=20), nullable=False),
        sa.Column('provider', sa.String(length=50), nullable=False),
        sa.Column('account_identifier', sa.String(length=255), nullable=False),
        sa.Column('is_default', sa.Boolean(), nullable=False, default=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, default=True),
        sa.Column('metadata', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE')
    )
    
    # Create indexes for payment_methods table
    op.create_index('idx_payment_methods_user_id', 'payment_methods', ['user_id'], unique=False)
    op.create_index('idx_payment_methods_user_default', 'payment_methods', ['user_id', 'is_default'], unique=False)
    op.create_index('idx_payment_methods_type_provider', 'payment_methods', ['method_type', 'provider'], unique=False)

    # Create otps table
    op.create_table('otps',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('user_id', sa.UUID(), nullable=True),
        sa.Column('email_or_mobile', sa.String(length=255), nullable=False),
        sa.Column('otp_code', sa.String(length=255), nullable=False),
        sa.Column('otp_type', sa.String(length=20), nullable=False),
        sa.Column('is_used', sa.Boolean(), nullable=False, default=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE')
    )
    
    # Create indexes for otps table
    op.create_index('idx_otps_user_id', 'otps', ['user_id'], unique=False)
    op.create_index('idx_otps_email_mobile_type', 'otps', ['email_or_mobile', 'otp_type'], unique=False)
    op.create_index('idx_otps_expires_at', 'otps', ['expires_at'], unique=False)
    op.create_index('idx_otps_created_at', 'otps', ['created_at'], unique=False)


def downgrade() -> None:
    """Drop all tables."""
    op.drop_table('otps')
    op.drop_table('payment_methods')
    op.drop_table('user_profiles')
    op.drop_table('users')
