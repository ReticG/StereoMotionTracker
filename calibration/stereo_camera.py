#!/usr/bin/env python3
import cv2
import threading
import time
import os
import numpy as np

# 彻底禁用图形相关功能
os.environ['OPENCV_VIDEOIO_DEBUG'] = '0'
os.environ['OPENCV_LOG_LEVEL'] = 'ERROR'

class StereoCamera:
    """双摄像头类（WSL无头模式优化版）"""
    
    def __init__(self, left_url=None, right_url=None):
        from camera_config import LEFT_CAMERA_URL, RIGHT_CAMERA_URL
        self.left_url = left_url or LEFT_CAMERA_URL
        self.right_url = right_url or RIGHT_CAMERA_URL
        self.left_frame = None
        self.right_frame = None
        self.running = False
        self.left_cap = None
        self.right_cap = None
        self.frame_count = 0
        self.lock = threading.Lock()
        
    def start(self):
        """启动双摄像头"""
        print("启动双摄像头...")
        
        self.running = True
        self.left_cap = cv2.VideoCapture(self.left_url)
        self.right_cap = cv2.VideoCapture(self.right_url)
        
        # 设置摄像头参数以减少延迟
        self.left_cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        self.right_cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        self.left_cap.set(cv2.CAP_PROP_FPS, 15)
        self.right_cap.set(cv2.CAP_PROP_FPS, 15)
        
        # 启动读取线程
        self.left_thread = threading.Thread(target=self._update_left)
        self.right_thread = threading.Thread(target=self._update_right)
        self.left_thread.daemon = True
        self.right_thread.daemon = True
        self.left_thread.start()
        self.right_thread.start()
        
        # 等待第一帧数据
        time.sleep(1)
        print("双摄像头启动完成")
        
    def _update_left(self):
        """更新左摄像头帧"""
        while self.running:
            ret, frame = self.left_cap.read()
            if ret and frame is not None:
                with self.lock:
                    self.left_frame = frame
                    self.frame_count += 0.5
    
    def _update_right(self):
        """更新右摄像头帧"""
        while self.running:
            ret, frame = self.right_cap.read()
            if ret and frame is not None:
                with self.lock:
                    self.right_frame = frame
                    self.frame_count += 0.5
    
    def get_frames(self):
        """获取当前帧对"""
        with self.lock:
            return self.left_frame, self.right_frame
    
    def save_current_frames(self, left_path='left_frame.jpg', right_path='right_frame.jpg'):
        """保存当前帧到文件"""
        left_frame, right_frame = self.get_frames()
        if left_frame is not None:
            cv2.imwrite(left_path, left_frame)
            print(f"左帧保存为: {left_path}")
        if right_frame is not None:
            cv2.imwrite(right_path, right_frame)
            print(f"右帧保存为: {right_path}")
    
    def get_frame_count(self):
        """获取总帧数（估算）"""
        return int(self.frame_count)
    
    def stop(self):
        """停止摄像头"""
        print("停止双摄像头...")
        self.running = False
        time.sleep(0.2)  # 给线程时间退出
        
        if self.left_cap and self.left_cap.isOpened():
            self.left_cap.release()
        if self.right_cap and self.right_cap.isOpened():
            self.right_cap.release()
        print("双摄像头已停止")

if __name__ == "__main__":
    # 测试代码
    cam = StereoCamera()
    try:
        cam.start()
        time.sleep(3)  # 运行3秒
        print(f"捕获帧数: {cam.get_frame_count()}")
        cam.save_current_frames()
    finally:
        cam.stop()
