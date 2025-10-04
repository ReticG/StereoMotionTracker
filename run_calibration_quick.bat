@echo off
chcp 65001 >nul
echo ========================================
echo    快照模式立体校准工具
echo    (无实时视频延迟)
echo ========================================
echo.
echo 请确保：
echo   ✓ 已打印 8×5 内角点棋盘格（9×6格子，30mm）
echo   ✓ 双摄像头已连接并通电
echo   ✓ 摄像头IP: 169.254.96.47 和 169.254.110.175
echo.
echo 正在启动快照模式校准工具...
echo.

py calibrate_quick.py

if %errorlevel% neq 0 (
    echo.
    echo 错误：启动失败
    pause
)
