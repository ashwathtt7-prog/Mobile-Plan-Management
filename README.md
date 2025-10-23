# Mobile Plan Management API

A comprehensive FastAPI-based backend for managing mobile plans, user authentication, and profiles with JWT-based security and comprehensive testing.

## 🚀 Features

- **User Authentication**: Registration, login, OTP verification
- **Profile Management**: User profiles, preferences, payment methods
- **Security**: JWT tokens, password hashing, rate limiting
- **Health Monitoring**: Comprehensive health checks and system status
- **API Documentation**: Auto-generated OpenAPI/Swagger documentation
- **Testing**: Complete test suite with pytest and coverage reporting
- **Rate Limiting**: Protection against abuse with configurable limits
- **Logging**: Comprehensive request/response logging

## 📋 Prerequisites

- Python 3.8 or higher
- PostgreSQL database (or SQLite for development)
- Virtual environment (recommended)
- Redis (optional, for caching)
- Google Gemini API key (for AI features)

## 🛠️ Installation

### 1. Clone the repository

```bash
git clone <repository-url>
cd mobile-plan-management
```

### 2. Create a virtual environment

```bash
python -m venv venv

# On Windows
venv\Scripts\activate

# On macOS/Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Environment Configuration

Copy the example environment file and configure your settings:

```bash
cp .env.example .env
```

Edit `.env` file with your configuration:

```env
# Database Configuration
DATABASE_URL=postgresql://username:password@localhost:5432/mobile_plan_db

# JWT Configuration
SECRET_KEY=your-super-secret-key-here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# External APIs
GEMINI_API_KEY=your-google-gemini-api-key

# Environment
ENVIRONMENT=development
```

### 5. Database Setup

#### Option A: Using Alembic (Recommended for production)

```bash
# Initialize Alembic (if not already done)
alembic init alembic

# Create initial migration
alembic revision --autogenerate -m "Initial migration"

# Apply migrations
alembic upgrade head
```

#### Option B: Direct table creation (Development only)

```bash
# The application will automatically create tables on startup in development mode
python main.py
```

## 🚀 Running the Application

### Development Mode

```bash
# Run with uvicorn directly
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Or run the main.py file
python main.py
```

### Production Mode

```bash
# Set environment to production
export ENVIRONMENT=production

# Run with gunicorn (install with: pip install gunicorn)
gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

## 📚 API Documentation

Once the application is running, you can access:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/openapi.json

## 🏗️ Project Structure

```
project/
├── app/
│   ├── __init__.py
│   ├── models/
│   │   ├── __init__.py
│   │   └── user.py              # SQLAlchemy models
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── user.py              # Pydantic schemas
│   ├── routers/
│   │   ├── __init__.py
│   │   └── health.py            # API route handlers
│   ├── services/
│   │   ├── __init__.py
│   │   └── user_service.py      # Business logic
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── exceptions.py        # Custom exceptions
│   │   ├── logging.py           # Logging configuration
│   │   └── exception_handlers.py # Global exception handlers
│   └── tests/
│       ├── __init__.py
│       ├── conftest.py          # Test configuration
│       └── test_health.py       # Test modules
├── alembic/                     # Database migrations
├── logs/                        # Application logs
├── main.py                      # Application entry point
├── config.py                    # Configuration management
├── database.py                  # Database setup
├── requirements.txt             # Python dependencies
├── alembic.ini                 # Alembic configuration
├── .env.example                # Environment variables template
└── README.md                   # This file
```

## 🧪 Testing

Run the test suite:

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app

# Run specific test file
pytest app/tests/test_health.py

# Run with verbose output
pytest -v

# Run tests in parallel
pytest -n auto
```

## 📊 Health Checks

The application provides several health check endpoints:

- `GET /health/` - Basic health status
- `GET /health/detailed` - Detailed system and dependency status
- `GET /health/ready` - Readiness probe for container orchestration
- `GET /health/live` - Liveness probe for container orchestration

## 🔒 Security Features

- **Password Hashing**: Bcrypt for secure password storage
- **JWT Authentication**: Stateless authentication with configurable expiration
- **Input Validation**: Pydantic models for request/response validation
- **SQL Injection Protection**: SQLAlchemy ORM with parameterized queries
- **CORS Configuration**: Configurable cross-origin resource sharing
- **Rate Limiting**: Can be added with slowapi or similar middleware

## 📝 Logging

The application uses structured logging with:

- **Console Output**: For development and debugging
- **File Rotation**: Automatic log file rotation (10MB max, 5 backups)
- **Different Levels**: DEBUG, INFO, WARNING, ERROR, CRITICAL
- **Request Tracking**: Unique request IDs for tracing

Log files are stored in the `logs/` directory.

## 🐳 Docker Support (Optional)

Create a `Dockerfile`:

```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

Create a `docker-compose.yml`:

```yaml
version: '3.8'

services:
  app:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://postgres:password@db:5432/mobile_plan_db
    depends_on:
      - db

  db:
    image: postgres:13
    environment:
      - POSTGRES_DB=mobile_plan_db
      - POSTGRES_USER=postgres
      - POSTGRES_PASSWORD=password
    volumes:
      - postgres_data:/var/lib/postgresql/data

volumes:
  postgres_data:
```

## 🔧 Configuration

All configuration is managed through environment variables and the `config.py` file using pydantic-settings:

### Required Environment Variables

- `DATABASE_URL`: PostgreSQL connection string
- `SECRET_KEY`: JWT signing key

### Optional Environment Variables

- `ALGORITHM`: JWT algorithm (default: HS256)
- `ACCESS_TOKEN_EXPIRE_MINUTES`: Token expiration time (default: 30)
- `GEMINI_API_KEY`: Google Gemini API key for AI features
- `ENVIRONMENT`: Application environment (development/staging/production)
- `LOG_LEVEL`: Logging level (DEBUG/INFO/WARNING/ERROR/CRITICAL)

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Add tests for your changes
5. Ensure all tests pass (`pytest`)
6. Commit your changes (`git commit -m 'Add amazing feature'`)
7. Push to the branch (`git push origin feature/amazing-feature`)
8. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For support and questions:

1. Check the [API documentation](http://localhost:8000/docs)
2. Review the test cases for usage examples
3. Check the logs in the `logs/` directory
4. Open an issue in the repository

## 🔄 Migration Guide

When updating the database schema:

1. Make changes to your models in `app/models/`
2. Create a new migration: `alembic revision --autogenerate -m "Description"`
3. Review the generated migration file
4. Apply the migration: `alembic upgrade head`

## 📈 Performance Tips

- Use database connection pooling (configured in `database.py`)
- Implement caching for frequently accessed data
- Use pagination for large datasets
- Monitor application metrics and logs
- Configure proper database indexes

## 🛡️ Production Deployment

For production deployment:

1. Set `ENVIRONMENT=production`
2. Use a production ASGI server like Gunicorn with Uvicorn workers
3. Configure proper database connection pooling
4. Set up reverse proxy (Nginx) for static files and SSL
5. Configure monitoring and alerting
6. Set up automated backups
7. Use proper secret management (not .env files)
