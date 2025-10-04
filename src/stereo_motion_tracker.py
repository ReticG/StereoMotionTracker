#!/usr/bin/env python3
"""
StereoMotion Tracker - 主系统控制器
整合立体视觉、障碍物检测、运动分析和碰撞风险评估
"""

import cv2
import numpy as np
import time
import json
import os
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, asdict
from datetime import datetime

# 导入自定义模块
from simplified_stereo_vision import SimplifiedStereoVision, StereoConfig
from motion_analyzer import MotionAnalyzer
from obstacle_detector import MarineObstacleDetector, DetectedObstacle

# 导入YOLO检测器
try:
    from yolo_detector import MarineYOLODetector, YOLODetection
    YOLO_AVAILABLE = True
except ImportError:
    YOLO_AVAILABLE = False
    print("⚠️ YOLO检测器不可用，使用传统检测方法")

@dataclass
class SystemStatus:
    """系统状态信息"""
    fps: float = 0.0
    obstacles_count: int = 0
    high_risk_count: int = 0
    processing_time: float = 0.0
    camera_status: str = "disconnected"
    system_uptime: float = 0.0

@dataclass
class AlertLevel:
    """预警级别"""
    SAFE = 0      # 安全
    LOW = 1       # 低风险
    MEDIUM = 2    # 中等风险
    HIGH = 3      # 高风险
    CRITICAL = 4  # 紧急

