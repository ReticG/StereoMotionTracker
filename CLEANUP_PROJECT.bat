@echo off
chcp 65001 >nul
echo ========================================
echo    项目文件清理
echo ========================================
echo.
echo 将要删除以下无用文件：
echo.
echo [过时的主程序]
echo   - windows_app.py (已被v2.3.3和v2.4.0取代)
echo   - windows_app.spec
echo.
echo [过时的说明文档]
echo   - v2.2修复说明.txt
echo   - v2.2更新说明.txt
echo   - 双摄像头优化版说明.txt
echo   - 快速测试指南.txt
echo   - 最终更新说明.txt
echo   - 测试v2.2改进.txt
echo   - 海上船只检测校准指南.txt
echo   - 版本对比说明.txt
echo   - 立即开始使用.txt
echo   - 距离测量修复说明.txt
echo   - 运行说明.txt
echo.
echo [过时的批处理文件]
echo   - 启动优化版.bat
echo   - CLEANUP_FINAL.bat
echo   - FIX_AND_BUILD.bat
echo.
echo [重复的配置文件]
echo   - requirements_py313.txt
echo.
echo ========================================
pause
echo.
echo 开始清理...
echo.

REM 删除过时的主程序
if exist windows_app.py (
    del windows_app.py
    echo ✓ 删除 windows_app.py
)
if exist windows_app.spec (
    del windows_app.spec
    echo ✓ 删除 windows_app.spec
)

REM 删除过时的说明文档
if exist v2.2修复说明.txt (
    del v2.2修复说明.txt
    echo ✓ 删除 v2.2修复说明.txt
)
if exist v2.2更新说明.txt (
    del v2.2更新说明.txt
    echo ✓ 删除 v2.2更新说明.txt
)
if exist 双摄像头优化版说明.txt (
    del 双摄像头优化版说明.txt
    echo ✓ 删除 双摄像头优化版说明.txt
)
if exist 快速测试指南.txt (
    del 快速测试指南.txt
    echo ✓ 删除 快速测试指南.txt
)
if exist 最终更新说明.txt (
    del 最终更新说明.txt
    echo ✓ 删除 最终更新说明.txt
)
if exist 测试v2.2改进.txt (
    del 测试v2.2改进.txt
    echo ✓ 删除 测试v2.2改进.txt
)
if exist 海上船只检测校准指南.txt (
    del 海上船只检测校准指南.txt
    echo ✓ 删除 海上船只检测校准指南.txt
)
if exist 版本对比说明.txt (
    del 版本对比说明.txt
    echo ✓ 删除 版本对比说明.txt
)
if exist 立即开始使用.txt (
    del 立即开始使用.txt
    echo ✓ 删除 立即开始使用.txt
)
if exist 距离测量修复说明.txt (
    del 距离测量修复说明.txt
    echo ✓ 删除 距离测量修复说明.txt
)
if exist 运行说明.txt (
    del 运行说明.txt
    echo ✓ 删除 运行说明.txt
)

REM 删除过时的批处理文件
if exist 启动优化版.bat (
    del 启动优化版.bat
    echo ✓ 删除 启动优化版.bat
)
if exist CLEANUP_FINAL.bat (
    del CLEANUP_FINAL.bat
    echo ✓ 删除 CLEANUP_FINAL.bat
)
if exist FIX_AND_BUILD.bat (
    del FIX_AND_BUILD.bat
    echo ✓ 删除 FIX_AND_BUILD.bat
)

REM 删除重复的配置文件
if exist requirements_py313.txt (
    del requirements_py313.txt
    echo ✓ 删除 requirements_py313.txt
)

echo.
echo ========================================
echo 清理完成！
echo ========================================
echo.
echo 保留的重要文件：
echo.
echo [核心程序]
echo   ✓ windows_app_optimized.py (v2.3.3 - 未校准版)
echo   ✓ windows_app_calibrated.py (v2.4.0 - 校准集成版)
echo.
echo [校准工具]
echo   ✓ stereo_calibration_tool.py
echo   ✓ stereo_alignment_checker.py
echo   ✓ generate_chessboard.py
echo   ✓ calibrate_focal_length.py
echo   ✓ check_dependencies.py
echo.
echo [启动脚本]
echo   ✓ run_calibration.bat (启动校准工具)
echo   ✓ run_calibrated_app.bat (启动新版程序)
echo   ✓ BUILD_OPTIMIZED.bat (打包程序)
echo.
echo [文档]
echo   ✓ START_HERE.txt (快速入门)
echo   ✓ CALIBRATION_GUIDE.txt (校准指南)
echo   ✓ README.md
echo   ✓ README_CALIBRATION.md
echo.
echo ========================================
pause
