# User Authentication Models Documentation

This document provides comprehensive documentation for the user authentication models in the mobile plan management application.

## Overview

The user authentication system consists of four main models:

1. **User** - Core user authentication and profile information
2. **UserProfile** - Extended user information and preferences
3. **OTP** - One-time password functionality for verification
4. **PaymentMethod** - User payment method management

All models use UUID as primary keys for better security and scalability.

## Models

### 1. User Model (`app/models/user.py`)

The core user model for authentication and basic user information.

#### Fields

| Field | Type | Description | Constraints |
|-------|------|-------------|-------------|
| `id` | UUID | Unique user identifier | Primary key, auto-generated |
| `email` | String(255) | User's email address | Unique, not null, indexed |
| `mobile` | String(15) | User's mobile number | Unique, not null, indexed |
| `password_hash` | String(255) | Hashed password | Not null |
| `full_name` | String(255) | User's full name | Not null |
| `is_active` | Boolean | Account active status | Default: True |
| `is_verified` | Boolean | Account verification status | Default: False |
| `created_at` | DateTime(TZ) | Account creation time | Auto-generated |
| `updated_at` | DateTime(TZ) | Last update time | Auto-updated |
| `last_login` | DateTime(TZ) | Last login time | Nullable |

#### Relationships

- `profile` - One-to-one with UserProfile
- `payment_methods` - One-to-many with PaymentMethod
- `otps` - One-to-many with OTP

#### Methods

```python
# Password management
user.set_password(plain_password: str) -> None
user.verify_password(plain_password: str) -> bool

# Account management
user.activate() -> None
user.deactivate() -> None
user.verify_account() -> None
user.update_last_login() -> None

# Data conversion
user.to_dict() -> Dict[str, Any]

# Properties
user.is_profile_complete -> bool
```

#### Usage Example

```python
from app.models.user import User

# Create new user
user = User(
    email="user@example.com",
    mobile="+1234567890",
    full_name="John Doe"
)
user.set_password("SecurePassword123")

# Save to database
db.add(user)
db.commit()

# Verify password
if user.verify_password("SecurePassword123"):
    user.update_last_login()
    print("Login successful")
```

### 2. UserProfile Model (`app/models/user_profile.py`)

Extended user information including address and preferences.

#### Fields

| Field | Type | Description | Constraints |
|-------|------|-------------|-------------|
| `id` | UUID | Unique profile identifier | Primary key |
| `user_id` | UUID | Reference to User | Foreign key, unique, not null |
| `address` | Text | Full address | Nullable |
| `city` | String(100) | City name | Nullable |
| `state` | String(100) | State/province | Nullable |
| `pincode` | String(10) | Postal code | Nullable |
| `preferred_language` | String(50) | Language preference | Default: 'en' |
| `notification_preferences` | JSON | Notification settings | Default: all enabled |
| `created_at` | DateTime(TZ) | Creation time | Auto-generated |
| `updated_at` | DateTime(TZ) | Last update time | Auto-updated |

#### Relationships

- `user` - One-to-one with User

#### Methods

```python
# Address management
profile.update_address(address, city, state, pincode) -> None

# Preferences
profile.update_notification_preferences(preferences: Dict) -> None
profile.set_language(language_code: str) -> None

# Data conversion
profile.to_dict() -> Dict[str, Any]

# Properties
profile.is_address_complete -> bool
profile.full_address -> Optional[str]
```

#### Usage Example

```python
from app.models.user_profile import UserProfile

# Create profile for user
profile = UserProfile(
    user_id=user.id,
    address="123 Main Street",
    city="New York",
    state="NY",
    pincode="10001"
)

# Update notification preferences
profile.update_notification_preferences({
    "email": True,
    "sms": False,
    "push": True
})

db.add(profile)
db.commit()
```

### 3. OTP Model (`app/models/otp.py`)

One-time password functionality for various verification purposes.

#### OTP Types

```python
class OTPType(enum.Enum):
    REGISTRATION = "registration"
    LOGIN = "login"
    PASSWORD_RESET = "password_reset"
    EMAIL_VERIFICATION = "email_verification"
    MOBILE_VERIFICATION = "mobile_verification"
```

#### Fields

| Field | Type | Description | Constraints |
|-------|------|-------------|-------------|
| `id` | UUID | Unique OTP identifier | Primary key |
| `user_id` | UUID | Reference to User | Foreign key, nullable |
| `email_or_mobile` | String(255) | Contact for OTP delivery | Not null, indexed |
| `otp_code` | String(6) | 6-digit OTP code | Not null |
| `otp_type` | OTPType | Type of OTP | Not null |
| `is_used` | Boolean | Usage status | Default: False |
| `expires_at` | DateTime(TZ) | Expiration time | Not null |
| `created_at` | DateTime(TZ) | Creation time | Auto-generated |

#### Relationships

- `user` - Many-to-one with User

#### Methods

```python
# OTP verification
otp.verify(code: str) -> bool
otp.is_expired() -> bool
otp.mark_as_used() -> None

# OTP management
otp.regenerate_code(validity_minutes: int) -> str
OTP.create_otp(email_or_mobile, otp_type, user_id, validity_minutes) -> OTP

# Data conversion
otp.to_dict() -> Dict[str, Any]

# Properties
otp.time_remaining -> Optional[timedelta]
otp.time_remaining_seconds -> int
```

