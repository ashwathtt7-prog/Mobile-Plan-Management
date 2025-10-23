"""Initial SQLite tables

Revision ID: 001_initial_sqlite_tables
Revises: 
Create Date: 2025-10-23 06:20:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '001_initial_sqlite_tables'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create all tables for SQLite database."""
    
    # Create users table
    op.create_table(
        'users',
        sa.Column('id', sa.String(36), nullable=False),  # UUID as string for SQLite
        sa.Column('email', sa.String(255), nullable=False),
        sa.Column('mobile', sa.String(15), nullable=False),
        sa.Column('password_hash', sa.String(255), nullable=False),
        sa.Column('full_name', sa.String(255), nullable=False),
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
    op.create_index('ix_users_email', 'users', ['email'], unique=True)
    op.create_index('ix_users_mobile', 'users', ['mobile'], unique=True)
    op.create_index('idx_users_active_verified', 'users', ['is_active', 'is_verified'])
    op.create_index('idx_users_created_at', 'users', ['created_at'])
    
    # Create user_profiles table
    op.create_table(
        'user_profiles',
        sa.Column('id', sa.String(36), nullable=False),  # UUID as string for SQLite
        sa.Column('user_id', sa.String(36), nullable=False),
        sa.Column('address', sa.Text(), nullable=True),
        sa.Column('city', sa.String(100), nullable=True),
        sa.Column('state', sa.String(100), nullable=True),
        sa.Column('pincode', sa.String(10), nullable=True),
        sa.Column('preferred_language', sa.String(50), nullable=False, default='en'),
        sa.Column('notification_preferences', sa.Text(), nullable=False),  # JSON as TEXT for SQLite
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    )
    
    # Create indexes for user_profiles table
    op.create_index('idx_user_profiles_user_id', 'user_profiles', ['user_id'])
    op.create_index('idx_user_profiles_city_state', 'user_profiles', ['city', 'state'])
    op.create_index('idx_user_profiles_pincode', 'user_profiles', ['pincode'])
    
    # Create otps table
    op.create_table(
        'otps',
        sa.Column('id', sa.String(36), nullable=False),  # UUID as string for SQLite
        sa.Column('user_id', sa.String(36), nullable=True),
        sa.Column('email_or_mobile', sa.String(255), nullable=False),
        sa.Column('otp_code', sa.String(6), nullable=False),
        sa.Column('otp_type', sa.String(50), nullable=False),  # Enum as string for SQLite
        sa.Column('is_used', sa.Boolean(), nullable=False, default=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    )
    
    # Create indexes for otps table
    op.create_index('idx_otps_email_mobile_type_used', 'otps', ['email_or_mobile', 'otp_type', 'is_used'])
    op.create_index('idx_otps_user_id', 'otps', ['user_id'])
    op.create_index('idx_otps_expires_at', 'otps', ['expires_at'])
    op.create_index('idx_otps_created_at', 'otps', ['created_at'])
    op.create_index('idx_otps_code_type', 'otps', ['otp_code', 'otp_type'])
    
    # Create payment_methods table
    op.create_table(
        'payment_methods',
        sa.Column('id', sa.String(36), nullable=False),  # UUID as string for SQLite
        sa.Column('user_id', sa.String(36), nullable=False),
        sa.Column('payment_type', sa.String(50), nullable=False),  # Enum as string for SQLite
        sa.Column('provider_name', sa.String(100), nullable=False),
        sa.Column('last_four_digits', sa.String(4), nullable=True),
        sa.Column('upi_id', sa.String(100), nullable=True),
        sa.Column('is_default', sa.Boolean(), nullable=False, default=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, default=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    )
    
    # Create indexes for payment_methods table
    op.create_index('idx_payment_methods_user_id', 'payment_methods', ['user_id'])
    op.create_index('idx_payment_methods_user_default', 'payment_methods', ['user_id', 'is_default'])
    op.create_index('idx_payment_methods_user_active', 'payment_methods', ['user_id', 'is_active'])
    op.create_index('idx_payment_methods_type', 'payment_methods', ['payment_type'])


def downgrade() -> None:
    """Drop all tables."""
    op.drop_table('payment_methods')
    op.drop_table('otps')
    op.drop_table('user_profiles')
    op.drop_table('users')
