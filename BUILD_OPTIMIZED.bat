@echo off
chcp 65001 >nul
cls
echo ========================================================================
echo  Building Dual-Camera Optimized Version
echo ========================================================================
echo.
echo This version includes:
echo   - Dual-camera stereo vision (high precision)
echo   - Resolution optimized to 640x360 (3x faster processing)
echo   - Skip-frame depth calculation (2x faster)
echo   - Optimized StereoBM parameters (2x faster)
echo   - Target: 10-20 FPS with ±5-10%% accuracy
echo.
echo ========================================================================
echo.

cd /d C:\Users\Retic\Project\StereoMotionTracker

echo Activating virtual environment...
call venv_windows\Scripts\activate.bat

if %errorlevel% neq 0 (
    echo.
    echo ERROR: Virtual environment not found!
    echo Please run FIX_AND_BUILD.bat first to setup environment.
    echo.
    pause
    exit /b 1
)

echo.
echo Cleaning old build files...
if exist "build" rmdir /s /q "build"
if exist "dist\StereoMotionTracker_Optimized" rmdir /s /q "dist\StereoMotionTracker_Optimized"

echo.
echo Running PyInstaller for Optimized Version...
echo This will take 5-15 minutes...
echo.
pyinstaller --clean --noconfirm windows_app_optimized.spec

echo.
if %errorlevel% equ 0 (
    echo ========================================================================
    echo  BUILD SUCCESS - DUAL-CAMERA OPTIMIZED VERSION!
    echo ========================================================================
    echo.
    if exist "dist\StereoMotionTracker_Optimized\StereoMotionTracker_Optimized.exe" (
        echo Executable location:
        echo   %CD%\dist\StereoMotionTracker_Optimized\StereoMotionTracker_Optimized.exe
        echo.

        echo File info:
        dir "dist\StereoMotionTracker_Optimized\StereoMotionTracker_Optimized.exe"
        echo.

        echo Opening folder in Explorer...
        explorer.exe "dist\StereoMotionTracker_Optimized"
        echo.

        echo ========================================================================
        echo Performance Improvements:
        echo   - 640x360 resolution (vs 1920x1080)
        echo   - Skip-frame depth calculation (every 2 frames)
        echo   - Optimized StereoBM parameters
        echo   - Expected FPS: 10-20 (vs original 2-5)
        echo   - Accuracy: ±5-10%% (vs single-camera ±20-30%%)
        echo ========================================================================
        echo.

        choice /C YN /M "Run the optimized version now"
        if %errorlevel% equ 1 (
            start "" "dist\StereoMotionTracker_Optimized\StereoMotionTracker_Optimized.exe"
        )
    ) else (
        echo ERROR: Executable not found!
        echo.
        echo Contents of dist folder:
        dir /s dist
    )
) else (
    echo ========================================================================
    echo  BUILD FAILED!
    echo ========================================================================
    echo.
    echo Error code: %errorlevel%
    echo.
    echo If you see package errors, run: FIX_AND_BUILD.bat
)

echo.
pause
