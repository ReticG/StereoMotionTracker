#!/usr/bin/env python3
import cv2
import numpy as np
import os

def test_different_checkerboard_configs(image_path, image_name):
    """测试不同的标定板配置"""

    if not os.path.exists(image_path):
        print(f"❌ 图像文件不存在: {image_path}")
        return False

    img = cv2.imread(image_path)
    if img is None:
        print(f"❌ 无法读取图像: {image_path}")
        return False

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    print(f"\n测试 {image_name} 的不同标定板配置")
    print("="*60)

    # 常见的标定板配置
    checkerboard_configs = [
        ((9, 6), "9x6 (当前配置)"),
        ((8, 6), "8x6"),
        ((9, 7), "9x7"),
        ((8, 5), "8x5"),
        ((7, 5), "7x5"),
        ((6, 4), "6x4"),
        ((10, 7), "10x7"),
        ((11, 8), "11x8"),
        ((6, 9), "6x9 (旋转)"),
        ((7, 10), "7x10"),
        ((5, 7), "5x7"),
        ((4, 6), "4x6")
    ]

    # 检测标志组合
    flag_combinations = [
        (None, "无标志"),
        (cv2.CALIB_CB_ADAPTIVE_THRESH, "自适应阈值"),
        (cv2.CALIB_CB_NORMALIZE_IMAGE, "标准化图像"),
        (cv2.CALIB_CB_FILTER_QUADS, "过滤四边形"),
        (cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE, "自适应+标准化"),
        (cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_FILTER_QUADS, "自适应+过滤"),
        (cv2.CALIB_CB_NORMALIZE_IMAGE + cv2.CALIB_CB_FILTER_QUADS, "标准化+过滤"),
        (cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE + cv2.CALIB_CB_FILTER_QUADS, "全部标志")
    ]

    success_configs = []

    for (rows, cols), config_name in checkerboard_configs:
        print(f"\n测试配置: {config_name}")

        for flags, flag_name in flag_combinations:
            try:
                if flags is None:
                    ret, corners = cv2.findChessboardCorners(gray, (rows, cols), None)
                else:
                    ret, corners = cv2.findChessboardCorners(gray, (rows, cols), flags)

                if ret:
                    print(f"  ✅ {flag_name}: 成功 (找到 {len(corners)} 个角点)")
                    success_configs.append({
                        'config': (rows, cols),
                        'config_name': config_name,
                        'flags': flags,
                        'flag_name': flag_name,
                        'corners': corners
                    })

                    # 保存成功检测的图像
                    result_img = img.copy()
                    cv2.drawChessboardCorners(result_img, (rows, cols), corners, ret)
                    filename = f"success_{image_name}_{rows}x{cols}_{flag_name.replace(' ', '_').replace('+', '_')}.jpg"
                    cv2.imwrite(filename, result_img)
                    print(f"    保存为: {filename}")

                else:
                    print(f"  ❌ {flag_name}: 失败")

            except Exception as e:
                print(f"  ❌ {flag_name}: 错误 - {e}")

    return success_configs

def analyze_image_properties(image_path, image_name):
    """分析图像属性，寻找可能的问题"""

    img = cv2.imread(image_path)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    print(f"\n{image_name} 图像属性分析:")
    print("-" * 30)

    # 基本统计
    height, width = gray.shape
    print(f"分辨率: {width}x{height}")
    print(f"平均亮度: {np.mean(gray):.1f}")
    print(f"亮度标准差: {np.std(gray):.1f}")
    print(f"最小亮度: {np.min(gray)}")
    print(f"最大亮度: {np.max(gray)}")

    # 直方图分析
    hist = cv2.calcHist([gray], [0], None, [256], [0, 256])

    # 检查是否有明显的双峰（黑白分布）
    hist_smooth = cv2.GaussianBlur(hist.reshape(-1, 1), (5, 1), 0).flatten()
    peaks = []
    for i in range(1, len(hist_smooth)-1):
        if hist_smooth[i] > hist_smooth[i-1] and hist_smooth[i] > hist_smooth[i+1]:
            if hist_smooth[i] > np.max(hist_smooth) * 0.1:  # 只考虑较高的峰
                peaks.append(i)

    print(f"直方图峰值数量: {len(peaks)}")
    if len(peaks) >= 2:
        print("✅ 发现明显的明暗对比")
    else:
        print("⚠️ 缺乏明显的明暗对比")

    # 边缘检测分析
    edges = cv2.Canny(gray, 50, 150)
    edge_density = np.sum(edges > 0) / (width * height)
    print(f"边缘密度: {edge_density:.4f}")

    if edge_density > 0.02:
        print("✅ 检测到丰富的边缘信息")
    else:
        print("⚠️ 边缘信息不足")

    # 保存边缘检测结果
    cv2.imwrite(f"edges_{image_name}.jpg", edges)
    print(f"边缘检测图像保存为: edges_{image_name}.jpg")