#### Usage Example

```python
from app.models.otp import OTP, OTPType

# Create OTP for registration
otp = OTP.create_otp(
    email_or_mobile="user@example.com",
    otp_type=OTPType.REGISTRATION,
    validity_minutes=10
)

db.add(otp)
db.commit()

# Verify OTP
if otp.verify("123456"):
    otp.mark_as_used()
    print("OTP verified successfully")
else:
    print("Invalid or expired OTP")
```

### 4. PaymentMethod Model (`app/models/payment_method.py`)

User payment method management with support for various payment types.

#### Payment Types

```python
class PaymentType(enum.Enum):
    CREDIT_CARD = "credit_card"
    DEBIT_CARD = "debit_card"
    UPI = "upi"
    WALLET = "wallet"
    NET_BANKING = "net_banking"
```

#### Fields

| Field | Type | Description | Constraints |
|-------|------|-------------|-------------|
| `id` | UUID | Unique payment method ID | Primary key |
| `user_id` | UUID | Reference to User | Foreign key, not null |
| `payment_type` | PaymentType | Type of payment method | Not null |
| `provider_name` | String(100) | Provider name | Not null |
| `last_four_digits` | String(4) | Last 4 digits (cards) | Nullable |
| `upi_id` | String(100) | UPI identifier | Nullable |
| `is_default` | Boolean | Default payment method | Default: False |
| `is_active` | Boolean | Active status | Default: True |
| `created_at` | DateTime(TZ) | Creation time | Auto-generated |
| `updated_at` | DateTime(TZ) | Last update time | Auto-updated |

#### Relationships

- `user` - Many-to-one with User

#### Methods

```python
# Status management
payment_method.set_as_default() -> None
payment_method.unset_as_default() -> None
payment_method.activate() -> None
payment_method.deactivate() -> None

# Validation
payment_method.validate_payment_method() -> bool

# Data conversion
payment_method.to_dict() -> Dict[str, Any]

# Properties
payment_method.display_name -> str
payment_method.is_card -> bool
```

#### Usage Example

```python
from app.models.payment_method import PaymentMethod, PaymentType

# Create credit card payment method
card = PaymentMethod(
    user_id=user.id,
    payment_type=PaymentType.CREDIT_CARD,
    provider_name="Visa",
    last_four_digits="1234"
)

# Create UPI payment method
upi = PaymentMethod(
    user_id=user.id,
    payment_type=PaymentType.UPI,
    provider_name="Google Pay",
    upi_id="user@googlepay"
)

# Set as default
card.set_as_default()

db.add_all([card, upi])
db.commit()
```

## Database Indexes

The models include comprehensive indexing for optimal query performance:

### User Indexes
- `idx_users_email` - Email lookups
- `idx_users_mobile` - Mobile number lookups
- `idx_users_active_verified` - Active and verified status filtering
- `idx_users_created_at` - Creation time ordering

### UserProfile Indexes
- `idx_user_profiles_user_id` - User relationship
- `idx_user_profiles_city_state` - Location-based queries
- `idx_user_profiles_pincode` - Pincode searches

### OTP Indexes
- `idx_otps_email_mobile_type_used` - OTP validation queries
- `idx_otps_user_id` - User's OTP history
- `idx_otps_expires_at` - Expiration cleanup
- `idx_otps_code_type` - OTP verification

### PaymentMethod Indexes
- `idx_payment_methods_user_id` - User's payment methods
- `idx_payment_methods_user_default` - Default payment method lookup
- `idx_payment_methods_user_active` - Active payment methods
- `idx_payment_methods_type` - Payment type filtering

## Migration

Use Alembic for database migrations:

```bash
# Create migration
alembic revision --autogenerate -m "Add user authentication models"

# Apply migration
alembic upgrade head

# Rollback if needed
alembic downgrade -1
```

## Security Considerations

1. **Password Hashing**: Uses bcrypt for secure password storage
2. **UUID Keys**: UUIDs prevent enumeration attacks
3. **Sensitive Data**: Payment card data is minimally stored (last 4 digits only)
4. **Cascade Deletes**: Proper cleanup when users are deleted
5. **Validation**: Input validation at model level

## Testing

Comprehensive test coverage is provided in `app/tests/test_user_models.py`:

```bash
# Run model tests
pytest app/tests/test_user_models.py -v

# Run with coverage
pytest app/tests/test_user_models.py --cov=app.models
```

## Best Practices

1. **Always hash passwords** using the `set_password()` method
2. **Validate OTPs** before marking as used
3. **Check payment method validity** before processing payments
4. **Use transactions** for multi-model operations
5. **Index foreign keys** for better JOIN performance
6. **Handle cascade deletes** carefully in production

## API Integration

These models integrate with the FastAPI application through:

- **Pydantic schemas** in `app/schemas/`
- **Service layer** in `app/services/`
- **API routes** in `app/routers/`

See the respective documentation for API endpoint details.
