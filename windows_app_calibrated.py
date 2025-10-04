#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
StereoMotion Tracker - 校准集成版 v2.4.2
- 支持加载立体校准文件
- 自动应用图像校正
- 自动IP检测功能
- 启动时自动加载校准
- 校准质量实时提示
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import cv2
import numpy as np
import time
import sys
import os
from PIL import Image, ImageTk
from threading import Thread, Event, Lock
from datetime import datetime
import json
from collections import deque
import pickle
import socket

# 检测是否为打包后的exe
if getattr(sys, 'frozen', False):
    application_path = sys._MEIPASS
else:
    application_path = os.path.dirname(os.path.abspath(__file__))

sys.path.insert(0, os.path.join(application_path, 'src'))

try:
    from yolo_detector import MarineYOLODetector
    from motion_analyzer import MotionAnalyzer
except ImportError as e:
    print(f"模块导入错误: {e}")


class DepthSmoother:
    """距离平滑滤波器"""
    def __init__(self, window_size=5):
        self.window_size = window_size
        self.history = {}

    def smooth(self, object_id, depth):
        """平滑深度值"""
        if depth <= 0 or depth > 500:
            return depth if depth > 0 else None

        if object_id not in self.history:
            self.history[object_id] = deque(maxlen=self.window_size)

        self.history[object_id].append(depth)

        if len(self.history[object_id]) >= 3:
            depths = list(self.history[object_id])
            depths_sorted = sorted(depths)
            median = depths_sorted[len(depths_sorted) // 2]

            if median > 0.5:
                valid_depths = [d for d in depths if abs(d - median) / median < 0.5]
                if valid_depths:
                    return sum(valid_depths) / len(valid_depths)

        return depth

    def clear_old_objects(self, active_ids):
        """清理不再活跃的物体"""
        old_ids = [obj_id for obj_id in self.history.keys() if obj_id not in active_ids]
        for obj_id in old_ids:
            del self.history[obj_id]


class CalibratedStereoVision:
    """支持校准的立体视觉系统"""

    def __init__(self, left_ip=None, right_ip=None):
        self.left_ip = left_ip
        self.right_ip = right_ip
        self.left_cap = None
        self.right_cap = None

        # 校准数据
        self.calibration = None
        self.is_calibrated = False

        # 默认参数（未校准时使用）
        self.baseline = 850.0  # mm
        self.focal_length = 267.0  # 像素
        self.capture_width = 640
        self.capture_height = 360

        # 立体匹配器
        self.stereo = cv2.StereoBM_create(numDisparities=128, blockSize=21)
        self.stereo.setMinDisparity(-32)
        self.stereo.setPreFilterType(cv2.STEREO_BM_PREFILTER_NORMALIZED_RESPONSE)
        self.stereo.setPreFilterSize(9)
        self.stereo.setPreFilterCap(61)
        self.stereo.setTextureThreshold(0)
        self.stereo.setUniquenessRatio(5)
        self.stereo.setSpeckleRange(32)
        self.stereo.setSpeckleWindowSize(100)

        # 缓存
        self.cached_depth = None
        self.frame_count = 0
        self.depth_skip_frames = 1

        self.last_left_img = None
        self.last_right_img = None

    @staticmethod
    def scan_cameras():
        """自动扫描局域网中的海康威视摄像头"""
        found_cameras = []

        # 快速扫描常见IP范围
        common_ranges = [
            (96, range(1, 50)),
            (96, range(220, 230)),
            (110, range(160, 180)),
            (111, range(90, 100)),
            (120, range(220, 230)),
        ]

        for third_octet, ip_range in common_ranges:
            for last_octet in ip_range:
                ip = f"169.254.{third_octet}.{last_octet}"
                if CalibratedStereoVision.check_rtsp_port(ip):
                    found_cameras.append(ip)

        return found_cameras

    @staticmethod
    def check_rtsp_port(ip, port=554, timeout=0.2):
        """检查IP的RTSP端口是否开放"""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout)
            result = sock.connect_ex((ip, port))
            sock.close()
            return result == 0
        except:
            return False

    def load_calibration(self, calibration_file):
        """加载校准文件"""
        try:
            with open(calibration_file, 'rb') as f:
                self.calibration = pickle.load(f)

            # 提取校准参数
            self.baseline = self.calibration.get('baseline', 850.0)
            self.focal_length = self.calibration.get('focal_length', 267.0)

            self.is_calibrated = True
            return True, f"校准加载成功\n基线: {self.baseline:.2f}mm\n焦距: {self.focal_length:.2f}px"

        except Exception as e:
            self.is_calibrated = False
            return False, f"校准加载失败: {e}"

    def initialize(self):
        """初始化摄像头"""
        left_url = f"rtsp://admin:gjc200205@{self.left_ip}:554/Streaming/Channels/101"
        right_url = f"rtsp://admin:gjc200205@{self.right_ip}:554/Streaming/Channels/101"

        self.left_cap = cv2.VideoCapture(left_url, cv2.CAP_FFMPEG)
        self.right_cap = cv2.VideoCapture(right_url, cv2.CAP_FFMPEG)

        for cap in [self.left_cap, self.right_cap]:
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            cap.set(cv2.CAP_PROP_FPS, 30)
            cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'H264'))

        if not self.left_cap.isOpened() or not self.right_cap.isOpened():
            return False

        return True

    def capture_and_resize(self):
        """采集并调整大小"""
        for _ in range(2):
            self.left_cap.grab()
            self.right_cap.grab()

        ret_left, left = self.left_cap.retrieve()
        ret_right, right = self.right_cap.retrieve()

        if not ret_left or not ret_right:
            return None, None

        # 缩放
        left_small = cv2.resize(left, (self.capture_width, self.capture_height))
        right_small = cv2.resize(right, (self.capture_width, self.capture_height))

        # 如果有校准数据，应用校正
        if self.is_calibrated and self.calibration:
            left_small = self.rectify_image(left_small, 'left')
            right_small = self.rectify_image(right_small, 'right')

        self.last_left_img = left_small.copy()
        self.last_right_img = right_small.copy()

        return left_small, right_small

    def rectify_image(self, img, side):
        """应用图像校正"""
        try:
            if side == 'left':
                map_x = self.calibration.get('map_left_x')
                map_y = self.calibration.get('map_left_y')
            else:
                map_x = self.calibration.get('map_right_x')
                map_y = self.calibration.get('map_right_y')

            if map_x is None or map_y is None:
                return img

            # 调整映射表大小以匹配当前图像
            if map_x.shape != img.shape[:2]:
                # 如果校准时的分辨率不同，需要缩放映射表
                h, w = img.shape[:2]
                map_x = cv2.resize(map_x, (w, h))
                map_y = cv2.resize(map_y, (w, h))

            return cv2.remap(img, map_x, map_y, cv2.INTER_LINEAR)

        except Exception as e:
            print(f"图像校正错误: {e}")
            return img

    def compute_depth(self, left_img, right_img, debug_callback=None):
        """计算深度图"""
        try:
            left_gray = cv2.cvtColor(left_img, cv2.COLOR_BGR2GRAY)
            right_gray = cv2.cvtColor(right_img, cv2.COLOR_BGR2GRAY)

            if debug_callback:
                left_mean = left_gray.mean()
                right_mean = right_gray.mean()
                left_std = left_gray.std()
                right_std = right_gray.std()
                debug_callback(f"[图像] 左-均值:{left_mean:.1f} 标准差:{left_std:.1f} | 右-均值:{right_mean:.1f} 标准差:{right_std:.1f}")

                if abs(left_mean - right_mean) > 30:
                    debug_callback("⚠️ 警告：左右图像亮度差异过大")

            # CLAHE增强
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
            left_enhanced = clahe.apply(left_gray)
            right_enhanced = clahe.apply(right_gray)

            # 计算视差
            disparity_raw = self.stereo.compute(left_enhanced, right_enhanced)
            disparity = disparity_raw.astype(np.float32) / 16.0

            # 调试输出
            valid_disp = disparity[disparity > 0]
            if len(valid_disp) > 0 and debug_callback:
                match_percent = 100 * len(valid_disp) / disparity.size
                debug_msg = f"[视差] 最小:{valid_disp.min():.2f} 最大:{valid_disp.max():.2f} 平均:{valid_disp.mean():.2f} 匹配率:{match_percent:.1f}%"
                debug_callback(debug_msg)

                if self.is_calibrated:
                    debug_callback("✅ 使用校准参数计算深度")
                else:
                    debug_callback("⚠️ 未校准模式（精度可能较低）")

            elif debug_callback:
                debug_callback("[视差] ⚠️ 无有效视差值！")

            # 转深度
            disparity_clipped = np.where(disparity > 0.5, disparity, 0.5)
            depth = (self.baseline * self.focal_length) / (disparity_clipped * 1000)
            depth = np.clip(depth, 0.3, 500.0)

            return depth

        except Exception as e:
            if debug_callback:
                debug_callback(f"❌ 深度计算错误: {e}")
            return np.ones((left_img.shape[0], left_img.shape[1]), dtype=np.float32) * 10.0

    def get_depth_smart(self, left_img, right_img, debug_callback=None):
        """智能深度获取（跳帧优化）"""
        self.frame_count += 1

        if self.frame_count % (self.depth_skip_frames + 1) == 0:
            self.cached_depth = self.compute_depth(left_img, right_img, debug_callback)

        return self.cached_depth

    def release(self):
        """释放资源"""
        if self.left_cap:
            self.left_cap.release()
        if self.right_cap:
            self.right_cap.release()


