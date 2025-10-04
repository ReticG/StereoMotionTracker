#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
校准文件评估工具
"""

import pickle
import numpy as np

def evaluate_calibration(filename='stereo_calibration.pkl'):
    """评估校准文件质量"""

    print("="*60)
    print("  立体校准文件评估报告")
    print("="*60)

    try:
        # 读取校准文件
        with open(filename, 'rb') as f:
            calib = pickle.load(f)

        print(f"\n✅ 校准文件: {filename}")
        print(f"   文件大小: {len(str(calib)) / 1024:.2f} KB\n")

        # 提取关键参数
        baseline = calib.get('baseline', 0)
        focal_length = calib.get('focal_length', 0)
        reprojection_error = calib.get('reprojection_error', 0)
        img_size = calib.get('image_size', (0, 0))

        # 显示基本信息
        print("-" * 60)
        print("📊 基本参数")
        print("-" * 60)
        print(f"图像尺寸:     {img_size[0]} × {img_size[1]} 像素")
        print(f"基线距离:     {baseline:.2f} mm")
        print(f"焦距:         {focal_length:.2f} 像素")
        print(f"重投影误差:   {reprojection_error:.4f} 像素")

        # 评估重投影误差
        print("\n" + "-" * 60)
        print("⭐ 重投影误差评估")
        print("-" * 60)

        if reprojection_error < 0.5:
            quality = "⭐⭐⭐ 优秀"
            quality_desc = "校准质量非常好，可以直接使用"
            color = "绿色"
        elif reprojection_error < 1.0:
            quality = "⭐⭐ 很好"
            quality_desc = "校准质量良好，推荐使用"
            color = "绿色"
        elif reprojection_error < 1.5:
            quality = "⭐ 可用"
            quality_desc = "校准质量尚可，可以使用但建议重新校准"
            color = "黄色"
        else:
            quality = "❌ 不佳"
            quality_desc = "校准质量较差，强烈建议重新校准"
            color = "红色"

        print(f"质量等级:     {quality}")
        print(f"状态指示:     {color}")
        print(f"建议:         {quality_desc}")

        # 评估基线距离
        print("\n" + "-" * 60)
        print("📏 基线距离评估")
        print("-" * 60)

        expected_baseline = 850.0  # 预期基线（mm）
        baseline_error = abs(baseline - expected_baseline) / expected_baseline * 100

        print(f"预期基线:     {expected_baseline:.2f} mm")
        print(f"实际基线:     {baseline:.2f} mm")
        print(f"偏差:         {baseline_error:.2f}%")

        if baseline_error < 5:
            print(f"评估:         ✅ 非常准确")
        elif baseline_error < 10:
            print(f"评估:         ✅ 准确")
        elif baseline_error < 20:
            print(f"评估:         ⚠️  可接受，但建议检查")
        else:
            print(f"评估:         ❌ 偏差较大，可能测量有误")

        # 评估焦距
        print("\n" + "-" * 60)
        print("🔍 焦距评估")
        print("-" * 60)

        # 计算理论焦距范围（基于常见摄像头）
        # 对于1920x1080，焦距通常在800-1200像素范围
        expected_focal_min = 800
        expected_focal_max = 1200

        print(f"预期范围:     {expected_focal_min} - {expected_focal_max} 像素")
        print(f"实际焦距:     {focal_length:.2f} 像素")

        if expected_focal_min <= focal_length <= expected_focal_max:
            print(f"评估:         ✅ 在合理范围内")
        elif focal_length < expected_focal_min:
            print(f"评估:         ⚠️  偏小，可能是广角镜头")
        else:
            print(f"评估:         ⚠️  偏大，可能是长焦镜头")

        # 计算测距能力
        print("\n" + "-" * 60)
        print("📐 测距能力评估")
        print("-" * 60)

        # 最小视差为1像素时的最大距离
        max_distance = (baseline * focal_length) / (1.0 * 1000)  # 转换为米

        # 最小可靠视差为10像素时的有效测距范围
        effective_distance = (baseline * focal_length) / (10.0 * 1000)

        print(f"理论最大测距:  {max_distance:.2f} 米 (视差=1像素)")
        print(f"有效测距范围:  {effective_distance:.2f} 米 (视差=10像素)")
        print(f"推荐测距范围:  1-{effective_distance:.0f} 米")

        # 预测校准后效果
        print("\n" + "-" * 60)
        print("🎯 预期改善效果")
        print("-" * 60)

        if reprojection_error < 1.0:
            print("视差匹配率:    预计 60-90%")
            print("距离测量误差:  预计 ±2-5%")
            print("深度图质量:    平滑连续")
            print("整体评价:      ✅ 可以投入使用")
        elif reprojection_error < 1.5:
            print("视差匹配率:    预计 40-60%")
            print("距离测量误差:  预计 ±5-10%")
            print("深度图质量:    基本平滑，有少量噪点")
            print("整体评价:      ⚠️  可用，但建议重新校准提高精度")
        else:
            print("视差匹配率:    预计 20-40%")
            print("距离测量误差:  预计 ±10-20%")
            print("深度图质量:    噪点较多")
            print("整体评价:      ❌ 建议重新校准")

        # 检查校准数据完整性
        print("\n" + "-" * 60)
        print("✅ 数据完整性检查")
        print("-" * 60)

        required_keys = [
            'K_left', 'dist_left', 'K_right', 'dist_right',
            'R', 'T', 'E', 'F', 'R1', 'R2', 'P1', 'P2', 'Q',
            'map_left_x', 'map_left_y', 'map_right_x', 'map_right_y',
            'baseline', 'focal_length'
        ]

        missing_keys = []
        for key in required_keys:
            if key not in calib:
                missing_keys.append(key)

        if not missing_keys:
            print("校准数据:      ✅ 完整（所有必需参数都存在）")
        else:
            print(f"校准数据:      ⚠️  缺失: {', '.join(missing_keys)}")

        # 检查映射表尺寸
        map_left_x = calib.get('map_left_x')
        if map_left_x is not None:
            map_shape = map_left_x.shape
            print(f"映射表尺寸:    {map_shape[1]} × {map_shape[0]}")
            if map_shape == (img_size[1], img_size[0]):
                print(f"映射表匹配:    ✅ 与图像尺寸一致")
            else:
                print(f"映射表匹配:    ⚠️  与图像尺寸不一致")

        # 总结和建议
        print("\n" + "=" * 60)
        print("📋 总结与建议")
        print("=" * 60)

        if reprojection_error < 1.0 and baseline_error < 10:
            print("\n✅ 校准质量优秀！")
            print("\n建议：")
            print("1. 可以直接使用此校准文件")
            print("2. 运行 run_calibrated_app.bat 测试效果")
            print("3. 如果实际使用效果良好，无需重新校准")
        elif reprojection_error < 1.5:
            print("\n⚠️  校准质量可用，但有改进空间")
            print("\n建议：")
            print("1. 可以先测试当前校准效果")
            print("2. 如果距离测量误差较大，建议重新校准")
            print("3. 重新校准时注意：")
            print("   - 增加图像数量到25-30对")
            print("   - 覆盖更多位置（左、中、右、上、下）")
            print("   - 覆盖更多距离（近、中、远）")
            print("   - 覆盖更多角度（正面、倾斜）")
        else:
            print("\n❌ 校准质量不佳，强烈建议重新校准")
            print("\n建议：")
            print("1. 不建议使用当前校准文件")
            print("2. 立即重新校准，注意以下要点：")
            print("   - 确保棋盘格清晰、无反光")
            print("   - 确保棋盘格完全在画面内")
            print("   - 采集至少20-25对高质量图像")
            print("   - 严格按照采集计划覆盖不同位置/距离/角度")
            print("   - 每对图像都要确保 ✅✅ 双检测成功")

        print("\n" + "=" * 60 + "\n")

        return reprojection_error

    except FileNotFoundError:
        print(f"\n❌ 错误：找不到文件 {filename}")
        print("   请确认校准文件存在")
        return None
    except Exception as e:
        print(f"\n❌ 错误：{e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == '__main__':
    evaluate_calibration()
