@echo off
chcp 65001 >nul
echo ========================================
echo    摄像头IP扫描与配置工具
echo ========================================
echo.
echo 此工具将：
echo   1. 扫描局域网中的海康威视摄像头
echo   2. 自动更新所有脚本中的IP地址
echo.
echo 请确保：
echo   ✓ 两个摄像头都已通电
echo   ✓ 网络连接正常
echo.
pause
echo.
echo 正在扫描...
echo.

py scan_cameras.py

echo.
pause
