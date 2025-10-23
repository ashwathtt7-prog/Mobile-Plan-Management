#!/bin/bash

# Mobile Plan Management API - Startup Script

echo "🚀 Starting Mobile Plan Management API..."

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    print_error "Python 3 is not installed. Please install Python 3.8 or higher."
    exit 1
fi

# Check Python version
python_version=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
required_version="3.8"

if [ "$(printf '%s\n' "$required_version" "$python_version" | sort -V | head -n1)" != "$required_version" ]; then
    print_error "Python $python_version is installed, but Python $required_version or higher is required."
    exit 1
fi

print_success "Python $python_version detected"

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    print_status "Creating virtual environment..."
    python3 -m venv venv
    print_success "Virtual environment created"
fi

# Activate virtual environment
print_status "Activating virtual environment..."
source venv/bin/activate
print_success "Virtual environment activated"

# Install dependencies
print_status "Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt
print_success "Dependencies installed"

# Check if .env file exists
if [ ! -f ".env" ]; then
    print_warning ".env file not found. Creating from .env.example..."
    cp .env.example .env
    print_warning "Please edit .env file with your configuration before running the application."
fi

# Create logs directory
mkdir -p logs

# Database setup
print_status "Checking database connection..."
if python3 -c "
from config import settings
from database import test_database_connection
import asyncio
result = asyncio.run(test_database_connection())
exit(0 if result else 1)
" 2>/dev/null; then
    print_success "Database connection successful"
else
    print_warning "Database connection failed. Please check your DATABASE_URL in .env file."
    print_warning "The application will still start but may not function properly."
fi

# Run database migrations (if Alembic is set up)
if [ -d "alembic" ] && [ -f "alembic.ini" ]; then
    print_status "Running database migrations..."
    alembic upgrade head
    print_success "Database migrations completed"
fi

# Start the application
print_status "Starting the application..."
echo ""
echo "🌟 Mobile Plan Management API"
echo "📚 API Documentation: http://localhost:8000/docs"
echo "🏥 Health Check: http://localhost:8000/health"
echo "📖 ReDoc: http://localhost:8000/redoc"
echo ""
print_success "Application is starting..."

# Run the application
uvicorn main:app --reload --host 0.0.0.0 --port 8000
