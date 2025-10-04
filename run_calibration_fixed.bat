@echo off
chcp 65001 >nul
echo ========================================
echo    双摄像头立体校准工具
echo ========================================
echo.
echo 请确保：
echo   ✓ 已打印 9×6 棋盘格（30mm格子）
echo   ✓ 双摄像头已连接并通电
echo.
echo 正在启动校准工具...
echo.

REM 设置TCL/TK环境变量
set TCL_LIBRARY=C:\Users\Retic\AppData\Local\Programs\Python\Python313\tcl\tcl8.6
set TK_LIBRARY=C:\Users\Retic\AppData\Local\Programs\Python\Python313\tcl\tk8.6

py stereo_calibration_tool.py

if %errorlevel% neq 0 (
    echo.
    echo 错误：启动失败
    echo 请检查Python是否正确安装
    pause
)
