#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
立体对齐检查工具
用于诊断双摄像头对齐问题
"""

import cv2
import numpy as np
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk
import time

class StereoAlignmentChecker:
    """立体对齐检查工具"""

    def __init__(self, root):
        self.root = root
        self.root.title("立体对齐检查工具")
        self.root.geometry("1400x800")

        # 摄像头参数
        self.left_ip = "169.254.120.223"
        self.right_ip = "169.254.45.160"
        self.left_cap = None
        self.right_cap = None

        # 当前图像
        self.left_img = None
        self.right_img = None

        self.create_widgets()

    def create_widgets(self):
        """创建界面"""
        # 标题
        title = tk.Label(self.root, text="立体对齐检查工具",
                        font=('Microsoft YaHei UI', 16, 'bold'))
        title.pack(pady=10)

        # 控制面板
        control_frame = tk.Frame(self.root)
        control_frame.pack(pady=5)

        tk.Button(control_frame, text="连接摄像头", command=self.connect_cameras,
                 font=('Microsoft YaHei UI', 10), bg='#06d6a0', fg='white').pack(side='left', padx=5)
        tk.Button(control_frame, text="抓取一帧", command=self.grab_frame,
                 font=('Microsoft YaHei UI', 10), bg='#457b9d', fg='white').pack(side='left', padx=5)
        tk.Button(control_frame, text="保存图像", command=self.save_images,
                 font=('Microsoft YaHei UI', 10), bg='#ffd60a', fg='black').pack(side='left', padx=5)

        # 图像显示区域
        img_frame = tk.Frame(self.root)
        img_frame.pack(fill='both', expand=True, padx=10, pady=10)

        # 左图像
        left_frame = tk.LabelFrame(img_frame, text="左摄像头", font=('Microsoft YaHei UI', 12))
        left_frame.pack(side='left', fill='both', expand=True, padx=5)
        self.left_canvas = tk.Canvas(left_frame, bg='black', width=640, height=480)
        self.left_canvas.pack()

        # 右图像
        right_frame = tk.LabelFrame(img_frame, text="右摄像头", font=('Microsoft YaHei UI', 12))
        right_frame.pack(side='left', fill='both', expand=True, padx=5)
        self.right_canvas = tk.Canvas(right_frame, bg='black', width=640, height=480)
        self.right_canvas.pack()

        # 对齐分析面板
        analysis_frame = tk.LabelFrame(self.root, text="对齐分析",
                                      font=('Microsoft YaHei UI', 12))
        analysis_frame.pack(fill='x', padx=10, pady=10)

        self.analysis_text = tk.Text(analysis_frame, height=10, font=('Consolas', 10))
        self.analysis_text.pack(padx=5, pady=5, fill='both')

        # 添加说明
        info_text = """
使用说明：
1. 点击"连接摄像头"连接双摄像头
2. 点击"抓取一帧"获取当前画面
3. 观察左右图像是否有以下问题：
   - 亮度差异过大
   - 视角差异（物体在左右图中位置差异很大）
   - 旋转或倾斜
   - 焦距不同（物体大小不同）
