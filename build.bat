@echo off
echo ========================================
echo   Desktop Monkey Pet - Build Script
echo ========================================
echo.

echo [1/3] Installing dependencies...
pip install -r requirements.txt -q
if %errorlevel% neq 0 (
    echo Failed to install dependencies. Please check your internet connection.
    pause
    exit /b 1
)
echo Dependencies installed successfully.
echo.

echo [2/2] Building executable...
pyinstaller --onefile --windowed --noconsole ^
    --name "DesktopMonkeyPet" ^
    --add-data "assets;assets" ^
    --icon=icon.ico ^
    main.py

if %errorlevel% equ 0 (
    echo.
    echo ========================================
    echo   Build successful!
    echo   Output: dist\DesktopMonkeyPet.exe
    echo ========================================
) else (
    echo.
    echo Build failed. Please check error messages above.
)

echo.
pause
