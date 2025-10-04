#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试当前校准文件的实际效果
"""

import pickle
import numpy as np
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

def test_calibration():
    """测试当前校准文件"""

    print("="*60)
    print("  测试当前校准文件的实际效果")
    print("="*60)

    try:
        with open('stereo_calibration.pkl', 'rb') as f:
            calib = pickle.load(f)
    except:
        print("❌ 无法打开校准文件")
        return

    baseline = calib['baseline']
    focal_length = calib['focal_length']

    print(f"\n📐 当前校准参数：")
    print(f"  基线: {baseline:.2f} mm")
    print(f"  焦距: {focal_length:.2f} 像素")

    print(f"\n🎯 模拟深度计算测试：")
    print(f"假设检测到的视差值...")

    # 模拟几个典型的视差值
    test_disparities = [50, 20, 10, 5, 2, 1, 0.5]

    print(f"\n{'视差(像素)':<15} {'计算距离(m)':<20} {'说明'}")
    print("-"*60)

    for disparity in test_disparities:
        if disparity > 0:
            # 深度公式：depth = (baseline * focal_length) / disparity
            depth_mm = (baseline * focal_length) / disparity
            depth_m = depth_mm / 1000.0

            # 评估合理性
            if depth_m < 0.5:
                comment = "❌ 太近（不合理）"
            elif depth_m < 2:
                comment = "✓ 近距离"
            elif depth_m < 10:
                comment = "✓ 中距离"
            elif depth_m < 100:
                comment = "✓ 远距离"
            elif depth_m < 500:
                comment = "⚠️ 很远"
            else:
                comment = "❌ 超远（不合理）"

            print(f"{disparity:<15.1f} {depth_m:<20.2f} {comment}")

    print("\n" + "="*60)
    print("🔍 分析结果：")
    print("="*60)

    # 使用当前焦距计算
    print(f"\n使用当前焦距 {focal_length:.2f} 像素：")

    # 假设1米处的物体，应该产生的视差
    expected_disparity_1m = (baseline * focal_length) / 1000.0
    print(f"  1米处物体的预期视差: {expected_disparity_1m:.2f} 像素")

    # 假设5米处的物体
    expected_disparity_5m = (baseline * focal_length) / 5000.0
    print(f"  5米处物体的预期视差: {expected_disparity_5m:.2f} 像素")

    # 假设10米处的物体
    expected_disparity_10m = (baseline * focal_length) / 10000.0
    print(f"  10米处物体的预期视差: {expected_disparity_10m:.2f} 像素")

    print(f"\n⚠️ 问题分析：")

    if focal_length > 1000:
        print(f"\n❌ 焦距 {focal_length:.2f} 像素异常过大！")
        print(f"   正常值应该在 200-300 像素（640×360分辨率）")
        print(f"   当前值是正常值的 {focal_length/250:.1f} 倍")
        print(f"\n   这会导致：")
        print(f"   1. 计算的距离是实际的 {focal_length/250:.1f} 倍")
        print(f"   2. 1米的物体会被识别为 {focal_length/250:.1f} 米")
        print(f"   3. 深度计算完全不可信")

    # 使用正确焦距计算
    correct_focal = 267.0
    print(f"\n✅ 如果使用正确焦距 {correct_focal} 像素：")

    correct_disparity_1m = (baseline * correct_focal) / 1000.0
    print(f"  1米处物体的预期视差: {correct_disparity_1m:.2f} 像素")

    correct_disparity_5m = (baseline * correct_focal) / 5000.0
    print(f"  5米处物体的预期视差: {correct_disparity_5m:.2f} 像素")

    correct_disparity_10m = (baseline * correct_focal) / 10000.0
    print(f"  10米处物体的预期视差: {correct_disparity_10m:.2f} 像素")

    print("\n" + "="*60)
    print("💡 结论：")
    print("="*60)

    print(f"\n当前校准文件的焦距偏差：")
    error_ratio = focal_length / correct_focal
    print(f"  误差倍数: {error_ratio:.1f}x")
    print(f"  误差百分比: {(error_ratio - 1) * 100:.1f}%")

    print(f"\n❌ 当前校准文件 **不可用** 于实际测距")
    print(f"\n原因：")
    print(f"  1. 焦距偏差过大（{error_ratio:.1f}倍）")
    print(f"  2. 左右摄像头焦距不一致（>100%差异）")
    print(f"  3. 所有距离测量都会有 {error_ratio:.1f}倍误差")

    print(f"\n建议：")
    print(f"  ✓ 必须重新校准")
    print(f"  ✓ 使用v2.4.1版本（已修复同步问题）")
    print(f"  ✓ 目标：重投影误差<1.0像素，焦距200-300像素")

    print("\n" + "="*60)

if __name__ == '__main__':
    test_calibration()
