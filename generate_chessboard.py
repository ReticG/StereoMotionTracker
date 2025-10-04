#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成棋盘格标定板
用于立体校准
"""

import cv2
import numpy as np

def generate_chessboard(rows=6, cols=9, square_size_mm=30, output_file="chessboard_9x6_30mm.png"):
    """
    生成棋盘格图案

    参数:
        rows: 内角点行数
        cols: 内角点列数
        square_size_mm: 每个格子的大小（毫米）
        output_file: 输出文件名
    """
    # 计算图像大小
    # 棋盘格需要比内角点多1行1列
    actual_rows = rows + 1
    actual_cols = cols + 1

    # 设置DPI（每英寸像素）- 300 DPI适合打印
    dpi = 300

    # 计算像素数（毫米转英寸再转像素）
    square_size_pixels = int(square_size_mm / 25.4 * dpi)

    img_height = actual_rows * square_size_pixels
    img_width = actual_cols * square_size_pixels

    print(f"生成棋盘格：")
    print(f"  内角点: {cols} × {rows}")
    print(f"  格子大小: {square_size_mm}mm")
    print(f"  图像尺寸: {img_width} × {img_height} 像素 ({dpi} DPI)")
    print(f"  实际打印尺寸: {img_width/dpi*25.4:.1f}mm × {img_height/dpi*25.4:.1f}mm")

    # 创建白色图像
    img = np.ones((img_height, img_width), dtype=np.uint8) * 255

    # 绘制棋盘格
    for row in range(actual_rows):
        for col in range(actual_cols):
            # 黑白交替
            if (row + col) % 2 == 0:
                # 黑色格子
                y1 = row * square_size_pixels
                y2 = (row + 1) * square_size_pixels
                x1 = col * square_size_pixels
                x2 = (col + 1) * square_size_pixels

                img[y1:y2, x1:x2] = 0

    # 添加边框（白色）
    border_width = int(square_size_pixels * 0.5)
    img_with_border = np.ones((img_height + 2*border_width, img_width + 2*border_width), dtype=np.uint8) * 255
    img_with_border[border_width:border_width+img_height, border_width:border_width+img_width] = img

    # 添加文字标注
    font = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = 3.0
    thickness = 8

    text = f"{cols}x{rows} - {square_size_mm}mm"
    text_size = cv2.getTextSize(text, font, font_scale, thickness)[0]

    # 在底部添加文字
    text_x = (img_with_border.shape[1] - text_size[0]) // 2
    text_y = img_with_border.shape[0] - border_width // 3

    cv2.putText(img_with_border, text, (text_x, text_y), font, font_scale, 0, thickness)

    # 保存
    cv2.imwrite(output_file, img_with_border)

    print(f"\n✅ 棋盘格已保存: {output_file}")
    print(f"\n打印说明：")
    print(f"  1. 使用高质量打印机打印此图像")
    print(f"  2. 打印设置：")
    print(f"     - DPI: 300")
    print(f"     - 纸张: A4或更大")
    print(f"     - 缩放: 100%（实际大小）")
    print(f"  3. 将图像粘贴在硬纸板上保持平整")
    print(f"  4. 使用尺子验证格子大小是否为{square_size_mm}mm")

    return img_with_border


if __name__ == '__main__':
    print("="*60)
    print("棋盘格标定板生成器")
    print("="*60)
    print()

    # 生成9×6棋盘格（每格30mm）
    generate_chessboard(rows=6, cols=9, square_size_mm=30, output_file="chessboard_9x6_30mm.png")

    print("\n" + "="*60)
    print("生成完成！")
    print("="*60)