class StereoMotionTracker:
    """立体运动跟踪主系统"""

    def __init__(self, config_file: str = None):
        # 系统组件初始化
        self.stereo_config = StereoConfig()
        self.stereo_system = SimplifiedStereoVision(self.stereo_config)
        self.motion_analyzer = MotionAnalyzer()
        self.obstacle_detector = MarineObstacleDetector()

        # 初始化YOLO检测器
        self.yolo_detector = None
        self.use_yolo = YOLO_AVAILABLE
        if YOLO_AVAILABLE:
            try:
                self.yolo_detector = MarineYOLODetector(model_name="yolov8n.pt", confidence_threshold=0.4)
                if self.yolo_detector.is_available():
                    print("🤖 YOLO检测器集成成功")
                else:
                    self.use_yolo = False
                    print("⚠️ YOLO检测器初始化失败，使用传统检测")
            except Exception as e:
                self.use_yolo = False
                print(f"⚠️ YOLO检测器错误: {e}")

        # 检测模式设置
        self.detection_mode = "hybrid" if self.use_yolo else "traditional"  # hybrid, yolo_only, traditional
        print(f"🔍 检测模式: {self.detection_mode}")

        # 系统状态
        self.status = SystemStatus()
        self.start_time = time.time()
        self.is_running = False

        # 预警系统
        self.alert_history = []
        self.alert_thresholds = {
            'critical_distance': 10.0,  # 10米内为紧急
            'high_risk_distance': 20.0,  # 20米内为高风险
            'medium_risk_distance': 50.0,  # 50米内为中等风险
            'high_speed_threshold': 5.0,  # 5m/s以上为高速
        }

        # 数据记录
        self.data_log = []
        self.output_dir = "output"
        os.makedirs(self.output_dir, exist_ok=True)

        print("🚢 StereoMotion Tracker v1.0 初始化")
        print("="*60)

    def initialize_system(self) -> bool:
        """初始化整个系统"""
        print("初始化系统组件...")

        # 初始化摄像头
        if not self.stereo_system.initialize_cameras():
            print("❌ 摄像头初始化失败")
            return False

        self.status.camera_status = "connected"
        print("✅ 系统初始化成功")
        return True

    def process_frame(self, frame_id: int) -> Dict:
        """处理单帧数据"""
        start_time = time.time()

        # 1. 获取立体图像对
        left_img, right_img = self.stereo_system.capture_stereo_pair()
        if left_img is None or right_img is None:
            return {}

        # 2. 计算深度信息
        depth_map, depth_vis = self.stereo_system.process_frame(left_img, right_img)

        # 3. 检测障碍物 - 使用混合检测模式
        obstacles = []

        if self.detection_mode == "hybrid" and self.use_yolo:
            # 混合模式：结合YOLO和传统检测
            # YOLO检测（高精度物体识别）
            yolo_detections = self.yolo_detector.detect_objects(left_img, depth_map)

            # 转换YOLO检测结果为统一格式
            for yolo_det in yolo_detections:
                obstacle = DetectedObstacle(
                    id=yolo_det.id,
                    x=yolo_det.x,
                    y=yolo_det.y,
                    width=yolo_det.width,
                    height=yolo_det.height,
                    depth=yolo_det.depth,
                    confidence=yolo_det.confidence,
                    object_type=yolo_det.class_name,
                    velocity=yolo_det.velocity,
                    direction=yolo_det.direction,
                    risk_level=yolo_det.risk_level
                )
                obstacles.append(obstacle)

            # 传统检测作为补充（检测YOLO可能遗漏的移动物体）
            traditional_obstacles = self.obstacle_detector.detect_obstacles(left_img, depth_map)

            # 合并检测结果，去除重复
            for trad_obs in traditional_obstacles:
                # 检查是否与YOLO检测结果重叠
                overlap = False
                for yolo_obs in obstacles:
                    if self.calculate_iou(trad_obs, yolo_obs) > 0.3:  # 30%重叠认为是同一物体
                        overlap = True
                        break

                if not overlap:
                    # 设置传统检测的类型为unknown
                    trad_obs.object_type = "unknown"
                    obstacles.append(trad_obs)

        elif self.detection_mode == "yolo_only" and self.use_yolo:
            # 纯YOLO模式
            yolo_detections = self.yolo_detector.detect_objects(left_img, depth_map)
            for yolo_det in yolo_detections:
                obstacle = DetectedObstacle(
                    id=yolo_det.id,
                    x=yolo_det.x,
                    y=yolo_det.y,
                    width=yolo_det.width,
                    height=yolo_det.height,
                    depth=yolo_det.depth,
                    confidence=yolo_det.confidence,
                    object_type=yolo_det.class_name,
                    velocity=yolo_det.velocity,
                    direction=yolo_det.direction,
                    risk_level=yolo_det.risk_level
                )
                obstacles.append(obstacle)
        else:
            # 传统检测模式
            obstacles = self.obstacle_detector.detect_obstacles(left_img, depth_map)

        # 4. 运动分析
        current_time = time.time()
        motion_objects = []

        for obs in obstacles:
            motion_objects.append((obs.x, obs.y, obs.width, obs.height, obs.depth))

        motion_data = self.motion_analyzer.track_objects(motion_objects, current_time)

        # 5. 更新障碍物运动信息
        for obs in obstacles:
            for obj_id, motion_info in motion_data.items():
                obs_center = (obs.x + obs.width//2, obs.y + obs.height//2)
                motion_bbox = motion_info['bbox']
                motion_center = (motion_bbox[0] + motion_bbox[2]//2, motion_bbox[1] + motion_bbox[3]//2)

                # 匹配距离阈值
                distance = np.sqrt((obs_center[0] - motion_center[0])**2 + (obs_center[1] - motion_center[1])**2)

                if distance < 50:  # 50像素内认为是同一目标
                    obs.velocity = motion_info['velocity']
                    obs.direction = motion_info['direction']
                    break

        # 6. 碰撞风险评估
        collision_risks = self.calculate_collision_risks(obstacles)

        # 7. 更新系统状态
        processing_time = time.time() - start_time
        self.update_system_status(obstacles, collision_risks, processing_time)

        # 8. 生成预警
        alerts = self.generate_alerts(obstacles, collision_risks)

        # 9. 创建可视化
        visualization = self.create_comprehensive_visualization(
            left_img, obstacles, depth_vis, collision_risks, alerts
        )

        # 返回处理结果
        result = {
            'frame_id': frame_id,
            'timestamp': current_time,
            'obstacles': obstacles,
            'motion_data': motion_data,
            'collision_risks': collision_risks,
            'alerts': alerts,
            'visualization': visualization,
            'processing_time': processing_time,
            'system_status': self.status
        }

        return result

    def calculate_collision_risks(self, obstacles: List[DetectedObstacle]) -> Dict[int, float]:
        """计算碰撞风险"""
        risks = {}

        for i, obstacle in enumerate(obstacles):
            risk_factors = []

            # 距离风险
            if obstacle.depth < self.alert_thresholds['critical_distance']:
                distance_risk = 1.0
            elif obstacle.depth < self.alert_thresholds['high_risk_distance']:
                distance_risk = 0.8
            elif obstacle.depth < self.alert_thresholds['medium_risk_distance']:
                distance_risk = 0.4
            else:
                distance_risk = 0.1

            risk_factors.append(distance_risk)

            # 速度风险
            if obstacle.velocity:
                speed = np.linalg.norm(obstacle.velocity)
                if speed > self.alert_thresholds['high_speed_threshold']:
                    speed_risk = 0.8
                elif speed > 2.0:
                    speed_risk = 0.4
                else:
                    speed_risk = 0.1
                risk_factors.append(speed_risk)

            # 方向风险（是否朝向我们）
            if obstacle.direction is not None and obstacle.velocity:
                # 简化的方向风险计算
                if 270 <= obstacle.direction <= 360 or 0 <= obstacle.direction <= 90:
                    direction_risk = 0.6  # 大致朝向我们
                else:
                    direction_risk = 0.2
                risk_factors.append(direction_risk)

            # 物体类型风险
            type_risk_map = {
                'ship': 0.8,
                'boat': 0.6,
                'container': 0.7,
                'buoy': 0.3,
                'debris': 0.4,
                'unknown': 0.5
            }
            type_risk = type_risk_map.get(obstacle.object_type, 0.5)
            risk_factors.append(type_risk)

            # 综合风险计算
            if risk_factors:
                # 使用加权平均，距离风险权重最高
                weights = [0.4, 0.3, 0.2, 0.1][:len(risk_factors)]
                total_weight = sum(weights)
                weighted_risk = sum(r * w for r, w in zip(risk_factors, weights)) / total_weight
                risks[i] = min(1.0, max(0.0, weighted_risk))
            else:
                risks[i] = 0.1

            obstacle.risk_level = risks[i]

        return risks

    def generate_alerts(self, obstacles: List[DetectedObstacle], risks: Dict[int, float]) -> List[Dict]:
        """生成预警信息"""
        alerts = []
        current_time = time.time()

        for i, obstacle in enumerate(obstacles):
            risk = risks.get(i, 0.0)

            # 确定预警级别
            if risk >= 0.9:
                alert_level = AlertLevel.CRITICAL
                alert_text = "紧急避让!"
            elif risk >= 0.7:
                alert_level = AlertLevel.HIGH
                alert_text = "高风险目标"
            elif risk >= 0.4:
                alert_level = AlertLevel.MEDIUM
                alert_text = "注意观察"
            elif risk >= 0.2:
                alert_level = AlertLevel.LOW
                alert_text = "目标跟踪"
            else:
                alert_level = AlertLevel.SAFE
                alert_text = "安全"

            alert = {
                'level': alert_level,
                'message': alert_text,
                'obstacle_id': i,
                'obstacle_type': obstacle.object_type,
                'distance': obstacle.depth,
                'risk_score': risk,
                'timestamp': current_time,
                'position': (obstacle.x, obstacle.y),
                'speed': np.linalg.norm(obstacle.velocity) if obstacle.velocity else 0.0,
                'direction': obstacle.direction
            }

            alerts.append(alert)

        # 记录高级别预警
        high_level_alerts = [a for a in alerts if a['level'] >= AlertLevel.MEDIUM]
        self.alert_history.extend(high_level_alerts)

        return alerts

    def create_comprehensive_visualization(self, frame: np.ndarray, obstacles: List[DetectedObstacle],
                                         depth_vis: np.ndarray, risks: Dict[int, float],
                                         alerts: List[Dict]) -> np.ndarray:
        """创建综合可视化界面"""
        h, w = frame.shape[:2]

        # 创建显示布局: 左边原图+检测，右边深度图+状态
        vis_frame = np.zeros((h, w * 2, 3), dtype=np.uint8)

        # 左侧：原图 + 障碍物检测
        left_vis = frame.copy()

        for i, obstacle in enumerate(obstacles):
            risk = risks.get(i, 0.0)

            # 根据风险级别选择颜色
            if risk >= 0.9:
                color = (0, 0, 255)  # 红色 - 紧急
            elif risk >= 0.7:
                color = (0, 100, 255)  # 橙红色 - 高风险
            elif risk >= 0.4:
                color = (0, 165, 255)  # 橙色 - 中风险
            elif risk >= 0.2:
                color = (0, 255, 255)  # 黄色 - 低风险
            else:
                color = (0, 255, 0)  # 绿色 - 安全

            # 绘制检测框
            cv2.rectangle(left_vis, (obstacle.x, obstacle.y),
                         (obstacle.x + obstacle.width, obstacle.y + obstacle.height), color, 3)

            # 计算目标中心
            center_x = obstacle.x + obstacle.width // 2
            center_y = obstacle.y + obstacle.height // 2

            # **重点：绘制运动信息**
            if obstacle.velocity and obstacle.direction is not None:
                # 计算速度大小
                speed = np.linalg.norm(obstacle.velocity)

                if speed > 0.1:  # 只显示有意义的运动
                    # 绘制运动矢量箭头（加大并变明显）
                    arrow_length = min(150, max(50, speed * 20))  # 更长的箭头

                    end_x = int(center_x + arrow_length * np.cos(np.radians(obstacle.direction)))
                    end_y = int(center_y + arrow_length * np.sin(np.radians(obstacle.direction)))

                    # 绘制粗箭头
                    cv2.arrowedLine(left_vis, (center_x, center_y), (end_x, end_y),
                                   (255, 255, 255), 5, tipLength=0.3)  # 白色粗箭头
                    cv2.arrowedLine(left_vis, (center_x, center_y), (end_x, end_y),
                                   color, 3, tipLength=0.3)  # 彩色细箭头

                    # 在箭头末端显示速度数值
                    speed_text = f"{speed:.1f}m/s"
                    text_pos = (end_x + 10, end_y - 10)
                    cv2.putText(left_vis, speed_text, text_pos,
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 3)  # 白色描边
                    cv2.putText(left_vis, speed_text, text_pos,
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)  # 彩色文字

            # 显示详细信息（增强显示）
            info_lines = [
                f"ID:{i} {obstacle.object_type}",
                f"距离: {obstacle.depth:.1f}m",
                f"风险: {risk:.2f}"
            ]

            if obstacle.velocity:
                speed = np.linalg.norm(obstacle.velocity)
                if speed > 0.1:
                    info_lines.append(f"**速度: {speed:.1f}m/s**")
                    info_lines.append(f"**方向: {obstacle.direction:.0f}°**")
                else:
                    info_lines.append("静止")

            # 绘制信息背景（更大的背景框）
            text_y = obstacle.y - 15
            max_width = 0
            for line in info_lines:
                text_size = cv2.getTextSize(line.replace('*', ''), cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)[0]
                max_width = max(max_width, text_size[0])

            # 绘制背景矩形
            cv2.rectangle(left_vis, (obstacle.x - 5, text_y - len(info_lines) * 25 - 5),
                         (obstacle.x + max_width + 15, text_y + 5), (0, 0, 0), -1)
            cv2.rectangle(left_vis, (obstacle.x - 5, text_y - len(info_lines) * 25 - 5),
                         (obstacle.x + max_width + 15, text_y + 5), color, 2)

            # 绘制文字信息
            for line in reversed(info_lines):
                if '**' in line:  # 运动信息用粗体显示
                    clean_line = line.replace('*', '')
                    cv2.putText(left_vis, clean_line, (obstacle.x + 2, text_y - 2),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 3)  # 白色描边
                    cv2.putText(left_vis, clean_line, (obstacle.x + 2, text_y - 2),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)  # 黄色加粗
                else:
                    cv2.putText(left_vis, line, (obstacle.x + 2, text_y - 2),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2)
                text_y -= 25

        vis_frame[:h, :w] = left_vis

        # 右侧：深度图 + 系统状态
        vis_frame[:h, w:] = cv2.resize(depth_vis, (w, h))

        # 添加运动统计信息
        self.draw_motion_statistics(vis_frame, w, obstacles)

        # 添加系统状态信息
        self.draw_system_status(vis_frame, w, alerts)

        return vis_frame

    def draw_motion_statistics(self, vis_frame: np.ndarray, offset_x: int, obstacles: List[DetectedObstacle]):
        """绘制运动统计信息"""
        stats_y = 30

        # 运动统计
        moving_count = 0
        total_speed = 0
        max_speed = 0

        for obstacle in obstacles:
            if obstacle.velocity:
                speed = np.linalg.norm(obstacle.velocity)
                if speed > 0.1:  # 只计算有意义的运动
                    moving_count += 1
                    total_speed += speed
                    max_speed = max(max_speed, speed)

        avg_speed = total_speed / moving_count if moving_count > 0 else 0

        motion_info = [
            f"=== 运动分析 ===",
            f"总障碍物: {len(obstacles)}",
            f"运动中: {moving_count}",
            f"平均速度: {avg_speed:.1f}m/s",
            f"最高速度: {max_speed:.1f}m/s"
        ]

        for info in motion_info:
            if '===' in info:
                cv2.putText(vis_frame, info, (offset_x + 10, stats_y),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
            else:
                cv2.putText(vis_frame, info, (offset_x + 10, stats_y),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            stats_y += 25

    def draw_system_status(self, vis_frame: np.ndarray, offset_x: int, alerts: List[Dict]):
        """绘制系统状态信息"""
        status_y = 160  # 在运动分析下方开始

        # 系统状态
        status_info = [
            f"=== 系统状态 ===",
            f"FPS: {self.status.fps:.1f}",
            f"高风险: {self.status.high_risk_count}",
            f"处理时间: {self.status.processing_time*1000:.1f}ms",
            f"运行时间: {self.status.system_uptime:.0f}s"
        ]

        for info in status_info:
            if '===' in info:
                cv2.putText(vis_frame, info, (offset_x + 10, status_y),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
            else:
                cv2.putText(vis_frame, info, (offset_x + 10, status_y),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            status_y += 25

        # 预警信息
        alert_y = status_y + 20
        cv2.putText(vis_frame, "=== 预警信息 ===", (offset_x + 10, alert_y),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        alert_y += 30

        # 显示当前预警
        high_alerts = [a for a in alerts if a['level'] >= AlertLevel.MEDIUM]
        if not high_alerts:
            cv2.putText(vis_frame, "系统正常", (offset_x + 10, alert_y),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        else:
            for alert in high_alerts[:5]:  # 最多显示5个预警
                alert_text = f"{alert['message']} ({alert['distance']:.1f}m)"

                if alert['level'] == AlertLevel.CRITICAL:
                    color = (0, 0, 255)
                elif alert['level'] == AlertLevel.HIGH:
                    color = (0, 100, 255)
                else:
                    color = (0, 165, 255)

                cv2.putText(vis_frame, alert_text, (offset_x + 10, alert_y),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
                alert_y += 20

    def update_system_status(self, obstacles: List[DetectedObstacle],
                           risks: Dict[int, float], processing_time: float):
        """更新系统状态"""
        self.status.obstacles_count = len(obstacles)
        self.status.high_risk_count = len([r for r in risks.values() if r >= 0.7])
        self.status.processing_time = processing_time
        self.status.system_uptime = time.time() - self.start_time

    def calculate_iou(self, obs1: DetectedObstacle, obs2: DetectedObstacle) -> float:
        """计算两个检测框的IoU (Intersection over Union)"""
        # 计算交集
        x1 = max(obs1.x, obs2.x)
        y1 = max(obs1.y, obs2.y)
        x2 = min(obs1.x + obs1.width, obs2.x + obs2.width)
        y2 = min(obs1.y + obs1.height, obs2.y + obs2.height)

        if x2 <= x1 or y2 <= y1:
            return 0.0

        intersection = (x2 - x1) * (y2 - y1)

        # 计算并集
        area1 = obs1.width * obs1.height
        area2 = obs2.width * obs2.height
        union = area1 + area2 - intersection

        if union == 0:
            return 0.0

        return intersection / union

    def save_frame_data(self, result: Dict, save_images: bool = True):
        """保存帧数据"""
        frame_id = result['frame_id']

        # 保存图像 - 每秒保存一次（约12帧）
        if save_images and frame_id % 12 == 0:  # 每12帧保存一次（约1秒一次）
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            image_path = os.path.join(self.output_dir, f"frame_{timestamp}_{frame_id:06d}.jpg")
            cv2.imwrite(image_path, result['visualization'])

        # 保存数据日志
        log_entry = {
            'frame_id': frame_id,
            'timestamp': result['timestamp'],
            'obstacles_count': len(result['obstacles']),
            'high_risk_count': len([r for r in result['collision_risks'].values() if r >= 0.7]),
            'alerts': [
                {
                    'level': alert['level'],
                    'message': alert['message'],
                    'risk_score': alert['risk_score']
                }
                for alert in result['alerts'] if alert['level'] >= AlertLevel.MEDIUM
            ],
            'processing_time': result['processing_time']
        }

        self.data_log.append(log_entry)

    def run_continuous_monitoring(self):
        """运行连续监控"""
        print("\n🚀 开始连续监控模式")
        print("按 Ctrl+C 停止监控")

        self.is_running = True
        frame_count = 0
        fps_counter = 0
        fps_start_time = time.time()

        try:
            while self.is_running:
                result = self.process_frame(frame_count)

                if result:
                    # 更新FPS
                    fps_counter += 1
                    if fps_counter >= 30:
                        current_fps = 30 / (time.time() - fps_start_time)
                        self.status.fps = current_fps
                        fps_counter = 0
                        fps_start_time = time.time()

                    # 保存数据 - 每12帧保存图像，每帧记录日志
                    self.save_frame_data(result, save_images=(frame_count % 12 == 0))

                    # 输出进度
                    if frame_count % 10 == 0:
                        print(f"帧 {frame_count}: {len(result['obstacles'])} 障碍物, "
                              f"{result['system_status'].high_risk_count} 高风险, "
                              f"FPS: {self.status.fps:.1f}")

                frame_count += 1
                time.sleep(0.05)  # 控制帧率

        except KeyboardInterrupt:
            print("\n监控被用户中断")

        finally:
            self.cleanup()

    def cleanup(self):
        """清理系统资源"""
        print("正在清理系统资源...")

        # 保存最终日志
        if self.data_log:
            log_file = os.path.join(self.output_dir, f"system_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
            with open(log_file, 'w', encoding='utf-8') as f:
                json.dump(self.data_log, f, indent=2, ensure_ascii=False, default=str)
            print(f"数据日志已保存: {log_file}")

        # 清理摄像头资源
        self.stereo_system.cleanup()
        self.is_running = False

        print("✅ 系统清理完成")

def main():
    """主函数"""
    print("StereoMotion Tracker - 海康威视双摄像头移动障碍物检测系统")
    print("="*70)

    # 创建主系统
    tracker = StereoMotionTracker()

    # 初始化系统
    if not tracker.initialize_system():
        print("❌ 系统初始化失败")
        return

    try:
        # 运行连续监控
        tracker.run_continuous_monitoring()

    except Exception as e:
        print(f"❌ 系统运行错误: {e}")
        import traceback
        traceback.print_exc()

    finally:
        tracker.cleanup()

if __name__ == "__main__":
    main()