@echo off
echo ========================================
echo  Report Processor Web Application
echo ========================================
echo.

echo [1/4] Checking Python installation...
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8+ from https://www.python.org/
    pause
    exit /b 1
)
echo Python found!

echo.
echo [2/4] Checking Node.js installation...
node --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Node.js is not installed or not in PATH
    echo Please install Node.js 16+ from https://nodejs.org/
    pause
    exit /b 1
)
echo Node.js found!

echo.
echo [3/4] Installing backend dependencies...
cd backend
if not exist "uploads" mkdir uploads
if not exist "outputs" mkdir outputs
python -m pip install -r requirements.txt --quiet
if errorlevel 1 (
    echo ERROR: Failed to install backend dependencies
    pause
    exit /b 1
)
echo Backend dependencies installed!

echo.
echo [4/4] Installing frontend dependencies...
cd ..\frontend
if not exist "node_modules" (
    echo Installing npm packages (this may take a few minutes)...
    call npm install
    if errorlevel 1 (
        echo ERROR: Failed to install frontend dependencies
        pause
        exit /b 1
    )
) else (
    echo Frontend dependencies already installed!
)

echo.
echo ========================================
echo  Starting Application...
echo ========================================
echo.
echo Backend will run on: http://localhost:5000
echo Frontend will run on: http://localhost:3000
echo.
echo Press Ctrl+C to stop the servers
echo.

cd ..

:: Start backend in new window
start "Report Processor - Backend" cmd /k "cd backend && python app.py"

:: Wait a bit for backend to start
timeout /t 3 /nobreak >nul

:: Start frontend in new window
start "Report Processor - Frontend" cmd /k "cd frontend && npm run dev"

:: Wait a bit for frontend to start
timeout /t 5 /nobreak >nul

:: Open browser
echo Opening browser...
start http://localhost:3000

echo.
echo ========================================
echo  Application Started Successfully!
echo ========================================
echo.
echo Two terminal windows have been opened:
echo   1. Backend Server (Flask)
echo   2. Frontend Server (Vite)
echo.
echo Your browser should open automatically.
echo If not, navigate to: http://localhost:3000
echo.
echo To stop the application, close both terminal windows.
echo.
pause

