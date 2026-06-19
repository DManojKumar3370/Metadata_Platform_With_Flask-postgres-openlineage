@echo off
REM Setup script for Metadata Platform (Windows)
REM This script initializes the development environment and starts all services

setlocal enabledelayedexpansion

echo ================================
echo Metadata Platform Setup
echo ================================
echo.

REM Check if Docker is installed
docker --version >nul 2>&1
if !errorlevel! neq 0 (
    echo Error: Docker is not installed
    exit /b 1
)

docker-compose --version >nul 2>&1
if !errorlevel! neq 0 (
    echo Error: Docker Compose is not installed
    exit /b 1
)

echo [OK] Docker and Docker Compose found
echo.

REM Create necessary directories
echo Creating directories...
if not exist data mkdir data
if not exist logs mkdir logs
echo [OK] Directories created
echo.

REM Check if .env exists
if not exist .env (
    echo Creating .env from .env.example...
    copy .env.example .env
    echo [OK] .env file created
)
echo.

REM Build Docker images
echo Building Docker images...
docker-compose build --no-cache
echo [OK] Docker images built
echo.

REM Start services
echo Starting services...
docker-compose up -d db
echo Waiting for database to be ready...
timeout /t 10 /nobreak

docker-compose up -d api
echo Waiting for API to be ready...
timeout /t 5 /nobreak

echo [OK] Services started
echo.

REM Run health check
echo Running health checks...
setlocal enabledelayedexpansion
for /l %%i in (1,1,5) do (
    curl -f http://localhost:5000/health >nul 2>&1
    if !errorlevel! equ 0 (
        echo [OK] API is healthy
        goto :done
    )
    echo Attempt %%i/5: Waiting for API...
    timeout /t 2 /nobreak
)
:done

echo.
echo ================================
echo Setup Complete!
echo ================================
echo.
echo Services running:
echo   - Database: localhost:5432
echo   - API: http://localhost:5000
echo.
echo Next steps:
echo   1. Run the pipeline: docker-compose run --rm pipeline python run_pipeline.py
echo   2. Validate the system: python tests/validate_api.py
echo   3. View logs: docker-compose logs -f api
echo   4. Stop services: docker-compose down
echo.
