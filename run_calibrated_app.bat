@echo off
chcp 65001 >nul
echo ========================================
echo   StereoMotion Tracker v2.4.0
echo   校准集成版
echo ========================================
echo.
echo 正在启动应用...
echo.

py windows_app_calibrated.py

if %errorlevel% neq 0 (
    echo.
    echo 错误：启动失败
    pause
)
