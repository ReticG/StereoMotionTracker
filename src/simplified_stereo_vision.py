#!/usr/bin/env python3
"""
简化立体视觉系统
- 跳过精密校准，使用默认参数
- 基于已知硬件配置估算深度
- 适用于海上障碍物检测场景
"""

import cv2
import numpy as np
import time
from dataclasses import dataclass
from typing import Tuple, Optional, List
from camera_config import LEFT_CAMERA_URL, RIGHT_CAMERA_URL

@dataclass
class StereoConfig:
    """简化立体视觉配置参数"""
    baseline: float = 850.0  # mm 基线距离
    focal_length: float = 800.0  # 像素 估算焦距
    principal_point: Tuple[float, float] = (960.0, 540.0)  # 图像中心点
    image_width: int = 1920
    image_height: int = 1080
    max_disparity: int = 64  # 最大视差
    min_disparity: int = 8   # 最小视差

@dataclass
class DetectedObject:
    """检测到的物体信息"""
    x: int
    y: int
    width: int
    height: int
    depth: float  # 距离(米)
    confidence: float
    velocity: Optional[Tuple[float, float]] = None  # (vx, vy) m/s
    direction: Optional[float] = None  # 运动方向角度(度)

class SimplifiedStereoVision:
    """简化立体视觉系统"""

    def __init__(self, config: StereoConfig = None):
        self.config = config or StereoConfig()
        self.left_cap = None
        self.right_cap = None

        # 立体匹配器
        self.stereo_matcher = cv2.StereoBM_create(
            numDisparities=self.config.max_disparity,
            blockSize=15
        )

        # 优化立体匹配参数
        self.stereo_matcher.setMinDisparity(self.config.min_disparity)
        self.stereo_matcher.setPreFilterType(cv2.STEREO_BM_PREFILTER_NORMALIZED_RESPONSE)
        self.stereo_matcher.setPreFilterSize(9)
        self.stereo_matcher.setPreFilterCap(31)
        self.stereo_matcher.setTextureThreshold(31)
        self.stereo_matcher.setUniquenessRatio(25)
        self.stereo_matcher.setSpeckleRange(32)
        self.stereo_matcher.setSpeckleWindowSize(100)

        print("🎯 简化立体视觉系统初始化")
        print(f"基线距离: {self.config.baseline}mm")
        print(f"估算焦距: {self.config.focal_length}像素")

    def initialize_cameras(self) -> bool:
        """初始化双摄像头"""
        print("初始化双摄像头...")

        self.left_cap = cv2.VideoCapture(LEFT_CAMERA_URL)
        self.right_cap = cv2.VideoCapture(RIGHT_CAMERA_URL)

        # 设置参数
        for cap in [self.left_cap, self.right_cap]:
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            cap.set(cv2.CAP_PROP_FPS, 15)

        time.sleep(2)

        # 测试连接
        ret_left, _ = self.left_cap.read()
        ret_right, _ = self.right_cap.read()

        if ret_left and ret_right:
            print("✅ 双摄像头初始化成功")
            return True
        else:
            print("❌ 摄像头初始化失败")
            return False

    def capture_stereo_pair(self) -> Tuple[Optional[np.ndarray], Optional[np.ndarray]]:
        """采集立体图像对"""
        if not self.left_cap or not self.right_cap:
            return None, None

        ret_left, left_frame = self.left_cap.read()
        ret_right, right_frame = self.right_cap.read()

        if ret_left and ret_right:
            return left_frame, right_frame
        return None, None

    def compute_disparity(self, left_img: np.ndarray, right_img: np.ndarray) -> np.ndarray:
        """计算视差图"""
        # 转换为灰度图
        left_gray = cv2.cvtColor(left_img, cv2.COLOR_BGR2GRAY)
        right_gray = cv2.cvtColor(right_img, cv2.COLOR_BGR2GRAY)

        # 计算视差
        disparity = self.stereo_matcher.compute(left_gray, right_gray)

        # 标准化视差图
        disparity = disparity.astype(np.float32) / 16.0

        return disparity

    def disparity_to_depth(self, disparity: np.ndarray) -> np.ndarray:
        """将视差转换为深度(米)"""
        # 避免除零错误
        disparity = np.where(disparity > 0, disparity, 0.1)

        # 深度计算公式: depth = (baseline * focal_length) / disparity
        depth = (self.config.baseline * self.config.focal_length) / (disparity * 1000)  # 转换为米

        # 限制合理的深度范围 (5m-200m)
        depth = np.clip(depth, 5.0, 200.0)

        return depth

    def get_object_depth(self, disparity: np.ndarray, x: int, y: int, width: int, height: int) -> float:
        """获取物体区域的平均深度"""
        # 提取物体区域的视差
        roi_disparity = disparity[y:y+height, x:x+width]

        # 过滤无效视差
        valid_disparity = roi_disparity[roi_disparity > self.config.min_disparity]

        if len(valid_disparity) == 0:
            return 100.0  # 默认距离

        # 使用中位数减少噪声影响
        median_disparity = np.median(valid_disparity)

        # 转换为深度
        depth = (self.config.baseline * self.config.focal_length) / (median_disparity * 1000)

        return max(5.0, min(200.0, depth))  # 限制在5-200米范围内

    def create_depth_visualization(self, depth_map: np.ndarray) -> np.ndarray:
        """创建深度图可视化"""
        # 处理无效深度值
        valid_depth = depth_map.copy()
        valid_depth[valid_depth <= 0] = np.nan
        valid_depth[valid_depth > 200] = np.nan

        # 获取有效深度范围
        valid_mask = ~np.isnan(valid_depth)
        if np.any(valid_mask):
            min_depth = np.nanmin(valid_depth)
            max_depth = np.nanmax(valid_depth)

            # 标准化到0-255范围
            normalized_depth = np.zeros_like(depth_map, dtype=np.uint8)
            if max_depth > min_depth:
                valid_normalized = ((valid_depth[valid_mask] - min_depth) / (max_depth - min_depth) * 255).astype(np.uint8)
                normalized_depth[valid_mask] = valid_normalized
        else:
            # 如果没有有效深度，创建黑色图像
            normalized_depth = np.zeros_like(depth_map, dtype=np.uint8)

        # 应用色彩映射
        colored_depth = cv2.applyColorMap(normalized_depth, cv2.COLORMAP_JET)

        # 将无效区域设为黑色
        invalid_mask = ~valid_mask
        colored_depth[invalid_mask] = [0, 0, 0]

        return colored_depth

    def process_frame(self, left_img: np.ndarray, right_img: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """处理单帧立体图像"""
        # 计算视差
        disparity = self.compute_disparity(left_img, right_img)

        # 转换为深度
        depth_map = self.disparity_to_depth(disparity)

        # 创建可视化
        depth_vis = self.create_depth_visualization(depth_map)

        return depth_map, depth_vis

    def cleanup(self):
        """清理资源"""
        if self.left_cap:
            self.left_cap.release()
        if self.right_cap:
            self.right_cap.release()
        print("摄像头资源已释放")

def main():
    """主函数 - 测试简化立体视觉系统"""
    print("简化立体视觉系统测试")
    print("="*50)

    stereo_system = SimplifiedStereoVision()

    if not stereo_system.initialize_cameras():
        return

    print("\n开始实时立体视觉处理...")
    print("按 Ctrl+C 退出")

    frame_count = 0
    fps_start_time = time.time()

    try:
        while True:
            # 采集立体图像对
            left_img, right_img = stereo_system.capture_stereo_pair()

            if left_img is None or right_img is None:
                continue

            start_time = time.time()

            # 处理立体图像
            depth_map, depth_vis = stereo_system.process_frame(left_img, right_img)

            processing_time = time.time() - start_time

            # 保存测试结果
            if frame_count % 30 == 0:  # 每30帧保存一次
                cv2.imwrite(f"test_left_{frame_count}.jpg", left_img)
                cv2.imwrite(f"test_right_{frame_count}.jpg", right_img)
                cv2.imwrite(f"test_depth_{frame_count}.jpg", depth_vis)

                # 输出深度统计信息
                valid_depths = depth_map[depth_map > 5]
                if len(valid_depths) > 0:
                    print(f"帧 {frame_count}: 处理时间 {processing_time:.3f}s, "
                          f"平均深度 {np.mean(valid_depths):.1f}m, "
                          f"深度范围 {np.min(valid_depths):.1f}-{np.max(valid_depths):.1f}m")

            frame_count += 1

            # 计算FPS
            if frame_count % 30 == 0:
                fps = 30 / (time.time() - fps_start_time)
                print(f"当前FPS: {fps:.1f}")
                fps_start_time = time.time()

            time.sleep(0.033)  # 约30fps

    except KeyboardInterrupt:
        print("\n程序被用户中断")
    finally:
        stereo_system.cleanup()
        print(f"总共处理 {frame_count} 帧")

if __name__ == "__main__":
    main()