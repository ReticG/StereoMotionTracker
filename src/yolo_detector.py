#!/usr/bin/env python3
"""
YOLO检测器模块
- 集成YOLOv8目标检测模型
- 优化海上障碍物检测场景
- 提供高精度物体识别和分类
"""

import cv2
import numpy as np
import time
from typing import List, Tuple, Dict, Optional
from dataclasses import dataclass
import torch

try:
    from ultralytics import YOLO
    YOLO_AVAILABLE = True
except ImportError:
    YOLO_AVAILABLE = False
    print("⚠️ YOLO未安装，使用传统检测方法")

@dataclass
class YOLODetection:
    """YOLO检测结果"""
    id: int
    x: int
    y: int
    width: int
    height: int
    confidence: float
    class_id: int
    class_name: str
    depth: float = 0.0
    velocity: Optional[Tuple[float, float, float]] = None
    direction: Optional[float] = None
    risk_level: float = 0.0

class MarineYOLODetector:
    """海上YOLO障碍物检测器"""

    def __init__(self, model_name: str = "yolov8n.pt", confidence_threshold: float = 0.45):
        self.confidence_threshold = confidence_threshold
        self.model = None
        self.device = 'cuda' if torch.cuda.is_available() else 'cpu'

        if not YOLO_AVAILABLE:
            print("❌ YOLO不可用，请安装ultralytics")
            return

        # 海上相关的COCO类别映射
        self.marine_class_mapping = {
            # COCO类别ID -> 海上物体类型
            0: 'person',      # 人员
            1: 'bicycle',     # 自行车
            2: 'car',         # 汽车
            3: 'motorcycle',  # 摩托车
            4: 'airplane',    # 飞机
            5: 'bus',         # 公交车
            6: 'train',       # 火车
            7: 'truck',       # 卡车
            8: 'boat',        # 船只 ⭐ 重要
            9: 'traffic light', # 交通灯
            # 添加更多相关类别...
        }

        # 海上物体优先级权重
        self.marine_priority = {
            'boat': 1.0,        # 船只最重要
            'ship': 1.0,        # 船只
            'person': 0.8,      # 人员
            'airplane': 0.7,    # 飞机
            'truck': 0.6,       # 卡车（可能在码头）
            'car': 0.5,         # 汽车（可能在码头）
            'bicycle': 0.3,     # 自行车
            'motorcycle': 0.3,  # 摩托车
        }

        try:
            print(f"🤖 正在加载YOLO模型: {model_name}")
            print(f"🖥️ 使用设备: {self.device}")

            # 加载预训练模型
            self.model = YOLO(model_name)
            self.model.to(self.device)

            print("✅ YOLO模型加载成功")

        except Exception as e:
            print(f"❌ YOLO模型加载失败: {e}")
            self.model = None

    def is_available(self) -> bool:
        """检查YOLO检测器是否可用"""
        return self.model is not None and YOLO_AVAILABLE

    def detect_objects(self, frame: np.ndarray, depth_map: Optional[np.ndarray] = None) -> List[YOLODetection]:
        """使用YOLO检测物体"""
        if not self.is_available():
            return []

        detections = []

        try:
            # YOLO推理
            results = self.model(frame, conf=self.confidence_threshold, verbose=False)

            for r in results:
                boxes = r.boxes
                if boxes is None:
                    continue

                for i, box in enumerate(boxes):
                    # 提取检测信息
                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                    confidence = box.conf[0].cpu().numpy()
                    class_id = int(box.cls[0].cpu().numpy())

                    # 获取类别名称
                    class_name = self.model.names.get(class_id, 'unknown')

                    # 转换为我们的格式
                    x, y = int(x1), int(y1)
                    width, height = int(x2 - x1), int(y2 - y1)

                    # 计算深度信息
                    depth = self.calculate_depth(x, y, width, height, depth_map) if depth_map is not None else 0.0

                    # 应用海上场景过滤
                    if self.is_marine_relevant(class_name, confidence, depth):
                        detection = YOLODetection(
                            id=i,
                            x=x,
                            y=y,
                            width=width,
                            height=height,
                            confidence=confidence,
                            class_id=class_id,
                            class_name=class_name,
                            depth=depth
                        )
                        detections.append(detection)

        except Exception as e:
            print(f"⚠️ YOLO检测错误: {e}")

        return detections

    def is_marine_relevant(self, class_name: str, confidence: float, depth: float) -> bool:
        """判断检测是否与海上场景相关"""
        # 1. 检查是否为海上相关物体
        if class_name in self.marine_priority:
            # 海上相关物体使用优先级权重调整置信度阈值
            adjusted_threshold = self.confidence_threshold * (2.0 - self.marine_priority[class_name])
            return confidence >= adjusted_threshold

        # 2. 对于其他物体，使用更高的置信度要求
        if confidence >= self.confidence_threshold * 1.5:
            return True

        # 3. 距离过滤 - 太近或太远的物体可能不相关
        if depth > 0:
            if depth < 5.0 or depth > 200.0:  # 5米内或200米外
                return False

        return False

    def calculate_depth(self, x: int, y: int, width: int, height: int, depth_map: np.ndarray) -> float:
        """计算物体区域的平均深度"""
        if depth_map is None:
            return 0.0

        # 提取物体区域的深度
        roi_depth = depth_map[y:y+height, x:x+width]

        # 过滤无效深度（匹配系统范围0.3-500米）
        valid_depths = roi_depth[(roi_depth > 0.5) & (roi_depth < 500)]

        if len(valid_depths) == 0:
            # 尝试使用更宽松的范围
            valid_depths = roi_depth[(roi_depth > 0.3)]
            if len(valid_depths) == 0:
                return 0.0  # 无有效深度

        # 使用中位数减少噪声影响
        return float(np.median(valid_depths))

    def enhance_detections_with_tracking(self, detections: List[YOLODetection],
                                       motion_data: Dict) -> List[YOLODetection]:
        """结合运动跟踪增强检测结果"""
        enhanced_detections = []

        for detection in detections:
            # 寻找匹配的运动跟踪数据
            best_match = None
            min_distance = float('inf')

            detection_center = (detection.x + detection.width//2, detection.y + detection.height//2)

            for obj_id, motion_info in motion_data.items():
                motion_bbox = motion_info['bbox']
                motion_center = (motion_bbox[0] + motion_bbox[2]//2, motion_bbox[1] + motion_bbox[3]//2)

                # 计算中心点距离
                distance = np.sqrt((detection_center[0] - motion_center[0])**2 +
                                 (detection_center[1] - motion_center[1])**2)

                if distance < min_distance and distance < 100:  # 100像素内认为匹配
                    min_distance = distance
                    best_match = motion_info

            # 如果找到匹配的运动数据，更新检测信息
            if best_match:
                detection.velocity = best_match['velocity']
                detection.direction = best_match['direction']

            enhanced_detections.append(detection)

        return enhanced_detections

    def visualize_detections(self, frame: np.ndarray, detections: List[YOLODetection]) -> np.ndarray:
        """可视化YOLO检测结果"""
        vis_frame = frame.copy()

        for detection in detections:
            # 根据物体类型选择颜色
            if detection.class_name == 'boat':
                color = (0, 255, 255)  # 黄色 - 船只
            elif detection.class_name == 'person':
                color = (255, 0, 255)  # 紫色 - 人员
            elif detection.class_name in ['car', 'truck', 'bus']:
                color = (255, 165, 0)  # 橙色 - 车辆
            else:
                color = (0, 255, 0)   # 绿色 - 其他

            # 绘制检测框
            cv2.rectangle(vis_frame, (detection.x, detection.y),
                         (detection.x + detection.width, detection.y + detection.height), color, 2)

            # 绘制标签
            label = f"{detection.class_name}: {detection.confidence:.2f}"
            if detection.depth > 0:
                label += f" ({detection.depth:.1f}m)"

            label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)[0]

            # 绘制标签背景
            cv2.rectangle(vis_frame, (detection.x, detection.y - label_size[1] - 10),
                         (detection.x + label_size[0], detection.y), color, -1)

            # 绘制标签文字
            cv2.putText(vis_frame, label, (detection.x, detection.y - 5),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

            # 绘制运动信息（如果有）
            if detection.velocity and detection.direction is not None:
                center_x = detection.x + detection.width // 2
                center_y = detection.y + detection.height // 2

                speed = np.linalg.norm(detection.velocity)
                if speed > 0.1:
                    arrow_length = min(80, max(30, speed * 15))
                    end_x = int(center_x + arrow_length * np.cos(np.radians(detection.direction)))
                    end_y = int(center_y + arrow_length * np.sin(np.radians(detection.direction)))

                    cv2.arrowedLine(vis_frame, (center_x, center_y), (end_x, end_y),
                                   (255, 255, 255), 3, tipLength=0.3)
                    cv2.arrowedLine(vis_frame, (center_x, center_y), (end_x, end_y),
                                   color, 2, tipLength=0.3)

        return vis_frame

    def get_detection_statistics(self, detections: List[YOLODetection]) -> Dict:
        """获取检测统计信息"""
        stats = {
            'total_detections': len(detections),
            'by_class': {},
            'by_confidence': {'high': 0, 'medium': 0, 'low': 0},
            'by_distance': {'near': 0, 'medium': 0, 'far': 0},
            'marine_relevant': 0
        }

        for detection in detections:
            # 按类别统计
            if detection.class_name not in stats['by_class']:
                stats['by_class'][detection.class_name] = 0
            stats['by_class'][detection.class_name] += 1

            # 按置信度统计
            if detection.confidence >= 0.7:
                stats['by_confidence']['high'] += 1
            elif detection.confidence >= 0.5:
                stats['by_confidence']['medium'] += 1
            else:
                stats['by_confidence']['low'] += 1

            # 按距离统计
            if detection.depth > 0:
                if detection.depth < 20:
                    stats['by_distance']['near'] += 1
                elif detection.depth < 100:
                    stats['by_distance']['medium'] += 1
                else:
                    stats['by_distance']['far'] += 1

            # 海上相关物体统计
            if detection.class_name in self.marine_priority:
                stats['marine_relevant'] += 1

        return stats

def test_yolo_detector():
    """测试YOLO检测器"""
    print("YOLO检测器测试")
    print("="*50)

    detector = MarineYOLODetector()

    if not detector.is_available():
        print("❌ YOLO检测器不可用")
        return

    print("✅ YOLO检测器初始化成功")
    print(f"模型设备: {detector.device}")
    print(f"置信度阈值: {detector.confidence_threshold}")

    # 创建测试图像
    test_image = np.zeros((480, 640, 3), dtype=np.uint8)
    cv2.rectangle(test_image, (100, 100), (200, 200), (255, 255, 255), -1)

    print("\n开始测试检测...")
    start_time = time.time()

    detections = detector.detect_objects(test_image)

    end_time = time.time()

    print(f"检测用时: {(end_time - start_time)*1000:.1f}ms")
    print(f"检测到 {len(detections)} 个物体")

    for detection in detections:
        print(f"  - {detection.class_name}: {detection.confidence:.3f}")

if __name__ == "__main__":
    test_yolo_detector()