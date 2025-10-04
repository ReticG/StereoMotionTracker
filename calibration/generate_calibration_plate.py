#!/usr/bin/env python3
import cv2
import numpy as np

def create_checkerboard(pattern_size=(9, 6), square_size=100, margin=50, filename="checkerboard.png"):
    """
    生成棋盘格标定板
    
    参数:
    - pattern_size: 角点网格尺寸 (宽度, 高度)
    - square_size: 每个方格的像素大小
    - margin: 图像边缘留白像素
    - filename: 输出文件名
    """
    
    # 计算图像尺寸
    width = pattern_size[0] * square_size + 2 * margin
    height = pattern_size[1] * square_size + 2 * margin
    
    # 创建白色背景
    img = np.ones((height, width), dtype=np.uint8) * 255
    
    # 绘制棋盘格
    for i in range(pattern_size[1]):
        for j in range(pattern_size[0]):
            # 计算方格位置
            x_start = margin + j * square_size
            y_start = margin + i * square_size
            x_end = x_start + square_size
            y_end = y_start + square_size
            
            # 交替绘制黑白方格
            if (i + j) % 2 == 0:
                img[y_start:y_end, x_start:x_end] = 0  # 黑色方格
    
    # 添加角点标记（便于识别）
    circle_radius = 5
    for i in range(pattern_size[1] + 1):
        for j in range(pattern_size[0] + 1):
            x = margin + j * square_size
            y = margin + i * square_size
            
            if 0 <= x < width and 0 <= y < height:
                # 在角点位置绘制小圆点
                cv2.circle(img, (x, y), circle_radius, 128, -1)  # 灰色圆点
    
    # 保存图像
    cv2.imwrite(filename, img)
    
    # 打印信息
    print(f"✓ 棋盘格标定板已生成: {filename}")
    print(f"  角点网格: {pattern_size[0]} × {pattern_size[1]}")
    print(f"  图像尺寸: {width} × {height} 像素")
    print(f"  方格大小: {square_size} 像素")
    print(f"  边缘留白: {margin} 像素")
    
    return img

def create_calibration_instructions():
    """生成使用说明"""
    instructions = """
立体视觉标定板使用说明

1. 打印标定板:
   - 将生成的PNG文件打印在硬纸板或平整表面上
   - 确保打印尺寸准确，避免缩放
   - 建议使用哑光纸减少反光

2. 测量实际尺寸:
   - 用尺子测量打印后棋盘格的实际方格尺寸
   - 记录测量结果（单位：毫米）
   - 这个实际尺寸将用于校准

3. 拍摄校准图像:
   - 固定双摄像头位置
   - 手持标定板在摄像头前移动
   - 从不同角度、距离拍摄15-20对图像
   - 确保标定板在两个摄像头中都能完整可见
   - 覆盖整个视野范围

4. 拍摄技巧:
   - 保持标定板平整
   - 避免遮挡角点
   - 确保良好的光照条件
   - 避免强烈的反光和阴影

建议拍摄姿势:
   - 平行于摄像头平面（正面）
   - 左右倾斜（±30度）
   - 上下倾斜（±30度）
   - 前后移动（覆盖不同距离）
   - 旋转标定板（±45度）
"""

    with open("calibration_instructions.txt", "w", encoding="utf-8") as f:
        f.write(instructions)
    
    print("✓ 使用说明已生成: calibration_instructions.txt")

def main():
    """主函数"""
    print("生成棋盘格标定板")
    print("=" * 40)
    
    # 生成标定板
    checkerboard = create_checkerboard(
        pattern_size=(9, 6),    # 9x6个内部角点
        square_size=100,        # 每个方格100像素
        margin=50,              # 50像素边缘
        filename="checkerboard.png"
    )
    
    # 生成使用说明
    create_calibration_instructions()
    
    print("\n下一步:")
    print("1. 打印 checkerboard.png 文件")
    print("2. 测量打印后实际方格尺寸（单位：毫米）")
    print("3. 使用实际尺寸进行立体校准")

if __name__ == "__main__":
    main()