def create_test_checkerboard():
    """创建一个测试用的标定板图像，用于验证检测算法"""

    print("\n创建测试标定板图像用于验证...")

    # 创建一个9x6的标定板
    square_size = 50  # 像素
    rows, cols = 6, 9

    board_height = rows * square_size
    board_width = cols * square_size

    # 创建标定板图案
    board = np.zeros((board_height, board_width), dtype=np.uint8)

    for r in range(rows):
        for c in range(cols):
            if (r + c) % 2 == 0:
                y1 = r * square_size
                y2 = (r + 1) * square_size
                x1 = c * square_size
                x2 = (c + 1) * square_size
                board[y1:y2, x1:x2] = 255

    # 添加边框
    border = 100
    final_board = np.zeros((board_height + 2*border, board_width + 2*border), dtype=np.uint8)
    final_board[border:border+board_height, border:border+board_width] = board

    cv2.imwrite("test_checkerboard_9x6.jpg", final_board)

    # 测试我们的算法能否检测这个理想的标定板
    ret, corners = cv2.findChessboardCorners(final_board, (9, 6), None)

    print(f"测试标定板检测结果: {'✅ 成功' if ret else '❌ 失败'}")

    if ret:
        result_img = cv2.cvtColor(final_board, cv2.COLOR_GRAY2BGR)
        cv2.drawChessboardCorners(result_img, (9, 6), corners, ret)
        cv2.imwrite("test_checkerboard_9x6_detected.jpg", result_img)
        print("✅ 测试标定板角点检测图像保存为: test_checkerboard_9x6_detected.jpg")
    else:
        print("❌ 连理想的测试标定板都无法检测，可能是OpenCV配置问题")

def main():
    """主函数"""
    print("全面标定板检测诊断工具")
    print("="*60)

    # 首先创建并测试理想的标定板
    create_test_checkerboard()

    # 分析实际图像
    images = [("test_left.jpg", "left"), ("test_right.jpg", "right")]

    all_results = {}

    for image_path, image_name in images:
        if os.path.exists(image_path):
            # 分析图像属性
            analyze_image_properties(image_path, image_name)

            # 测试不同配置
            success_configs = test_different_checkerboard_configs(image_path, image_name)
            all_results[image_name] = success_configs

            print(f"\n{image_name} 检测结果总结:")
            if success_configs:
                print(f"✅ 找到 {len(success_configs)} 个成功的配置")
                for config in success_configs[:3]:  # 只显示前3个
                    print(f"  - {config['config_name']} + {config['flag_name']}")
            else:
                print("❌ 没有找到任何成功的配置")
        else:
            print(f"❌ 找不到图像文件: {image_path}")

    # 最终建议
    print(f"\n" + "="*60)
    print("最终分析与建议")
    print("="*60)

    total_success = sum(len(results) for results in all_results.values())

    if total_success > 0:
        print("✅ 找到了一些成功的检测配置！")

        # 找到共同成功的配置
        if len(all_results) == 2:
            left_configs = set((r['config'], r['flags']) for r in all_results.get('left', []))
            right_configs = set((r['config'], r['flags']) for r in all_results.get('right', []))
            common_configs = left_configs.intersection(right_configs)

            if common_configs:
                print(f"✅ 找到 {len(common_configs)} 个在两个摄像头都成功的配置")
                print("建议使用以下配置之一:")
                for config, flags in list(common_configs)[:3]:
                    print(f"  - 标定板尺寸: {config}")
                    print(f"    检测标志: {flags}")
            else:
                print("⚠️ 没有找到在两个摄像头都成功的配置")
                print("建议重新调整标定板位置或质量")
    else:
        print("❌ 所有配置都失败了")
        print("可能的问题:")
        print("1. 标定板在画面中不可见或不完整")
        print("2. 标定板打印质量问题")
        print("3. 光照条件不佳")
        print("4. 摄像头对焦或曝光问题")
        print("5. 标定板尺寸不符合常见规格")

if __name__ == "__main__":
    main()