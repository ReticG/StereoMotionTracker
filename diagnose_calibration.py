#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
校准诊断工具 - 分析每对图像的质量
"""

import cv2
import numpy as np
import pickle
import sys
import io

# 设置stdout为UTF-8编码
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

def diagnose_calibration(calibration_file='stereo_calibration.pkl'):
    """诊断校准文件质量"""

    print("="*60)
    print("  校准质量诊断工具")
    print("="*60)

    try:
        with open(calibration_file, 'rb') as f:
            calib = pickle.load(f)
    except:
        print(f"❌ 无法打开文件: {calibration_file}")
        return

    print("\n📊 校准参数：")
    print(f"  重投影误差: {calib['reprojection_error']:.4f} 像素")
    print(f"  基线距离: {calib['baseline']:.2f} mm (预期: 850mm)")
    print(f"  焦距: {calib['focal_length']:.2f} 像素 (预期: 200-300)")
    print(f"  图像尺寸: {calib['image_size']}")

    # 检查内参矩阵
    K_left = calib['K_left']
    K_right = calib['K_right']

    fx_left = K_left[0, 0]
    fy_left = K_left[1, 1]
    cx_left = K_left[0, 2]
    cy_left = K_left[1, 2]

    fx_right = K_right[0, 0]
    fy_right = K_right[1, 1]
    cx_right = K_right[0, 2]
    cy_right = K_right[1, 2]

    print("\n📷 左摄像头内参：")
    print(f"  fx: {fx_left:.2f}, fy: {fy_left:.2f}")
    print(f"  cx: {cx_left:.2f}, cy: {cy_left:.2f}")
    print(f"  畸变系数: {calib['dist_left'].ravel()}")

    print("\n📷 右摄像头内参：")
    print(f"  fx: {fx_right:.2f}, fy: {fy_right:.2f}")
    print(f"  cx: {cx_right:.2f}, cy: {cy_right:.2f}")
    print(f"  畸变系数: {calib['dist_right'].ravel()}")

    # 分析问题
    print("\n" + "="*60)
    print("🔍 问题诊断：")
    print("="*60)

    issues = []

    if calib['reprojection_error'] > 1.5:
        issues.append("❌ 重投影误差过高 (>1.5像素)")
    elif calib['reprojection_error'] > 1.0:
        issues.append("⚠️  重投影误差偏高 (>1.0像素)")

    if calib['focal_length'] > 1000:
        issues.append("❌ 焦距异常过大 (>1000像素) - 可能是棋盘格尺寸错误或距离测量错误")
    elif calib['focal_length'] < 100:
        issues.append("❌ 焦距异常过小 (<100像素)")

    baseline_error = abs(calib['baseline'] - 850) / 850 * 100
    if baseline_error > 30:
        issues.append(f"❌ 基线偏差过大 ({baseline_error:.1f}%)")
    elif baseline_error > 15:
        issues.append(f"⚠️  基线偏差较大 ({baseline_error:.1f}%)")

    if abs(fx_left - fy_left) / fx_left > 0.05:
        issues.append("⚠️  左摄像头fx与fy差异较大 - 可能是棋盘格倾斜或形变")

    if abs(fx_right - fy_right) / fx_right > 0.05:
        issues.append("⚠️  右摄像头fx与fy差异较大 - 可能是棋盘格倾斜或形变")

    if abs(fx_left - fx_right) / fx_left > 0.1:
        issues.append("⚠️  左右摄像头焦距差异较大 - 可能是不同步或配置不一致")

    if issues:
        for issue in issues:
            print(f"\n{issue}")
    else:
        print("\n✅ 未发现明显问题")

    # 建议
    print("\n" + "="*60)
    print("💡 改进建议：")
    print("="*60)

    if calib['focal_length'] > 1000:
        print("\n1. 焦距异常可能原因：")
        print("   - 棋盘格实际尺寸与设置不符")
        print("   - 距离测量不准确")
        print("   - 摄像头分辨率设置错误")
        print("\n   建议：")
        print("   ✓ 重新测量棋盘格格子尺寸")
        print("   ✓ 用卷尺精确测量拍摄距离")
        print("   ✓ 检查摄像头是否以1080p采集")

    if calib['reprojection_error'] > 1.0:
        print("\n2. 重投影误差过高可能原因：")
        print("   - 采集时棋盘格在移动/抖动")
        print("   - 远距离画面模糊")
        print("   - 左右摄像头不同步")
        print("   - 光照不均匀或反光")
        print("\n   建议：")
        print("   ✓ 每次采集前完全静止10-15秒")
        print("   ✓ 减少远距离采集（最远2-2.5米）")
        print("   ✓ 改善光照条件")
        print("   ✓ 增加采集图像数量（20-30对）")

    if baseline_error > 15:
        print("\n3. 基线偏差较大可能原因：")
        print("   - 棋盘格尺寸测量错误")
        print("   - 距离测量不准确")
        print("   - 左右摄像头对调")
        print("\n   建议：")
        print("   ✓ 确认棋盘格每格精确为30mm")
        print("   ✓ 用卷尺精确测量拍摄距离")
        print("   ✓ 确认左右摄像头IP正确")

    print("\n" + "="*60)

    # 质量评分
    score = 100
    if calib['reprojection_error'] > 5.0:
        score -= 50
    elif calib['reprojection_error'] > 2.0:
        score -= 30
    elif calib['reprojection_error'] > 1.0:
        score -= 15

    if baseline_error > 30:
        score -= 30
    elif baseline_error > 15:
        score -= 15

    if calib['focal_length'] > 1000 or calib['focal_length'] < 100:
        score -= 40

    print(f"\n📈 综合质量评分: {max(0, score)}/100")

    if score >= 80:
        print("   等级: ⭐⭐⭐ 优秀")
    elif score >= 60:
        print("   等级: ⭐⭐ 良好")
    elif score >= 40:
        print("   等级: ⭐ 可用")
    else:
        print("   等级: ❌ 不合格 - 建议重新校准")

    print("\n" + "="*60)

if __name__ == '__main__':
    diagnose_calibration('stereo_calibration.pkl')
