@echo off
echo ================================
echo X Reply Agent - Starting...
echo ================================
echo.

if not exist ".env" (
    echo ERROR: .env file not found!
    echo Please run setup.bat first.
    pause
    exit /b 1
)

if not exist "data" mkdir data

echo Starting bot...
echo Press Ctrl+C to stop
echo.

python src/main.py

pause
