#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
立体校准工具
完整的双摄像头立体校准流程
"""

import cv2
import numpy as np
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from PIL import Image, ImageTk
import os
import pickle
import time

class StereoCalibrationTool:
    """立体校准工具"""

    def __init__(self, root):
        self.root = root
        self.root.title("立体校准工具")
        self.root.geometry("1600x900")

        # 摄像头参数
        self.left_ip = "169.254.120.223"  # 左摄像头（已更新）
        self.right_ip = "169.254.110.175"  # 右摄像头
        self.left_cap = None
        self.right_cap = None

        # 棋盘格参数
        self.pattern_size = (8, 5)  # 内角点数量（列，行）- 改为8×5
        self.square_size = 30.0  # 每个格子的大小（mm）

        # 标定图像
        self.image_pairs = []  # [(left_img, right_img), ...]
        self.image_points_left = []  # 左图像角点
        self.image_points_right = []  # 右图像角点
        self.object_points = []  # 3D点

        # 校准结果
        self.calibration_result = None

        self.create_widgets()

    def create_widgets(self):
        """创建界面"""
        # 标题
        title = tk.Label(self.root, text="双摄像头立体校准工具",
                        font=('Microsoft YaHei UI', 18, 'bold'))
        title.pack(pady=10)

        # 主容器
        main_frame = tk.Frame(self.root)
        main_frame.pack(fill='both', expand=True, padx=10, pady=5)

        # 左侧：控制面板
        left_panel = tk.Frame(main_frame, width=400)
        left_panel.pack(side='left', fill='y', padx=5)
        left_panel.pack_propagate(False)

        # 步骤1：连接摄像头
        step1_frame = tk.LabelFrame(left_panel, text="步骤1：连接摄像头",
                                    font=('Microsoft YaHei UI', 12, 'bold'))
        step1_frame.pack(fill='x', pady=5)

        tk.Button(step1_frame, text="连接摄像头", command=self.connect_cameras,
                 font=('Microsoft YaHei UI', 10), bg='#06d6a0', fg='white',
                 height=2).pack(padx=10, pady=10, fill='x')

        # 步骤2：采集标定图像
        step2_frame = tk.LabelFrame(left_panel, text="步骤2：采集标定图像（需要20-30对）",
                                    font=('Microsoft YaHei UI', 12, 'bold'))
        step2_frame.pack(fill='x', pady=5)

        tk.Label(step2_frame, text="棋盘格参数：",
                font=('Microsoft YaHei UI', 10)).pack(anchor='w', padx=10, pady=(10,0))

        pattern_frame = tk.Frame(step2_frame)
        pattern_frame.pack(padx=10, pady=5, fill='x')

        tk.Label(pattern_frame, text="内角点（列×行）：",
                font=('Microsoft YaHei UI', 9)).pack(side='left')
        tk.Label(pattern_frame, text=f"{self.pattern_size[0]}×{self.pattern_size[1]}",
                font=('Microsoft YaHei UI', 9, 'bold'),
                fg='blue').pack(side='left', padx=5)

        tk.Label(pattern_frame, text="格子大小：",
                font=('Microsoft YaHei UI', 9)).pack(side='left', padx=(10,0))
        tk.Label(pattern_frame, text=f"{self.square_size}mm",
                font=('Microsoft YaHei UI', 9, 'bold'),
                fg='blue').pack(side='left', padx=5)

        tk.Button(step2_frame, text="📷 拍摄一对图像", command=self.capture_pair,
                 font=('Microsoft YaHei UI', 10), bg='#457b9d', fg='white',
                 height=2).pack(padx=10, pady=5, fill='x')

        self.capture_count_label = tk.Label(step2_frame,
                                           text="已采集：0 对",
                                           font=('Microsoft YaHei UI', 10, 'bold'),
                                           fg='green')
        self.capture_count_label.pack(pady=5)

        tk.Button(step2_frame, text="清除所有图像", command=self.clear_images,
                 font=('Microsoft YaHei UI', 9), bg='#ef476f', fg='white').pack(padx=10, pady=5, fill='x')

        # 步骤3：执行校准
        step3_frame = tk.LabelFrame(left_panel, text="步骤3：执行校准",
                                    font=('Microsoft YaHei UI', 12, 'bold'))
        step3_frame.pack(fill='x', pady=5)

        tk.Button(step3_frame, text="🔧 开始校准", command=self.run_calibration,
                 font=('Microsoft YaHei UI', 10, 'bold'), bg='#ffd60a', fg='black',
                 height=2).pack(padx=10, pady=10, fill='x')

        # 步骤4：保存结果
        step4_frame = tk.LabelFrame(left_panel, text="步骤4：保存校准结果",
                                    font=('Microsoft YaHei UI', 12, 'bold'))
        step4_frame.pack(fill='x', pady=5)

        tk.Button(step4_frame, text="💾 保存校准文件", command=self.save_calibration,
                 font=('Microsoft YaHei UI', 10), bg='#06d6a0', fg='white',
                 height=2).pack(padx=10, pady=10, fill='x')

        # 右侧：显示区域
        right_panel = tk.Frame(main_frame)
        right_panel.pack(side='right', fill='both', expand=True, padx=5)

        # 图像显示
        img_frame = tk.Frame(right_panel)
        img_frame.pack(fill='both', expand=True)

        # 左图
        left_img_frame = tk.LabelFrame(img_frame, text="左摄像头",
                                      font=('Microsoft YaHei UI', 11))
        left_img_frame.pack(side='left', fill='both', expand=True, padx=5)
        self.left_canvas = tk.Canvas(left_img_frame, bg='black', width=560, height=420)
        self.left_canvas.pack()

        # 右图
        right_img_frame = tk.LabelFrame(img_frame, text="右摄像头",
                                       font=('Microsoft YaHei UI', 11))
        right_img_frame.pack(side='left', fill='both', expand=True, padx=5)
        self.right_canvas = tk.Canvas(right_img_frame, bg='black', width=560, height=420)
        self.right_canvas.pack()

        # 日志区域
        log_frame = tk.LabelFrame(right_panel, text="校准日志",
                                 font=('Microsoft YaHei UI', 11))
        log_frame.pack(fill='x', pady=(10,0))

        self.log_text = tk.Text(log_frame, height=12, font=('Consolas', 9))
        self.log_text.pack(padx=5, pady=5, fill='x')

        # 初始说明
        self.log("="*80)
        self.log("双摄像头立体校准工具")
        self.log("="*80)
        self.log("\n使用说明：")
        self.log("1. 打印9×6棋盘格标定板（每个格子30mm）")
        self.log("2. 点击'连接摄像头'连接双摄像头")
        self.log("3. 将标定板放在不同位置、不同角度，点击'拍摄一对图像'")
        self.log("4. 采集20-30对图像（越多越好）")
        self.log("5. 点击'开始校准'进行立体校准")
        self.log("6. 校准完成后点击'保存校准文件'")
        self.log("\n重要提示：")
        self.log("- 标定板需要覆盖整个视野的不同区域")
        self.log("- 包括不同距离（近、中、远）")
        self.log("- 包括不同倾斜角度")
        self.log("- 确保左右摄像头都能清晰看到棋盘格")
        self.log("="*80 + "\n")

    def log(self, msg):
        """添加日志"""
        self.log_text.insert('end', msg + '\n')
        self.log_text.see('end')
        self.root.update()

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

            self.log("✅ 摄像头连接成功！")
            self.log("现在可以开始采集标定图像了")

            # 启动预览
            self.update_preview()

        except Exception as e:
            self.log(f"❌ 连接失败: {e}")
            messagebox.showerror("错误", str(e))

    def update_preview(self):
        """更新预览"""
        if not self.left_cap or not self.right_cap:
            return

        try:
            # 丢弃旧帧
            for _ in range(2):
                self.left_cap.grab()
                self.right_cap.grab()

            ret_left, left = self.left_cap.retrieve()
            ret_right, right = self.right_cap.retrieve()

            if ret_left and ret_right:
                # 缩放
                left_small = cv2.resize(left, (560, 420))
                right_small = cv2.resize(right, (560, 420))

                # 显示
                self.show_image(self.left_canvas, left_small)
                self.show_image(self.right_canvas, right_small)

            # 继续更新
            self.root.after(100, self.update_preview)

        except:
            pass

    def show_image(self, canvas, img):
        """显示图像"""
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if len(img.shape) == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        img_pil = Image.fromarray(img_rgb)
        photo = ImageTk.PhotoImage(image=img_pil)

        canvas.delete('all')
        canvas.create_image(280, 210, image=photo)
        canvas.image = photo

    def capture_pair(self):
        """拍摄一对图像"""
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

            # 转灰度
            left_gray = cv2.cvtColor(left, cv2.COLOR_BGR2GRAY)
            right_gray = cv2.cvtColor(right, cv2.COLOR_BGR2GRAY)

            # 检测棋盘格角点
            self.log(f"\n正在检测棋盘格角点...")

            ret_left, corners_left = cv2.findChessboardCorners(
                left_gray, self.pattern_size,
                cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE
            )

            ret_right, corners_right = cv2.findChessboardCorners(
                right_gray, self.pattern_size,
                cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE
            )

            if not ret_left or not ret_right:
                self.log("❌ 未检测到棋盘格！请确保：")
                self.log("   - 棋盘格完全在画面内")
                self.log("   - 棋盘格对焦清晰")
                self.log("   - 光照充足")
                messagebox.showerror("错误", "未检测到棋盘格！\n请调整棋盘格位置和角度")
                return

            # 亚像素精确化
            criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)
            corners_left = cv2.cornerSubPix(left_gray, corners_left, (11, 11), (-1, -1), criteria)
            corners_right = cv2.cornerSubPix(right_gray, corners_right, (11, 11), (-1, -1), criteria)

            # 生成3D点
            objp = np.zeros((self.pattern_size[0] * self.pattern_size[1], 3), np.float32)
            objp[:, :2] = np.mgrid[0:self.pattern_size[0], 0:self.pattern_size[1]].T.reshape(-1, 2)
            objp *= self.square_size

            # 保存
            self.image_pairs.append((left_gray.copy(), right_gray.copy()))
            self.image_points_left.append(corners_left)
            self.image_points_right.append(corners_right)
            self.object_points.append(objp)

            # 绘制角点
            left_with_corners = cv2.cvtColor(left_gray, cv2.COLOR_GRAY2BGR)
            right_with_corners = cv2.cvtColor(right_gray, cv2.COLOR_GRAY2BGR)

            cv2.drawChessboardCorners(left_with_corners, self.pattern_size, corners_left, True)
            cv2.drawChessboardCorners(right_with_corners, self.pattern_size, corners_right, True)

            # 显示
            self.show_image(self.left_canvas, cv2.resize(left_with_corners, (560, 420)))
            self.show_image(self.right_canvas, cv2.resize(right_with_corners, (560, 420)))

            # 更新计数
            count = len(self.image_pairs)
            self.capture_count_label.config(text=f"已采集：{count} 对")

            self.log(f"✅ 第 {count} 对图像采集成功！")

            if count >= 20:
                self.log(f"✅ 已达到推荐数量（20对），可以开始校准了")
            else:
                self.log(f"   还需要至少 {20 - count} 对图像")

        except Exception as e:
            self.log(f"❌ 采集失败: {e}")
            messagebox.showerror("错误", str(e))

    def clear_images(self):
        """清除所有图像"""
        if messagebox.askyesno("确认", "确定要清除所有已采集的图像吗？"):
            self.image_pairs = []
            self.image_points_left = []
            self.image_points_right = []
            self.object_points = []
            self.capture_count_label.config(text="已采集：0 对")
            self.log("🗑️ 已清除所有图像")

    def run_calibration(self):
        """执行校准"""
        if len(self.image_pairs) < 10:
            messagebox.showwarning("警告", f"图像数量不足！\n至少需要10对图像，当前只有{len(self.image_pairs)}对")
            return

        try:
            self.log("\n" + "="*80)
            self.log("开始立体校准...")
            self.log("="*80)

            img_size = self.image_pairs[0][0].shape[::-1]

            # 单目标定（左摄像头）
            self.log("\n📷 步骤1：左摄像头单目标定...")
            ret_left, K_left, dist_left, rvecs_left, tvecs_left = cv2.calibrateCamera(
                self.object_points, self.image_points_left, img_size,
                None, None
            )
            self.log(f"   左摄像头标定完成，重投影误差: {ret_left:.3f} 像素")

            # 单目标定（右摄像头）
            self.log("\n📷 步骤2：右摄像头单目标定...")
            ret_right, K_right, dist_right, rvecs_right, tvecs_right = cv2.calibrateCamera(
                self.object_points, self.image_points_right, img_size,
                None, None
            )
            self.log(f"   右摄像头标定完成，重投影误差: {ret_right:.3f} 像素")

            # 立体标定
            self.log("\n🔧 步骤3：立体标定...")
            flags = cv2.CALIB_FIX_INTRINSIC

            criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 100, 1e-5)

            ret_stereo, K_left, dist_left, K_right, dist_right, R, T, E, F = cv2.stereoCalibrate(
                self.object_points,
                self.image_points_left,
                self.image_points_right,
                K_left, dist_left,
                K_right, dist_right,
                img_size,
                criteria=criteria,
                flags=flags
            )

            self.log(f"   立体标定完成，重投影误差: {ret_stereo:.3f} 像素")

            # 立体校正
            self.log("\n📐 步骤4：计算立体校正映射...")
            R1, R2, P1, P2, Q, roi_left, roi_right = cv2.stereoRectify(
                K_left, dist_left,
                K_right, dist_right,
                img_size, R, T,
                flags=cv2.CALIB_ZERO_DISPARITY,
                alpha=0
            )

            # 计算映射表
            map_left_x, map_left_y = cv2.initUndistortRectifyMap(
                K_left, dist_left, R1, P1, img_size, cv2.CV_32FC1
            )

            map_right_x, map_right_y = cv2.initUndistortRectifyMap(
                K_right, dist_right, R2, P2, img_size, cv2.CV_32FC1
            )

            # 保存结果
            self.calibration_result = {
                'K_left': K_left,
                'dist_left': dist_left,
                'K_right': K_right,
                'dist_right': dist_right,
                'R': R,
                'T': T,
                'E': E,
                'F': F,
                'R1': R1,
                'R2': R2,
                'P1': P1,
                'P2': P2,
                'Q': Q,
                'roi_left': roi_left,
                'roi_right': roi_right,
                'map_left_x': map_left_x,
                'map_left_y': map_left_y,
                'map_right_x': map_right_x,
                'map_right_y': map_right_y,
                'img_size': img_size,
                'baseline': abs(T[0][0]),  # 基线距离
                'focal_length': (P1[0][0] + P2[0][0]) / 2.0  # 平均焦距
            }

            # 输出结果
            self.log("\n" + "="*80)
            self.log("✅ 校准完成！")
            self.log("="*80)
            self.log(f"\n📊 校准参数：")
            self.log(f"   基线距离: {self.calibration_result['baseline']:.2f} mm")
            self.log(f"   焦距（像素）: {self.calibration_result['focal_length']:.2f}")
            self.log(f"   重投影误差: {ret_stereo:.3f} 像素")
            self.log(f"\n💡 下一步：点击'保存校准文件'保存结果")

            messagebox.showinfo("成功", f"立体校准完成！\n\n重投影误差: {ret_stereo:.3f} 像素\n\n请保存校准文件")

        except Exception as e:
            self.log(f"\n❌ 校准失败: {e}")
            import traceback
            self.log(traceback.format_exc())
            messagebox.showerror("错误", f"校准失败：\n{e}")

    def save_calibration(self):
        """保存校准结果"""
        if self.calibration_result is None:
            messagebox.showwarning("警告", "请先完成校准")
            return

        try:
            filename = filedialog.asksaveasfilename(
                defaultextension=".pkl",
                filetypes=[("Pickle文件", "*.pkl"), ("所有文件", "*.*")],
                initialfile="stereo_calibration.pkl"
            )

            if not filename:
                return

            with open(filename, 'wb') as f:
                pickle.dump(self.calibration_result, f)

            self.log(f"\n✅ 校准文件已保存: {filename}")
            self.log("\n使用方法：")
            self.log("在主程序中加载此文件，使用map矩阵对每一帧进行校正：")
            self.log("left_rectified = cv2.remap(left, map_left_x, map_left_y, cv2.INTER_LINEAR)")
            self.log("right_rectified = cv2.remap(right, map_right_x, map_right_y, cv2.INTER_LINEAR)")

            messagebox.showinfo("成功", f"校准文件已保存！\n\n{filename}\n\n现在可以在主程序中使用此校准文件")

        except Exception as e:
            self.log(f"❌ 保存失败: {e}")
            messagebox.showerror("错误", str(e))


def main():
    root = tk.Tk()
    app = StereoCalibrationTool(root)
    root.mainloop()


if __name__ == '__main__':
    main()
