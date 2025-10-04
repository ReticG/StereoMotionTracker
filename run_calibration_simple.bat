@echo off
chcp 65001 >nul
echo ========================================
echo    立体校准工具 - 简化版
echo ========================================
echo.
echo 请确保：
echo   ✓ 已打印 9×6 棋盘格（30mm格子）
echo   ✓ 双摄像头已连接并通电
echo   ✓ 摄像头IP: 169.254.96.47 和 169.254.110.175
echo.
echo 正在启动校准工具...
echo.

py calibrate_stereo_simple.py

if %errorlevel% neq 0 (
    echo.
    echo 错误：启动失败
    pause
)
