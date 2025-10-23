@echo off
REM Mobile Plan Management API - Windows Startup Script

echo 🚀 Starting Mobile Plan Management API...

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed. Please install Python 3.8 or higher.
    pause
    exit /b 1
)

echo [SUCCESS] Python detected

REM Check if virtual environment exists
if not exist "venv" (
    echo [INFO] Creating virtual environment...
    python -m venv venv
    echo [SUCCESS] Virtual environment created
)

REM Activate virtual environment
echo [INFO] Activating virtual environment...
call venv\Scripts\activate.bat
echo [SUCCESS] Virtual environment activated

REM Install dependencies
echo [INFO] Installing dependencies...
python -m pip install --upgrade pip
pip install -r requirements.txt
echo [SUCCESS] Dependencies installed

REM Check if .env file exists
if not exist ".env" (
    echo [WARNING] .env file not found. Creating from .env.example...
    copy .env.example .env
    echo [WARNING] Please edit .env file with your configuration before running the application.
)

REM Create logs directory
if not exist "logs" mkdir logs

REM Start the application
echo [INFO] Starting the application...
echo.
echo 🌟 Mobile Plan Management API
echo 📚 API Documentation: http://localhost:8000/docs
echo 🏥 Health Check: http://localhost:8000/health
echo 📖 ReDoc: http://localhost:8000/redoc
echo.
echo [SUCCESS] Application is starting...

REM Run the application
uvicorn main:app --reload --host 0.0.0.0 --port 8000

pause
