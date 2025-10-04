#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
焦距校准工具
用于校准立体视觉系统的焦距参数
"""

import tkinter as tk
from tkinter import ttk, messagebox
import cv2
import numpy as np
import json
import os

class FocalLengthCalibrator:
    """焦距校准器"""

    def __init__(self, root):
        self.root = root
        self.root.title("焦距校准工具")
        self.root.geometry("600x500")

        # 参数
        self.baseline = 850.0  # mm
        self.test_distance = 3000.0  # mm (3米)
        self.test_object_width = 300.0  # mm (30cm，比如一个水瓶)
        self.measured_disparity = 0.0
        self.calculated_focal = 0.0

        self.create_widgets()

    def create_widgets(self):
        """创建界面"""

        # 说明
        tk.Label(
            self.root,
            text="焦距校准工具",
            font=('Microsoft YaHei UI', 16, 'bold')
        ).pack(pady=10)

        tk.Label(
            self.root,
            text="请按照步骤进行校准，获得准确的焦距参数",
            font=('Microsoft YaHei UI', 10)
        ).pack(pady=5)

        # 步骤说明
        steps_frame = tk.LabelFrame(self.root, text="校准步骤", font=('Microsoft YaHei UI', 12, 'bold'))
        steps_frame.pack(fill='both', expand=True, padx=20, pady=10)

        steps = """
1. 准备一个已知宽度的物体（建议30cm宽的物体，如水瓶、书本等）

2. 将物体放置在距离摄像头3米的位置（用卷尺测量）

3. 运行双摄像头系统，查看该物体的视差值

4. 在下方输入测量到的视差值

5. 点击"计算焦距"按钮