class CalibratedTrackerApp:
    """校准集成版追踪应用"""

    def __init__(self, root):
        self.root = root
        self.root.title("StereoMotion Tracker v2.4.2 (校准集成版)")

        window_width = 1200
        window_height = 800
        screen_width = root.winfo_screenwidth()
        screen_height = root.winfo_screenheight()
        x = (screen_width - window_width) // 2
        y = (screen_height - window_height) // 2
        self.root.geometry(f"{window_width}x{window_height}+{x}+{y}")

        self.root.configure(bg='#1e3c72')

        # 系统组件
        self.stereo = None
        self.yolo = None
        self.analyzer = None
        self.depth_smoother = DepthSmoother(window_size=5)
        self.camera_ips = {'left': '', 'right': ''}

        # 运行状态
        self.is_running = False
        self.stop_event = Event()
        self.frame_lock = Lock()

        # 性能统计
        self.fps_queue = deque(maxlen=30)
        self.depth_time_queue = deque(maxlen=30)

        # 配置文件
        self.config_path = os.path.join(application_path, 'config_calibrated.json')
        self.load_config()

        # 校准文件路径
        self.default_calibration_file = os.path.join(application_path, 'stereo_calibration.pkl')
        self.calibration_loaded = False

        # 创建界面
        self.create_widgets()

        # 启动时自动加载校准文件（如果存在）
        self.auto_load_calibration()

        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

    def load_config(self):
        """加载配置"""
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    self.camera_ips = config.get('camera_ips', {'left': '', 'right': ''})
            except:
                pass

    def save_config(self):
        """保存配置"""
        try:
            config = {'camera_ips': self.camera_ips}
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"配置保存失败: {e}")

    def auto_load_calibration(self):
        """启动时自动加载校准文件"""
        if not os.path.exists(self.default_calibration_file):
            self.log("⚠️  未找到校准文件，请先执行校准或手动加载")
            return

        self.log("检测到校准文件，正在自动加载...")

        # 读取校准文件检查质量
        try:
            with open(self.default_calibration_file, 'rb') as f:
                calib_data = pickle.load(f)

            reprojection_error = calib_data.get('reprojection_error', 999)
            baseline = calib_data.get('baseline', 0)
            focal_length = calib_data.get('focal_length', 0)

            # 显示校准信息
            self.log(f"校准文件信息：")
            self.log(f"  - 重投影误差: {reprojection_error:.4f} 像素")
            self.log(f"  - 基线距离: {baseline:.2f} mm")
            self.log(f"  - 焦距: {focal_length:.2f} 像素")

            # 评估质量
            if reprojection_error > 2.0:
                self.log("⚠️  警告：当前校准质量较差（重投影误差>2.0）")
                self.log("⚠️  测距结果可能不准确，建议重新校准")
                self.log("⚠️  系统将使用当前校准临时运行")
            elif reprojection_error > 1.0:
                self.log("⚠️  提示：校准质量一般（重投影误差>1.0）")
                self.log("⚠️  建议重新校准以提高精度")
            else:
                self.log("✅ 校准质量良好")

            self.calibration_loaded = True
            self.log("✅ 校准文件已自动加载")

        except Exception as e:
            self.log(f"❌ 校准文件加载失败: {e}")

    def create_widgets(self):
        """创建界面"""

        # 标题栏
        title_frame = tk.Frame(self.root, bg='#0d1b2a', height=70)
        title_frame.pack(fill='x', padx=10, pady=10)
        title_frame.pack_propagate(False)

        title_label = tk.Label(
            title_frame,
            text="StereoMotion Tracker",
            font=('Microsoft YaHei UI', 22, 'bold'),
            bg='#0d1b2a',
            fg='#00ff00'
        )
        title_label.pack(side='left', padx=20, pady=15)

        subtitle_label = tk.Label(
            title_frame,
            text="v2.4.2 | 校准集成版 | 自动加载",
            font=('Microsoft YaHei UI', 11),
            bg='#0d1b2a',
            fg='#a8dadc'
        )
        subtitle_label.pack(side='left', padx=10, pady=15)

        # 控制面板
        control_frame = tk.Frame(self.root, bg='#2a5298', height=90)
        control_frame.pack(fill='x', padx=10, pady=5)
        control_frame.pack_propagate(False)

        # 配置IP按钮
        self.config_btn = tk.Button(
            control_frame,
            text="⚙️ 配置IP",
            font=('Microsoft YaHei UI', 10, 'bold'),
            bg='#457b9d',
            fg='white',
            command=self.config_camera_ips,
            width=12,
            height=2
        )
        self.config_btn.pack(side='left', padx=10, pady=15)

        # 加载校准按钮
        self.load_calib_btn = tk.Button(
            control_frame,
            text="📂 加载校准",
            font=('Microsoft YaHei UI', 10, 'bold'),
            bg='#ffd60a',
            fg='black',
            command=self.load_calibration_file,
            width=12,
            height=2
        )
        self.load_calib_btn.pack(side='left', padx=10, pady=15)

        # 初始化按钮
        self.init_btn = tk.Button(
            control_frame,
            text="🚀 初始化",
            font=('Microsoft YaHei UI', 10, 'bold'),
            bg='#457b9d',
            fg='white',
            command=self.initialize_system,
            width=12,
            height=2,
            state='disabled'
        )
        self.init_btn.pack(side='left', padx=10, pady=15)

        # 启动按钮
        self.start_btn = tk.Button(
            control_frame,
            text="▶️ 启动",
            font=('Microsoft YaHei UI', 10, 'bold'),
            bg='#06d6a0',
            fg='white',
            command=self.toggle_detection,
            width=12,
            height=2,
            state='disabled'
        )
        self.start_btn.pack(side='left', padx=10, pady=15)

        # 状态标签
        self.status_label = tk.Label(
            control_frame,
            text="状态: 请配置双摄像头IP",
            font=('Microsoft YaHei UI', 10, 'bold'),
            bg='#2a5298',
            fg='#ffd700'
        )
        self.status_label.pack(side='left', padx=20, pady=15)

        # 主内容区
        content_frame = tk.Frame(self.root, bg='#1e3c72')
        content_frame.pack(fill='both', expand=True, padx=10, pady=5)

        # 左侧：视频显示
        left_frame = tk.Frame(content_frame, bg='#0d1b2a', relief='ridge', bd=2)
        left_frame.pack(side='left', fill='both', expand=True, padx=(0, 5))

        video_title = tk.Label(
            left_frame,
            text="📹 实时检测视频",
            font=('Microsoft YaHei UI', 13, 'bold'),
            bg='#0d1b2a',
            fg='#00ff00'
        )
        video_title.pack(pady=10)

        # 视频画布
        self.video_canvas = tk.Canvas(left_frame, bg='black', width=640, height=360)
        self.video_canvas.pack(padx=10, pady=10, fill='both', expand=True)

        self.video_canvas.create_text(
            320, 180,
            text="等待启动...\n校准集成版",
            font=('Microsoft YaHei UI', 14),
            fill='white',
            tags='hint'
        )

        # 统计面板
        stats_frame = tk.Frame(left_frame, bg='#1a2332', height=50)
        stats_frame.pack(fill='x', padx=10, pady=10)
        stats_frame.pack_propagate(False)

        self.fps_label = tk.Label(stats_frame, text="FPS: 0.0",
                                 font=('Microsoft YaHei UI', 10, 'bold'),
                                 bg='#1a2332', fg='#00ff00')
        self.fps_label.pack(side='left', padx=20, pady=10)

        self.depth_label = tk.Label(stats_frame, text="深度: 0ms",
                                   font=('Microsoft YaHei UI', 10, 'bold'),
                                   bg='#1a2332', fg='#00ffff')
        self.depth_label.pack(side='left', padx=20, pady=10)

        self.yolo_label = tk.Label(stats_frame, text="YOLO: 0ms",
                                  font=('Microsoft YaHei UI', 10, 'bold'),
                                  bg='#1a2332', fg='#ffff00')
        self.yolo_label.pack(side='left', padx=20, pady=10)

        self.count_label = tk.Label(stats_frame, text="检测: 0个",
                                   font=('Microsoft YaHei UI', 10, 'bold'),
                                   bg='#1a2332', fg='#ffd700')
        self.count_label.pack(side='left', padx=20, pady=10)

        # 运动信息面板
        motion_frame = tk.Frame(left_frame, bg='#0d1b2a', relief='ridge', bd=2)
        motion_frame.pack(fill='both', padx=10, pady=(0, 10), expand=True)

        motion_title = tk.Label(
            motion_frame,
            text="🚀 物体运动信息",
            font=('Microsoft YaHei UI', 12, 'bold'),
            bg='#0d1b2a',
            fg='#00ffff'
        )
        motion_title.pack(pady=5)

        self.motion_text = scrolledtext.ScrolledText(
            motion_frame,
            font=('Consolas', 9),
            bg='#1a2332',
            fg='#ffffff',
            wrap='word',
            height=15
        )
        self.motion_text.pack(padx=5, pady=5, fill='both', expand=True)

        self.motion_text.tag_config('header', foreground='#00ffff', font=('Consolas', 9, 'bold'))
        self.motion_text.tag_config('speed', foreground='#00ff00', font=('Consolas', 9, 'bold'))
        self.motion_text.tag_config('direction', foreground='#ffff00', font=('Consolas', 9, 'bold'))
        self.motion_text.tag_config('distance', foreground='#ff8800', font=('Consolas', 9, 'bold'))

        # 右侧：信息显示
        right_frame = tk.Frame(content_frame, bg='#0d1b2a', relief='ridge', bd=2, width=400)
        right_frame.pack(side='right', fill='both', padx=(5, 0))
        right_frame.pack_propagate(False)

        info_title = tk.Label(
            right_frame,
            text="🎯 检测物体信息",
            font=('Microsoft YaHei UI', 13, 'bold'),
            bg='#0d1b2a',
            fg='#ffd700'
        )
        info_title.pack(pady=10)

        self.info_text = scrolledtext.ScrolledText(
            right_frame,
            font=('Consolas', 9),
            bg='#1a2332',
            fg='#ffffff',
            wrap='word',
            height=25
        )
        self.info_text.pack(padx=10, pady=10, fill='both', expand=True)

        self.info_text.tag_config('critical', foreground='#ff4444', font=('Consolas', 9, 'bold'))
        self.info_text.tag_config('warning', foreground='#ffa500', font=('Consolas', 9, 'bold'))
        self.info_text.tag_config('safe', foreground='#00ff00', font=('Consolas', 9, 'bold'))
        self.info_text.tag_config('title', foreground='#00ffff', font=('Consolas', 10, 'bold'))

        # 日志区
        log_title = tk.Label(
            right_frame,
            text="📋 系统日志",
            font=('Microsoft YaHei UI', 11, 'bold'),
            bg='#0d1b2a',
            fg='#a8dadc'
        )
        log_title.pack(pady=(10, 5))

        self.log_text = scrolledtext.ScrolledText(
            right_frame,
            font=('Consolas', 8),
            bg='#1a2332',
            fg='#a8dadc',
            height=8
        )
        self.log_text.pack(padx=10, pady=(0, 10), fill='x')

        self.log("系统启动成功 - v2.4.0 校准集成版")
        self.log("✓ 支持加载立体校准文件")
        self.log("✓ 自动应用图像校正")
        self.log("💡 建议：先进行立体校准以获得最佳精度")

    def log(self, message):
        """添加日志"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.insert('end', f"[{timestamp}] {message}\n")
        self.log_text.see('end')
        self.root.update()

    def config_camera_ips(self):
        """配置摄像头IP"""
        dialog = tk.Toplevel(self.root)
        dialog.title("配置双摄像头IP")
        dialog.geometry("500x350")
        dialog.configure(bg='#2a5298')
        dialog.transient(self.root)
        dialog.grab_set()

        tk.Label(dialog, text="双摄像头IP地址:",
                font=('Microsoft YaHei UI', 12, 'bold'),
                bg='#2a5298', fg='white').pack(pady=20)

        # 自动扫描按钮
        scan_frame = tk.Frame(dialog, bg='#2a5298')
        scan_frame.pack(pady=5)

        def auto_scan():
            scan_btn.config(state='disabled', text='🔍 扫描中...')
            dialog.update()

            self.log("正在扫描局域网中的海康威视摄像头...")
            cameras = CalibratedStereoVision.scan_cameras()

            if len(cameras) == 0:
                messagebox.showerror("错误", "未找到任何摄像头！\n\n请检查：\n1. 摄像头是否通电\n2. 网线是否连接\n3. 网络适配器是否正常")
                self.log("❌ 未找到摄像头")
            elif len(cameras) == 1:
                messagebox.showwarning("警告", f"只找到1个摄像头\n\nIP: {cameras[0]}\n\n需要2个摄像头才能进行立体视觉")
                self.log(f"⚠️  只找到1个摄像头: {cameras[0]}")
            elif len(cameras) == 2:
                cameras.sort(reverse=True)  # 降序排列，大的在左，小的在右
                left_entry.delete(0, tk.END)
                left_entry.insert(0, cameras[0])
                right_entry.delete(0, tk.END)
                right_entry.insert(0, cameras[1])
                messagebox.showinfo("成功", f"✅ 找到2个摄像头\n\n左: {cameras[0]}\n右: {cameras[1]}\n\n如果左右分配错误，可手动调整")
                self.log(f"✅ 自动检测到摄像头: 左={cameras[0]}, 右={cameras[1]}")
            else:
                cam_list = "\n".join([f"{i+1}. {ip}" for i, ip in enumerate(cameras)])
                messagebox.showinfo("发现多个摄像头", f"找到 {len(cameras)} 个摄像头：\n\n{cam_list}\n\n已自动填入前2个，请手动选择")
                left_entry.delete(0, tk.END)
                left_entry.insert(0, cameras[0])
                right_entry.delete(0, tk.END)
                right_entry.insert(0, cameras[1])
                self.log(f"发现 {len(cameras)} 个摄像头，已填入前2个")

            scan_btn.config(state='normal', text='🔍 自动扫描')

        scan_btn = tk.Button(scan_frame, text="🔍 自动扫描", command=auto_scan,
                 font=('Microsoft YaHei UI', 10, 'bold'),
                 bg='#ffd60a', fg='black', width=20)
        scan_btn.pack()

        tk.Label(dialog, text="或手动输入IP地址:",
                font=('Microsoft YaHei UI', 9),
                bg='#2a5298', fg='#a8dadc').pack(pady=(10,5))

        left_frame = tk.Frame(dialog, bg='#2a5298')
        left_frame.pack(pady=10)

        tk.Label(left_frame, text="左摄像头:", font=('Microsoft YaHei UI', 10),
                bg='#2a5298', fg='white').pack(side='left', padx=5)
        left_entry = tk.Entry(left_frame, font=('Consolas', 10), width=25)
        left_entry.pack(side='left', padx=10)
        left_entry.insert(0, self.camera_ips.get('left', ''))

        right_frame = tk.Frame(dialog, bg='#2a5298')
        right_frame.pack(pady=10)

        tk.Label(right_frame, text="右摄像头:", font=('Microsoft YaHei UI', 10),
                bg='#2a5298', fg='white').pack(side='left', padx=5)
        right_entry = tk.Entry(right_frame, font=('Consolas', 10), width=25)
        right_entry.pack(side='left', padx=10)
        right_entry.insert(0, self.camera_ips.get('right', ''))

        tk.Label(dialog, text="示例: 169.254.120.223 和 169.254.45.160",
                font=('Microsoft YaHei UI', 9),
                bg='#2a5298', fg='#a8dadc').pack(pady=5)

        btn_frame = tk.Frame(dialog, bg='#2a5298')
        btn_frame.pack(pady=20)

        def save_ips():
            left_ip = left_entry.get().strip()
            right_ip = right_entry.get().strip()

            if not left_ip or not right_ip:
                messagebox.showwarning("警告", "请输入两个摄像头IP地址！")
                return

            self.camera_ips = {'left': left_ip, 'right': right_ip}
            self.save_config()
            self.log(f"摄像头IP已配置: 左={left_ip}, 右={right_ip}")
            self.status_label.config(text=f"状态: IP已配置")
            self.init_btn.config(state='normal')
            dialog.destroy()

        tk.Button(btn_frame, text="保存", command=save_ips,
                 font=('Microsoft YaHei UI', 10, 'bold'),
                 bg='#06d6a0', fg='white', width=10).pack(side='left', padx=10)
        tk.Button(btn_frame, text="取消", command=dialog.destroy,
                 font=('Microsoft YaHei UI', 10, 'bold'),
                 bg='#ef476f', fg='white', width=10).pack(side='left', padx=10)

    def load_calibration_file(self):
        """加载校准文件"""
        filename = filedialog.askopenfilename(
            title="选择校准文件",
            filetypes=[("Pickle文件", "*.pkl"), ("所有文件", "*.*")],
            initialdir=application_path
        )

        if not filename:
            return

        self.log(f"正在加载校准文件: {os.path.basename(filename)}")

        if self.stereo is None:
            # 如果还未初始化，先创建stereo对象
            if not self.camera_ips.get('left') or not self.camera_ips.get('right'):
                messagebox.showwarning("警告", "请先配置双摄像头IP！")
                return

            self.stereo = CalibratedStereoVision(
                self.camera_ips['left'],
                self.camera_ips['right']
            )

        success, message = self.stereo.load_calibration(filename)

        if success:
            self.log("✅ " + message)
            messagebox.showinfo("成功", message)
        else:
            self.log("❌ " + message)
            messagebox.showerror("错误", message)

    def initialize_system(self):
        """初始化系统"""
        if not self.camera_ips.get('left') or not self.camera_ips.get('right'):
            messagebox.showerror("错误", "请先配置双摄像头IP！")
            return

        self.log("开始初始化...")
        self.status_label.config(text="状态: 初始化中...")
        self.init_btn.config(state='disabled')

        Thread(target=self._init_thread, daemon=True).start()

    def _init_thread(self):
        """初始化线程"""
        try:
            # 初始化YOLO
            self.log("加载YOLO模型...")
            model_path = os.path.join(application_path, "src", "yolov8n.pt")
            if not os.path.exists(model_path):
                model_path = "yolov8n.pt"

            self.yolo = MarineYOLODetector(model_name=model_path, confidence_threshold=0.25)
            if not self.yolo.is_available():
                raise Exception("YOLO加载失败")

            self.log("✅ YOLO模型加载成功")

            # 初始化运动分析
            self.log("初始化运动分析模块...")
            self.analyzer = MotionAnalyzer()
            self.log("✅ 运动分析模块加载成功")

            # 初始化立体视觉
            self.log("初始化双摄像头立体视觉...")

            if self.stereo is None:
                self.stereo = CalibratedStereoVision(
                    self.camera_ips['left'],
                    self.camera_ips['right']
                )

            # 自动加载校准文件
            if self.calibration_loaded and os.path.exists(self.default_calibration_file):
                self.log("应用校准文件...")
                success, message = self.stereo.load_calibration(self.default_calibration_file)
                if success:
                    self.log("✅ " + message)
                else:
                    self.log("❌ " + message)

            if not self.stereo.initialize():
                raise Exception("双摄像头连接失败")

            self.log("✅ 双摄像头连接成功")

            if self.stereo.is_calibrated:
                self.log("✅ 使用校准模式运行")
                reprojection_error = self.stereo.calibration.get('reprojection_error', 0)
                if reprojection_error > 2.0:
                    self.log("⚠️  当前校准质量较差，测距可能不准确")
            else:
                self.log("⚠️ 未加载校准文件（使用默认参数）")

            self.log("✅ 系统初始化完成！")

            self.root.after(0, lambda: self.status_label.config(text="状态: 就绪"))
            self.root.after(0, lambda: self.start_btn.config(state='normal'))

        except Exception as e:
            self.log(f"❌ 初始化失败: {e}")
            self.root.after(0, lambda: messagebox.showerror("错误", str(e)))
            self.root.after(0, lambda: self.init_btn.config(state='normal'))

    def toggle_detection(self):
        """启动/停止"""
        if not self.is_running:
            self.is_running = True
            self.stop_event.clear()
            self.start_btn.config(text="⏸️ 停止", bg='#ef476f')
            self.status_label.config(text="状态: 运行中")
            self.log("▶️ 启动检测")
            self.video_canvas.delete('hint')

            Thread(target=self.detection_loop, daemon=True).start()
        else:
            self.is_running = False
            self.stop_event.set()
            self.start_btn.config(text="▶️ 启动", bg='#06d6a0')
            self.status_label.config(text="状态: 已停止")
            self.log("⏸️ 停止检测")

    def detection_loop(self):
        """检测主循环"""
        consecutive_errors = 0
        max_consecutive_errors = 15

        while self.is_running and not self.stop_event.is_set():
            try:
                loop_start = time.time()

                # 采集并缩放
                left_img, right_img = self.stereo.capture_and_resize()
                if left_img is None or right_img is None:
                    time.sleep(0.01)
                    continue

                # 智能深度计算
                depth_start = time.time()
                depth_map = self.stereo.get_depth_smart(left_img, right_img, debug_callback=self.log)
                depth_time = (time.time() - depth_start) * 1000

                if depth_map is None:
                    time.sleep(0.01)
                    continue

                # YOLO检测
                yolo_start = time.time()
                detections = self.yolo.detect_objects(left_img, depth_map)
                yolo_time = (time.time() - yolo_start) * 1000

                # 限制检测数量
                max_detections = 15
                if len(detections) > max_detections:
                    detections = sorted(detections, key=lambda d: d.depth)[:max_detections]

                # 距离平滑
                for i, det in enumerate(detections):
                    try:
                        smoothed_depth = self.depth_smoother.smooth(i, det.depth)
                        if smoothed_depth is not None:
                            det.depth = smoothed_depth
                    except:
                        pass

                active_ids = list(range(len(detections)))
                self.depth_smoother.clear_old_objects(active_ids)

                # 运动分析
                motion_objects = [(det.x, det.y, det.width, det.height, det.depth)
                                 for det in detections]
                motion_dict = self.analyzer.track_objects(motion_objects, time.time())

                motion_data = []
                for obj_id in sorted(motion_dict.keys()):
                    motion_data.append(motion_dict[obj_id])

                # 绘制结果
                result_img = self.draw_detections(left_img, detections, motion_data)

                # FPS
                fps = 1.0 / (time.time() - loop_start)

                # 更新界面
                self.root.after(0, lambda f=result_img, d=detections, m=motion_data,
                               fps_val=fps, dt=depth_time, yt=yolo_time:
                               self.update_display(f, d, m, fps_val, dt, yt))

                consecutive_errors = 0

            except Exception as e:
                consecutive_errors += 1
                self.log(f"检测错误 ({consecutive_errors}/{max_consecutive_errors}): {e}")

                if consecutive_errors >= max_consecutive_errors:
                    self.log("连续错误过多，停止检测")
                    self.root.after(0, self.toggle_detection)
                    break

                time.sleep(0.1)

    def draw_detections(self, img, detections, motion_data):
        """绘制检测结果"""
        result = img.copy()

        for i, det in enumerate(detections):
            x, y, w, h = det.x, det.y, det.width, det.height

            if det.depth < 20:
                color = (0, 0, 255)
            elif det.depth < 50:
                color = (0, 165, 255)
            else:
                color = (0, 255, 0)

            cv2.rectangle(result, (x, y), (x+w, y+h), color, 2)
            cv2.putText(result, det.class_name.upper(), (x, y-5),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

            cv2.putText(result, f"{det.depth:.1f}m", (x, y+h+15),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)

            if i < len(motion_data):
                motion = motion_data[i]
                if 'speed' in motion:
                    speed = motion['speed']
                    if speed > 0.05:
                        cv2.putText(result, f"{speed:.2f}m/s", (x, y+h+30),
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1)

        return result

    def update_display(self, frame, detections, motion_data, fps, depth_time, yolo_time):
        """更新显示"""
        try:
            # 更新视频
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(frame_rgb)
            photo = ImageTk.PhotoImage(image=img)

            self.video_canvas.delete('all')
            self.video_canvas.create_image(320, 180, image=photo, anchor='center')
            self.video_canvas.image = photo

            # 更新统计
            self.fps_label.config(text=f"FPS: {fps:.1f}")
            self.depth_label.config(text=f"深度: {depth_time:.0f}ms")
            self.yolo_label.config(text=f"YOLO: {yolo_time:.0f}ms")
            self.count_label.config(text=f"检测: {len(detections)}个")

            # 更新检测信息
            self.info_text.delete('1.0', 'end')

            if len(detections) == 0:
                self.info_text.insert('end', "未检测到物体\n\n", 'title')
            else:
                self.info_text.insert('end', f"检测到 {len(detections)} 个物体:\n\n", 'title')

                for i, det in enumerate(detections):
                    if det.depth < 20:
                        risk, tag = "CRITICAL", 'critical'
                    elif det.depth < 50:
                        risk, tag = "WARNING", 'warning'
                    else:
                        risk, tag = "SAFE", 'safe'

                    self.info_text.insert('end', f"━━━━━━━━━━━━━━━━━\n")
                    self.info_text.insert('end', f"物体 #{i+1}\n", 'title')
                    self.info_text.insert('end', f"类别: {det.class_name.upper()}\n")
                    self.info_text.insert('end', f"置信度: {det.confidence:.2f}\n")
                    self.info_text.insert('end', f"距离: {det.depth:.1f}m\n")
                    self.info_text.insert('end', f"风险: {risk}\n", tag)
                    self.info_text.insert('end', f"\n")

            # 更新运动信息
            self.motion_text.delete('1.0', 'end')

            if len(detections) == 0:
                self.motion_text.insert('end', "未检测到物体\n", 'header')
            else:
                self.motion_text.insert('end', f"运动追踪 ({len(detections)}个物体):\n\n", 'header')

                for i, det in enumerate(detections):
                    self.motion_text.insert('end', f"【物体 #{i+1} - {det.class_name.upper()}】\n", 'header')

                    if i < len(motion_data):
                        motion = motion_data[i]
                        if 'velocity_3d' in motion and motion['velocity_3d'] is not None:
                            vx, vy, vz = motion['velocity_3d']
                            speed = np.sqrt(vx**2 + vy**2 + vz**2)
                            direction = motion.get('direction_2d', 0)
                            travel_dist = motion.get('travel_distance', 0.0)

                            self.motion_text.insert('end', f"  移动速度: ", 'header')
                            self.motion_text.insert('end', f"{speed:.2f} m/s\n", 'speed')

                            self.motion_text.insert('end', f"  移动方向: ", 'header')
                            self.motion_text.insert('end', f"{direction:.0f}°\n", 'direction')

                            if travel_dist > 0:
                                self.motion_text.insert('end', f"  移动距离: ", 'header')
                                self.motion_text.insert('end', f"{travel_dist:.2f} m\n", 'distance')
                        else:
                            self.motion_text.insert('end', f"  状态: 跟踪中...\n")
                    else:
                        self.motion_text.insert('end', f"  状态: 未追踪\n")

                    self.motion_text.insert('end', f"\n")

        except Exception as e:
            print(f"更新显示错误: {e}")

    def on_closing(self):
        """关闭"""
        if self.is_running:
            if messagebox.askokcancel("退出", "确定退出吗？"):
                self.is_running = False
                self.stop_event.set()
                if self.stereo:
                    self.stereo.release()
                time.sleep(0.3)
                self.root.destroy()
        else:
            if self.stereo:
                self.stereo.release()
            self.root.destroy()


def main():
    root = tk.Tk()
    app = CalibratedTrackerApp(root)
    root.mainloop()


if __name__ == '__main__':
    main()