4. 点击"保存图像"保存用于进一步分析
"""
        self.log(info_text)

    def log(self, msg):
        """添加日志"""
        self.analysis_text.insert('end', msg + '\n')
        self.analysis_text.see('end')

    def connect_cameras(self):
        """连接摄像头"""
        try:
            self.log("正在连接摄像头...")

            left_url = f"rtsp://admin:gjc200205@{self.left_ip}:554/Streaming/Channels/101"
            right_url = f"rtsp://admin:gjc200205@{self.right_ip}:554/Streaming/Channels/101"

            self.left_cap = cv2.VideoCapture(left_url, cv2.CAP_FFMPEG)
            self.right_cap = cv2.VideoCapture(right_url, cv2.CAP_FFMPEG)

            if not self.left_cap.isOpened() or not self.right_cap.isOpened():
                raise Exception("摄像头连接失败")

            self.log("✅ 摄像头连接成功")
            messagebox.showinfo("成功", "摄像头连接成功！")

        except Exception as e:
            self.log(f"❌ 连接失败: {e}")
            messagebox.showerror("错误", str(e))

    def grab_frame(self):
        """抓取一帧"""
        if not self.left_cap or not self.right_cap:
            messagebox.showwarning("警告", "请先连接摄像头")
            return

        try:
            # 丢弃旧帧
            for _ in range(3):
                self.left_cap.grab()
                self.right_cap.grab()

            ret_left, left = self.left_cap.retrieve()
            ret_right, right = self.right_cap.retrieve()

            if not ret_left or not ret_right:
                raise Exception("图像获取失败")

            # 缩放到640x480
            self.left_img = cv2.resize(left, (640, 480))
            self.right_img = cv2.resize(right, (640, 480))

            # 显示
            self.show_image(self.left_canvas, self.left_img)
            self.show_image(self.right_canvas, self.right_img)

            # 分析
            self.analyze_alignment()

        except Exception as e:
            self.log(f"❌ 抓取失败: {e}")
            messagebox.showerror("错误", str(e))

    def show_image(self, canvas, img):
        """显示图像"""
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        img_pil = Image.fromarray(img_rgb)
        photo = ImageTk.PhotoImage(image=img_pil)

        canvas.delete('all')
        canvas.create_image(320, 240, image=photo)
        canvas.image = photo

    def analyze_alignment(self):
        """分析对齐情况"""
        if self.left_img is None or self.right_img is None:
            return

        self.log("\n" + "="*60)
        self.log("对齐分析结果：")
        self.log("="*60)

        # 转灰度
        left_gray = cv2.cvtColor(self.left_img, cv2.COLOR_BGR2GRAY)
        right_gray = cv2.cvtColor(self.right_img, cv2.COLOR_BGR2GRAY)

        # 1. 亮度分析
        left_mean = left_gray.mean()
        right_mean = right_gray.mean()
        brightness_diff = abs(left_mean - right_mean)

        self.log(f"\n📊 亮度分析：")
        self.log(f"  左摄像头平均亮度: {left_mean:.1f}")
        self.log(f"  右摄像头平均亮度: {right_mean:.1f}")
        self.log(f"  亮度差异: {brightness_diff:.1f}")

        if brightness_diff > 20:
            self.log(f"  ⚠️ 警告：亮度差异过大（>{brightness_diff:.1f}）")
            self.log(f"  💡 建议：调整摄像头曝光参数使其一致")
        else:
            self.log(f"  ✅ 亮度差异正常")

        # 2. 对比度分析
        left_std = left_gray.std()
        right_std = right_gray.std()

        self.log(f"\n📊 对比度分析：")
        self.log(f"  左摄像头对比度（标准差）: {left_std:.1f}")
        self.log(f"  右摄像头对比度（标准差）: {right_std:.1f}")

        # 3. 相似度分析（使用互相关）
        # 取中间区域进行比较
        h, w = left_gray.shape
        roi_left = left_gray[h//4:3*h//4, w//4:3*w//4]
        roi_right = right_gray[h//4:3*h//4, w//4:3*w//4]

        # 尝试使用SSIM，如果不可用则使用简单相关系数
        try:
            from skimage.metrics import structural_similarity as ssim
            similarity = ssim(roi_left, roi_right)
            metric_name = "SSIM"
        except ImportError:
            # 使用归一化互相关系数作为替代
            mean_left = roi_left.mean()
            mean_right = roi_right.mean()
            std_left = roi_left.std()
            std_right = roi_right.std()

            if std_left > 0 and std_right > 0:
                correlation = np.mean((roi_left - mean_left) * (roi_right - mean_right)) / (std_left * std_right)
                similarity = (correlation + 1) / 2  # 归一化到0-1
            else:
                similarity = 0.0
            metric_name = "相关系数"

        self.log(f"\n📊 图像相似度分析：")
        self.log(f"  结构相似度（{metric_name}）: {similarity:.3f}")

        if similarity < 0.3:
            self.log(f"  ⚠️ 警告：相似度过低（<0.3）")
            self.log(f"  💡 可能原因：")
            self.log(f"     - 摄像头视角差异过大")
            self.log(f"     - 摄像头焦距不同")
            self.log(f"     - 摄像头严重未对齐")
        elif similarity < 0.5:
            self.log(f"  ⚠️ 相似度较低（0.3-0.5）")
            self.log(f"  💡 需要进行立体校准")
        else:
            self.log(f"  ✅ 相似度正常（>0.5）")

        # 4. 边缘检测对比
        left_edges = cv2.Canny(left_gray, 50, 150)
        right_edges = cv2.Canny(right_gray, 50, 150)

        left_edge_count = np.sum(left_edges > 0)
        right_edge_count = np.sum(right_edges > 0)

        self.log(f"\n📊 边缘特征分析：")
        self.log(f"  左图边缘像素: {left_edge_count}")
        self.log(f"  右图边缘像素: {right_edge_count}")
        self.log(f"  边缘差异: {abs(left_edge_count - right_edge_count)}")

        # 5. 总结建议
        self.log(f"\n" + "="*60)
        self.log("💡 总体建议：")
        self.log("="*60)

        if brightness_diff > 20:
            self.log("1. 调整摄像头曝光使亮度一致")

        if similarity < 0.5:
            self.log("2. 需要进行立体校准（Stereo Calibration）")
            self.log("   - 准备棋盘格标定板")
            self.log("   - 使用OpenCV stereoCalibrate进行校准")
            self.log("   - 或使用其他立体校准工具")

        self.log("3. 检查摄像头物理安装：")
        self.log("   - 确保两个摄像头在同一水平面")
        self.log("   - 确保两个摄像头朝向平行")
        self.log("   - 基线距离：850mm")

    def save_images(self):
        """保存图像"""
        if self.left_img is None or self.right_img is None:
            messagebox.showwarning("警告", "请先抓取图像")
            return

        try:
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            left_path = f"left_{timestamp}.jpg"
            right_path = f"right_{timestamp}.jpg"

            cv2.imwrite(left_path, self.left_img)
            cv2.imwrite(right_path, self.right_img)

            self.log(f"\n✅ 图像已保存：")
            self.log(f"  左图：{left_path}")
            self.log(f"  右图：{right_path}")

            messagebox.showinfo("成功", f"图像已保存\n{left_path}\n{right_path}")

        except Exception as e:
            self.log(f"❌ 保存失败: {e}")
            messagebox.showerror("错误", str(e))

def main():
    root = tk.Tk()
    app = StereoAlignmentChecker(root)
    root.mainloop()

if __name__ == '__main__':
    main()
