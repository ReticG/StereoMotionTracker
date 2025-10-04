#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
依赖检查脚本
检查校准工具所需的所有Python库
"""

import sys

def check_dependency(module_name, package_name=None):
    """检查单个依赖"""
    if package_name is None:
        package_name = module_name

    try:
        __import__(module_name)
        print(f"✅ {package_name:20s} - 已安装")
        return True
    except ImportError:
        print(f"❌ {package_name:20s} - 未安装")
        return False

def main():
    print("="*60)
    print("        立体校准工具 - 依赖检查")
    print("="*60)
    print()

    # 必需的依赖
    required = [
        ("cv2", "opencv-python"),
        ("numpy", "numpy"),
        ("tkinter", "tkinter (Python内置)"),
        ("PIL", "Pillow"),
        ("pickle", "pickle (Python内置)"),
    ]

    # 可选的依赖（用于对齐检查）
    optional = [
        ("skimage", "scikit-image"),
    ]

    print("检查必需依赖：")
    print("-"*60)

    all_ok = True
    for module, package in required:
        if not check_dependency(module, package):
            all_ok = False

    print()
    print("检查可选依赖（用于立体对齐检查工具）：")
    print("-"*60)

    for module, package in optional:
        check_dependency(module, package)

    print()
    print("="*60)

    if all_ok:
        print("✅ 所有必需依赖已安装！")
        print()
        print("可以开始使用校准工具：")
        print("  python stereo_calibration_tool.py")
        print()
        print("或使用便捷脚本：")
        print("  run_calibration.bat")
    else:
        print("❌ 部分依赖未安装！")
        print()
        print("请安装缺失的依赖：")
        print("  pip install opencv-python numpy Pillow")
        print()
        print("如果 tkinter 缺失，请安装 Python 时选择完整安装")

    print("="*60)
    print()

    # 检查OpenCV版本
    try:
        import cv2
        print(f"OpenCV 版本: {cv2.__version__}")

        # 检查是否支持立体校准
        if hasattr(cv2, 'stereoCalibrate'):
            print("✅ OpenCV 支持立体校准")
        else:
            print("⚠️  OpenCV 可能不支持立体校准，请更新到最新版本")

        # 检查StereoBM
        if hasattr(cv2, 'StereoBM_create'):
            print("✅ OpenCV 支持 StereoBM")
        else:
            print("⚠️  OpenCV 可能不支持 StereoBM")

    except ImportError:
        pass

    print()

if __name__ == '__main__':
    main()
    input("按回车键退出...")