6. 将计算出的焦距参数填入配置文件
        """

        tk.Label(
            steps_frame,
            text=steps,
            font=('Consolas', 10),
            justify='left'
        ).pack(padx=10, pady=10)

        # 输入参数
        param_frame = tk.LabelFrame(self.root, text="校准参数", font=('Microsoft YaHei UI', 12, 'bold'))
        param_frame.pack(fill='x', padx=20, pady=10)

        # 基线距离
        row1 = tk.Frame(param_frame)
        row1.pack(fill='x', padx=10, pady=5)
        tk.Label(row1, text="基线距离（mm）:", font=('Microsoft YaHei UI', 10)).pack(side='left')
        self.baseline_entry = tk.Entry(row1, font=('Consolas', 10), width=15)
        self.baseline_entry.pack(side='left', padx=10)
        self.baseline_entry.insert(0, "850")
        tk.Label(row1, text="（摄像头间距）", font=('Microsoft YaHei UI', 9), fg='gray').pack(side='left')

        # 测试距离
        row2 = tk.Frame(param_frame)
        row2.pack(fill='x', padx=10, pady=5)
        tk.Label(row2, text="测试距离（mm）:", font=('Microsoft YaHei UI', 10)).pack(side='left')
        self.distance_entry = tk.Entry(row2, font=('Consolas', 10), width=15)
        self.distance_entry.pack(side='left', padx=10)
        self.distance_entry.insert(0, "3000")
        tk.Label(row2, text="（3米 = 3000mm）", font=('Microsoft YaHei UI', 9), fg='gray').pack(side='left')

        # 测量视差
        row3 = tk.Frame(param_frame)
        row3.pack(fill='x', padx=10, pady=5)
        tk.Label(row3, text="测量视差（像素）:", font=('Microsoft YaHei UI', 10)).pack(side='left')
        self.disparity_entry = tk.Entry(row3, font=('Consolas', 10), width=15)
        self.disparity_entry.pack(side='left', padx=10)
        tk.Label(row3, text="（从系统读取）", font=('Microsoft YaHei UI', 9), fg='gray').pack(side='left')

        # 分辨率
        row4 = tk.Frame(param_frame)
        row4.pack(fill='x', padx=10, pady=5)
        tk.Label(row4, text="图像宽度（像素）:", font=('Microsoft YaHei UI', 10)).pack(side='left')
        self.width_entry = tk.Entry(row4, font=('Consolas', 10), width=15)
        self.width_entry.pack(side='left', padx=10)
        self.width_entry.insert(0, "640")
        tk.Label(row4, text="（640x360优化版）", font=('Microsoft YaHei UI', 9), fg='gray').pack(side='left')

        # 按钮
        btn_frame = tk.Frame(self.root)
        btn_frame.pack(pady=10)

        tk.Button(
            btn_frame,
            text="计算焦距",
            font=('Microsoft YaHei UI', 11, 'bold'),
            bg='#06d6a0',
            fg='white',
            command=self.calculate_focal,
            width=15,
            height=2
        ).pack(side='left', padx=10)

        tk.Button(
            btn_frame,
            text="保存配置",
            font=('Microsoft YaHei UI', 11, 'bold'),
            bg='#457b9d',
            fg='white',
            command=self.save_config,
            width=15,
            height=2
        ).pack(side='left', padx=10)

        # 结果显示
        self.result_label = tk.Label(
            self.root,
            text="",
            font=('Microsoft YaHei UI', 12, 'bold'),
            fg='#00ff00'
        )
        self.result_label.pack(pady=10)

    def calculate_focal(self):
        """计算焦距"""
        try:
            baseline = float(self.baseline_entry.get())
            distance = float(self.distance_entry.get())
            disparity = float(self.disparity_entry.get())

            if disparity <= 0:
                messagebox.showerror("错误", "视差值必须大于0！")
                return

            # 计算焦距
            # 公式：focal_length = (disparity × distance) / baseline
            focal_length = (disparity * distance) / baseline

            self.calculated_focal = focal_length

            # 显示结果
            result_text = f"计算焦距: {focal_length:.1f} 像素"
            self.result_label.config(text=result_text)

            # 验证
            verification = (baseline * focal_length) / disparity
            error = abs(verification - distance) / distance * 100

            messagebox.showinfo(
                "计算完成",
                f"计算焦距: {focal_length:.1f} 像素\n\n"
                f"验证：\n"
                f"理论距离: {distance}mm\n"
                f"计算距离: {verification:.1f}mm\n"
                f"误差: {error:.2f}%\n\n"
                f"点击'保存配置'将焦距写入配置文件"
            )

        except ValueError:
            messagebox.showerror("错误", "请输入有效的数字！")

    def save_config(self):
        """保存配置"""
        if self.calculated_focal <= 0:
            messagebox.showerror("错误", "请先计算焦距！")
            return

        try:
            config_path = "calibration_config.json"

            config = {
                "baseline_mm": float(self.baseline_entry.get()),
                "focal_length_pixels": self.calculated_focal,
                "image_width": int(self.width_entry.get()),
                "image_height": 360,
                "calibration_distance_mm": float(self.distance_entry.get()),
                "measured_disparity": float(self.disparity_entry.get()),
                "timestamp": datetime.now().isoformat()
            }

            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)

            messagebox.showinfo(
                "保存成功",
                f"配置已保存到: {config_path}\n\n"
                f"焦距参数: {self.calculated_focal:.1f} 像素\n\n"
                f"请修改 windows_app_optimized.py 中的焦距参数：\n"
                f"self.focal_length = {self.calculated_focal:.1f}"
            )

        except Exception as e:
            messagebox.showerror("错误", f"保存失败: {e}")


class QuickCalibrator:
    """快速校准模式"""

    @staticmethod
    def estimate_focal_length(baseline_mm=850, resolution_width=640):
        """
        快速估算焦距
        基于常见摄像头参数
        """
        # 常见焦距范围（基于1920x1080）
        typical_focal_1080p = 800  # 像素

        # 根据分辨率缩放
        scale_factor = resolution_width / 1920
        estimated_focal = typical_focal_1080p * scale_factor

        return estimated_focal

    @staticmethod
    def create_quick_config():
        """创建快速配置"""
        configs = {
            "640x360": {
                "baseline": 850.0,
                "focal_length": 267.0,  # 800 * (640/1920)
                "description": "优化版分辨率"
            },
            "1920x1080": {
                "baseline": 850.0,
                "focal_length": 800.0,
                "description": "标准版分辨率"
            }
        }

        with open("quick_calibration.json", 'w', encoding='utf-8') as f:
            json.dump(configs, f, indent=2, ensure_ascii=False)

        print("快速配置已创建: quick_calibration.json")
        return configs


def main():
    """主函数"""
    # 创建快速配置
    QuickCalibrator.create_quick_config()

    # 启动GUI
    root = tk.Tk()
    app = FocalLengthCalibrator(root)
    root.mainloop()


if __name__ == '__main__':
    from datetime import datetime
    main()
