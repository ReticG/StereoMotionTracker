#!/usr/bin/env python3
"""
障碍物检测模块
- 集成目标检测算法
- 结合立体视觉深度信息
- 专门针对海上障碍物场景优化
"""

import cv2
import numpy as np
import time
from typing import List, Tuple, Dict, Optional
from dataclasses import dataclass

@dataclass
class DetectedObstacle:
    """检测到的障碍物"""
    id: int
    x: int
    y: int
    width: int
    height: int
    depth: float  # 距离(米)
    confidence: float
    object_type: str  # 物体类型
    velocity: Optional[Tuple[float, float, float]] = None
    direction: Optional[float] = None
    risk_level: float = 0.0

class MarineObstacleDetector:
    """海上障碍物检测器"""

    def __init__(self):
        # 海上障碍物类别定义
        self.marine_objects = {
            'ship': '船只',
            'boat': '小船',
            'buoy': '浮标',
            'container': '集装箱',
            'debris': '漂浮物',
            'unknown': '未知物体'
        }

        # 初始化背景减除器
        self.bg_subtractor = cv2.createBackgroundSubtractorMOG2(
            detectShadows=True,
            varThreshold=50
        )

        # 形态学操作核
        self.morphology_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))

        # 检测参数
        self.min_contour_area = 500  # 最小轮廓面积
        self.max_contour_area = 50000  # 最大轮廓面积
        self.min_aspect_ratio = 0.2  # 最小宽高比
        self.max_aspect_ratio = 5.0  # 最大宽高比

        print("🚢 海上障碍物检测器初始化")

    def preprocess_frame(self, frame: np.ndarray) -> np.ndarray:
        """预处理帧图像"""
        # 高斯模糊减少噪声
        blurred = cv2.GaussianBlur(frame, (5, 5), 0)

        # 增强对比度
        lab = cv2.cvtColor(blurred, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        l = clahe.apply(l)
        enhanced = cv2.merge([l, a, b])
        enhanced = cv2.cvtColor(enhanced, cv2.COLOR_LAB2BGR)

        return enhanced

    def detect_moving_objects(self, frame: np.ndarray) -> List[Tuple[int, int, int, int]]:
        """使用背景减除检测移动物体"""
        # 应用背景减除
        fg_mask = self.bg_subtractor.apply(frame)

        # 形态学操作去除噪声
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_CLOSE, self.morphology_kernel)
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_OPEN, self.morphology_kernel)

        # 查找轮廓
        contours, _ = cv2.findContours(fg_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        detected_objects = []

        for contour in contours:
            area = cv2.contourArea(contour)

            # 过滤太小或太大的轮廓
            if area < self.min_contour_area or area > self.max_contour_area:
                continue

            # 获取边界框
            x, y, w, h = cv2.boundingRect(contour)

            # 过滤不合理的宽高比
            aspect_ratio = w / h
            if aspect_ratio < self.min_aspect_ratio or aspect_ratio > self.max_aspect_ratio:
                continue

            detected_objects.append((x, y, w, h))

        return detected_objects

    def detect_static_objects_by_edges(self, frame: np.ndarray) -> List[Tuple[int, int, int, int]]:
        """使用边缘检测寻找静态物体"""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        # 边缘检测
        edges = cv2.Canny(gray, 50, 150)

        # 膨胀操作连接断开的边缘
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
        edges = cv2.dilate(edges, kernel, iterations=2)

        # 查找轮廓
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        detected_objects = []

        for contour in contours:
            area = cv2.contourArea(contour)

            if area < self.min_contour_area * 2:  # 静态物体要求更大面积
                continue

            x, y, w, h = cv2.boundingRect(contour)

            # 过滤边缘附近的检测（可能是边界）
            if x < 50 or y < 50 or x + w > frame.shape[1] - 50 or y + h > frame.shape[0] - 50:
                continue

            detected_objects.append((x, y, w, h))

        return detected_objects

    def classify_object_type(self, roi: np.ndarray, bbox: Tuple[int, int, int, int]) -> str:
        """简单的物体分类"""
        x, y, w, h = bbox
        aspect_ratio = w / h
        area = w * h

        # 基于形状特征的简单分类
        if aspect_ratio > 2.5:
            return 'ship'  # 长条形可能是船只
        elif 0.8 <= aspect_ratio <= 1.2:
            if area < 2000:
                return 'buoy'  # 方形小物体可能是浮标
            else:
                return 'container'  # 方形大物体可能是集装箱
        elif aspect_ratio < 0.5:
            return 'debris'  # 竖条形可能是漂浮物
        else:
            return 'boat'  # 其他形状默认为小船

    def filter_by_marine_context(self, objects: List[Tuple[int, int, int, int]],
                                frame_height: int) -> List[Tuple[int, int, int, int]]:
        """根据海上环境过滤检测结果"""
        filtered_objects = []

        for x, y, w, h in objects:
            # 过滤天空区域的检测（假设上1/3为天空）
            if y + h < frame_height * 0.3:
                continue

            # 过滤过小的远距离物体
            if y > frame_height * 0.8 and w * h < 1000:
                continue

            filtered_objects.append((x, y, w, h))

        return filtered_objects

    def detect_obstacles(self, frame: np.ndarray, depth_map: np.ndarray) -> List[DetectedObstacle]:
        """主要障碍物检测函数"""
        # 预处理
        processed_frame = self.preprocess_frame(frame)

        # 检测移动物体
        moving_objects = self.detect_moving_objects(processed_frame)

        # 检测静态物体
        static_objects = self.detect_static_objects_by_edges(processed_frame)

        # 合并检测结果并去重
        all_objects = moving_objects + static_objects
        all_objects = self.merge_overlapping_detections(all_objects)

        # 海上环境过滤
        filtered_objects = self.filter_by_marine_context(all_objects, frame.shape[0])

        # 转换为障碍物对象
        obstacles = []
        for i, (x, y, w, h) in enumerate(filtered_objects):
            # 获取深度信息
            depth = self.get_object_depth(depth_map, x, y, w, h)

            # 提取ROI进行分类
            roi = frame[y:y+h, x:x+w]
            object_type = self.classify_object_type(roi, (x, y, w, h))

            # 计算置信度
            confidence = self.calculate_detection_confidence(roi, (x, y, w, h), depth)

            obstacle = DetectedObstacle(
                id=i,
                x=x, y=y, width=w, height=h,
                depth=depth,
                confidence=confidence,
                object_type=object_type
            )

            obstacles.append(obstacle)

        return obstacles

    def merge_overlapping_detections(self, objects: List[Tuple[int, int, int, int]],
                                   overlap_threshold: float = 0.5) -> List[Tuple[int, int, int, int]]:
        """合并重叠的检测框"""
        if not objects:
            return []

        # 转换为(x1, y1, x2, y2)格式
        boxes = [(x, y, x+w, y+h) for x, y, w, h in objects]

        # 计算面积
        areas = [(x2-x1)*(y2-y1) for x1, y1, x2, y2 in boxes]

        # 按面积排序
        indices = sorted(range(len(boxes)), key=lambda i: areas[i], reverse=True)

        merged = []
        used = [False] * len(boxes)

        for i in indices:
            if used[i]:
                continue

            x1_i, y1_i, x2_i, y2_i = boxes[i]
            merged_box = [x1_i, y1_i, x2_i, y2_i]
            used[i] = True

            for j in indices:
                if used[j] or i == j:
                    continue

                x1_j, y1_j, x2_j, y2_j = boxes[j]

                # 计算重叠区域
                x1_overlap = max(x1_i, x1_j)
                y1_overlap = max(y1_i, y1_j)
                x2_overlap = min(x2_i, x2_j)
                y2_overlap = min(y2_i, y2_j)

                if x1_overlap < x2_overlap and y1_overlap < y2_overlap:
                    overlap_area = (x2_overlap - x1_overlap) * (y2_overlap - y1_overlap)
                    overlap_ratio = overlap_area / min(areas[i], areas[j])

                    if overlap_ratio > overlap_threshold:
                        # 合并边界框
                        merged_box[0] = min(merged_box[0], x1_j)
                        merged_box[1] = min(merged_box[1], y1_j)
                        merged_box[2] = max(merged_box[2], x2_j)
                        merged_box[3] = max(merged_box[3], y2_j)
                        used[j] = True

            # 转换回(x, y, w, h)格式
            x, y, x2, y2 = merged_box
            merged.append((x, y, x2-x, y2-y))

        return merged

    def get_object_depth(self, depth_map: np.ndarray, x: int, y: int, w: int, h: int) -> float:
        """获取物体深度"""
        if depth_map is None:
            return 50.0  # 默认50米

        # 提取ROI深度
        roi_depth = depth_map[y:y+h, x:x+w]

        # 过滤无效深度
        valid_depths = roi_depth[(roi_depth > 5) & (roi_depth < 200)]

        if len(valid_depths) == 0:
            return 50.0

        # 使用中位数
        return float(np.median(valid_depths))

    def calculate_detection_confidence(self, roi: np.ndarray, bbox: Tuple[int, int, int, int],
                                     depth: float) -> float:
        """计算检测置信度"""
        x, y, w, h = bbox
        area = w * h

        # 基础置信度
        confidence = 0.5

        # 基于尺寸的置信度调整
        if 1000 <= area <= 10000:
            confidence += 0.2
        elif area > 10000:
            confidence += 0.3

        # 基于深度的置信度调整
        if 10 <= depth <= 100:
            confidence += 0.2
        elif depth > 100:
            confidence -= 0.1

        # 基于图像质量的置信度调整
        if roi.size > 0:
            gray_roi = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
            laplacian_var = cv2.Laplacian(gray_roi, cv2.CV_64F).var()
            if laplacian_var > 100:  # 清晰度好
                confidence += 0.1

        return max(0.0, min(1.0, confidence))

    def visualize_detections(self, frame: np.ndarray, obstacles: List[DetectedObstacle]) -> np.ndarray:
        """可视化检测结果"""
        vis_frame = frame.copy()

        for obstacle in obstacles:
            x, y, w, h = obstacle.x, obstacle.y, obstacle.width, obstacle.height

            # 根据距离选择颜色
            if obstacle.depth < 20:
                color = (0, 0, 255)  # 红色 - 近距离
            elif obstacle.depth < 50:
                color = (0, 165, 255)  # 橙色 - 中距离
            else:
                color = (0, 255, 0)  # 绿色 - 远距离

            # 绘制边界框
            cv2.rectangle(vis_frame, (x, y), (x + w, y + h), color, 2)

            # 显示信息
            object_name = self.marine_objects.get(obstacle.object_type, obstacle.object_type)
            info_text = f"{object_name} {obstacle.depth:.1f}m ({obstacle.confidence:.2f})"

            # 背景矩形
            text_size = cv2.getTextSize(info_text, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)[0]
            cv2.rectangle(vis_frame, (x, y - 25), (x + text_size[0], y), color, -1)

            # 文本
            cv2.putText(vis_frame, info_text, (x, y - 5),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

        return vis_frame

def main():
    """主函数 - 测试障碍物检测模块"""
    print("海上障碍物检测模块测试")
    print("="*50)

    detector = MarineObstacleDetector()

    # 使用摄像头进行实时测试
    from simplified_stereo_vision import SimplifiedStereoVision

    stereo_system = SimplifiedStereoVision()

    if not stereo_system.initialize_cameras():
        print("❌ 无法初始化摄像头")
        return

    print("开始实时障碍物检测...")
    print("按 Ctrl+C 退出")

    frame_count = 0

    try:
        while True:
            # 获取立体图像
            left_img, right_img = stereo_system.capture_stereo_pair()

            if left_img is None:
                continue

            # 计算深度图
            depth_map, _ = stereo_system.process_frame(left_img, right_img)

            # 检测障碍物
            obstacles = detector.detect_obstacles(left_img, depth_map)

            # 可视化结果
            vis_frame = detector.visualize_detections(left_img, obstacles)

            # 保存结果
            if frame_count % 30 == 0:
                cv2.imwrite(f"obstacle_detection_{frame_count}.jpg", vis_frame)
                print(f"帧 {frame_count}: 检测到 {len(obstacles)} 个障碍物")

                for i, obs in enumerate(obstacles):
                    print(f"  障碍物{i}: {obs.object_type}, {obs.depth:.1f}m, 置信度{obs.confidence:.2f}")

            frame_count += 1
            time.sleep(0.1)

    except KeyboardInterrupt:
        print("\n检测被用户中断")
    finally:
        stereo_system.cleanup()

if __name__ == "__main__":
    main()