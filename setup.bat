@echo off
echo ================================
echo X Reply Agent - Setup Script
echo ================================
echo.

echo [1/4] Installing Python dependencies...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)
echo.

echo [2/4] Installing Playwright browsers...
playwright install chromium
if %errorlevel% neq 0 (
    echo ERROR: Failed to install Playwright
    pause
    exit /b 1
)
echo.

echo [3/4] Creating data directory...
if not exist "data" mkdir data
echo.

echo [4/4] Checking configuration...
if not exist ".env" (
    echo WARNING: .env file not found!
    echo Please copy .env.example to .env and add your credentials.
    pause
) else (
    echo Configuration file found.
)
echo.

echo ================================
echo Setup Complete!
echo ================================
echo.
echo Next steps:
echo 1. Edit .env file with your Twitter credentials
echo 2. Run: python src/main.py
echo 3. Open Telegram and send /start to your bot
echo.
pause
