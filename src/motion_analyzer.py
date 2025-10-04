#!/usr/bin/env python3
"""
运动分析模块
- 计算障碍物运动速度
- 分析运动方向
- 预测运动轨迹
- 评估碰撞风险
"""

import cv2
import numpy as np
import time
from dataclasses import dataclass, field
from typing import List, Tuple, Optional, Dict
from collections import defaultdict, deque
import math

@dataclass
class MotionPoint:
    """运动点信息"""
    x: float
    y: float
    z: float  # 深度
    timestamp: float
    confidence: float = 1.0

@dataclass
class MotionTrajectory:
    """运动轨迹"""
    points: deque = field(default_factory=lambda: deque(maxlen=10))
    velocities: deque = field(default_factory=lambda: deque(maxlen=5))
    directions: deque = field(default_factory=lambda: deque(maxlen=5))
    last_update: float = 0.0

class MotionAnalyzer:
    """运动分析器"""

    def __init__(self, fps: float = 19.6):
        self.fps = fps
        self.frame_interval = 1.0 / fps

        # 跟踪历史
        self.trajectories: Dict[int, MotionTrajectory] = {}
        self.next_object_id = 0

        # 跟踪器（兼容不同OpenCV版本）
        self.tracker = None
        try:
            self.tracker = cv2.TrackerCSRT_create()
        except (AttributeError, Exception):
            try:
                self.tracker = cv2.legacy.TrackerCSRT_create()
            except (AttributeError, Exception):
                print("⚠️ OpenCV跟踪器不可用，使用简化跟踪算法")
                self.tracker = None

        self.tracking_boxes = {}

        # 运动分析参数
        self.min_trajectory_points = 3  # 最少需要3个点计算速度
        self.max_tracking_distance = 100  # 最大跟踪距离(像素) - 增加以提高稳定性
        self.velocity_smoothing_factor = 0.85  # 速度平滑系数 - 增加平滑度
        self.min_speed_threshold = 0.05  # 最小速度阈值(m/s) - 过滤抖动

        print("🏃 运动分析模块初始化")
        print(f"帧率: {self.fps} FPS")

    def pixel_to_world_coordinates(self, x: float, y: float, depth: float,
                                 focal_length: float = 267.0) -> Tuple[float, float, float]:
        """将像素坐标转换为世界坐标(米)"""
        # 图像中心为主点（640x360分辨率）
        cx, cy = 320.0, 180.0

        # 转换为世界坐标
        world_x = (x - cx) * depth / focal_length
        world_y = (y - cy) * depth / focal_length
        world_z = depth

        return world_x, world_y, world_z

    def calculate_distance_3d(self, p1: MotionPoint, p2: MotionPoint) -> float:
        """计算3D空间中两点的距离"""
        dx = p2.x - p1.x
        dy = p2.y - p1.y
        dz = p2.z - p1.z
        return math.sqrt(dx*dx + dy*dy + dz*dz)

    def calculate_velocity(self, trajectory: MotionTrajectory) -> Tuple[float, float, float]:
        """计算3D速度向量(m/s)"""
        if len(trajectory.points) < 2:
            return 0.0, 0.0, 0.0

        # 使用最近的两个点计算瞬时速度
        p1, p2 = trajectory.points[-2], trajectory.points[-1]
        dt = p2.timestamp - p1.timestamp

        if dt <= 0:
            return 0.0, 0.0, 0.0

        vx = (p2.x - p1.x) / dt
        vy = (p2.y - p1.y) / dt
        vz = (p2.z - p1.z) / dt

        return vx, vy, vz

    def calculate_velocity_magnitude(self, vx: float, vy: float, vz: float) -> float:
        """计算速度大小"""
        return math.sqrt(vx*vx + vy*vy + vz*vz)

    def calculate_direction_angle(self, vx: float, vy: float) -> float:
        """计算运动方向角度(度) - 相对于图像坐标系"""
        if abs(vx) < 1e-6 and abs(vy) < 1e-6:
            return 0.0

        angle_rad = math.atan2(vy, vx)
        angle_deg = math.degrees(angle_rad)

        # 转换为0-360度范围
        if angle_deg < 0:
            angle_deg += 360

        return angle_deg

    def smooth_velocity(self, trajectory: MotionTrajectory, new_velocity: Tuple[float, float, float]) -> Tuple[float, float, float]:
        """速度平滑处理"""
        if not trajectory.velocities:
            return new_velocity

        last_velocity = trajectory.velocities[-1]
        alpha = self.velocity_smoothing_factor

        smooth_vx = alpha * last_velocity[0] + (1 - alpha) * new_velocity[0]
        smooth_vy = alpha * last_velocity[1] + (1 - alpha) * new_velocity[1]
        smooth_vz = alpha * last_velocity[2] + (1 - alpha) * new_velocity[2]

        return smooth_vx, smooth_vy, smooth_vz

    def predict_future_position(self, trajectory: MotionTrajectory, time_ahead: float) -> Optional[MotionPoint]:
        """预测未来位置"""
        if not trajectory.points or not trajectory.velocities:
            return None

        current_point = trajectory.points[-1]
        current_velocity = trajectory.velocities[-1]

        # 线性预测
        future_x = current_point.x + current_velocity[0] * time_ahead
        future_y = current_point.y + current_velocity[1] * time_ahead
        future_z = current_point.z + current_velocity[2] * time_ahead

        future_timestamp = current_point.timestamp + time_ahead

        return MotionPoint(future_x, future_y, future_z, future_timestamp, 0.5)

    def find_closest_trajectory(self, new_point: MotionPoint) -> Optional[int]:
        """找到最接近的轨迹"""
        min_distance = float('inf')
        closest_id = None

        for obj_id, trajectory in self.trajectories.items():
            if not trajectory.points:
                continue

            last_point = trajectory.points[-1]

            # 计算距离（主要考虑2D距离，深度变化较大）
            dx = new_point.x - last_point.x
            dy = new_point.y - last_point.y
            distance_2d = math.sqrt(dx*dx + dy*dy)

            # 时间间隔检查
            time_gap = new_point.timestamp - last_point.timestamp
            if time_gap > 1.0:  # 超过1秒认为是新目标
                continue

            if distance_2d < min_distance and distance_2d < self.max_tracking_distance:
                min_distance = distance_2d
                closest_id = obj_id

        return closest_id

    def update_trajectory(self, obj_id: int, new_point: MotionPoint):
        """更新轨迹信息"""
        if obj_id not in self.trajectories:
            self.trajectories[obj_id] = MotionTrajectory()

        trajectory = self.trajectories[obj_id]
        trajectory.points.append(new_point)
        trajectory.last_update = new_point.timestamp

        # 计算速度
        if len(trajectory.points) >= 2:
            velocity = self.calculate_velocity(trajectory)
            smoothed_velocity = self.smooth_velocity(trajectory, velocity)
            trajectory.velocities.append(smoothed_velocity)

            # 计算方向
            direction = self.calculate_direction_angle(smoothed_velocity[0], smoothed_velocity[1])
            trajectory.directions.append(direction)

    def track_objects(self, objects: List[Tuple[int, int, int, int, float]], current_time: float) -> Dict[int, Dict]:
        """跟踪多个目标的运动"""
        motion_data = {}

        for x, y, width, height, depth in objects:
            # 计算目标中心点
            center_x = x + width // 2
            center_y = y + height // 2

            # 转换为世界坐标
            world_x, world_y, world_z = self.pixel_to_world_coordinates(center_x, center_y, depth)

            # 创建运动点
            motion_point = MotionPoint(world_x, world_y, world_z, current_time)

            # 寻找最接近的轨迹或创建新轨迹
            closest_id = self.find_closest_trajectory(motion_point)

            if closest_id is None:
                # 创建新轨迹
                obj_id = self.next_object_id
                self.next_object_id += 1
            else:
                obj_id = closest_id

            # 更新轨迹
            self.update_trajectory(obj_id, motion_point)

            # 准备运动数据
            trajectory = self.trajectories[obj_id]

            if trajectory.velocities:
                velocity = trajectory.velocities[-1]
                speed = self.calculate_velocity_magnitude(*velocity)

                # 过滤极小速度（视为静止）
                if speed < self.min_speed_threshold:
                    speed = 0.0
                    velocity = (0.0, 0.0, 0.0)

                direction = trajectory.directions[-1] if trajectory.directions else 0.0

                # 计算总移动距离
                travel_distance = 0.0
                if len(trajectory.points) >= 2:
                    for i in range(1, len(trajectory.points)):
                        dist = self.calculate_distance_3d(
                            trajectory.points[i-1],
                            trajectory.points[i]
                        )
                        # 只累计有效移动（>5cm）
                        if dist > 0.05:
                            travel_distance += dist

                # 预测未来位置
                future_pos = self.predict_future_position(trajectory, 2.0)  # 2秒后位置

                motion_data[obj_id] = {
                    'current_position': (world_x, world_y, world_z),
                    'velocity': velocity,
                    'velocity_3d': velocity,  # 兼容字段
                    'speed': speed,
                    'direction': direction,
                    'direction_2d': direction,  # 兼容字段
                    'travel_distance': travel_distance,  # 移动距离
                    'future_position': future_pos,
                    'bbox': (x, y, width, height),
                    'trajectory_length': len(trajectory.points)
                }

        # 清理长时间未更新的轨迹
        self.cleanup_old_trajectories(current_time)

        return motion_data

    def cleanup_old_trajectories(self, current_time: float, timeout: float = 3.0):
        """清理长时间未更新的轨迹"""
        to_remove = []

        for obj_id, trajectory in self.trajectories.items():
            if current_time - trajectory.last_update > timeout:
                to_remove.append(obj_id)

        for obj_id in to_remove:
            del self.trajectories[obj_id]

    def calculate_collision_risk(self, motion_data: Dict[int, Dict],
                               ship_position: Tuple[float, float, float] = (0, 0, 0),
                               time_horizon: float = 10.0) -> Dict[int, float]:
        """计算碰撞风险"""
        collision_risks = {}

        for obj_id, data in motion_data.items():
            current_pos = data['current_position']
            velocity = data['velocity']

            # 计算最近接近距离
            min_distance = float('inf')
            min_time = 0

            for t in np.arange(0, time_horizon, 0.5):
                # 预测位置
                pred_x = current_pos[0] + velocity[0] * t
                pred_y = current_pos[1] + velocity[1] * t
                pred_z = current_pos[2] + velocity[2] * t

                # 计算与船只的距离
                dx = pred_x - ship_position[0]
                dy = pred_y - ship_position[1]
                dz = pred_z - ship_position[2]
                distance = math.sqrt(dx*dx + dy*dy + dz*dz)

                if distance < min_distance:
                    min_distance = distance
                    min_time = t

            # 计算风险等级
            if min_distance < 20:  # 20米内高风险
                risk = 1.0 - (min_distance / 20)
            elif min_distance < 50:  # 50米内中风险
                risk = 0.5 * (1.0 - (min_distance - 20) / 30)
            else:  # 50米外低风险
                risk = 0.0

            collision_risks[obj_id] = max(0.0, min(1.0, risk))

        return collision_risks

    def visualize_motion(self, image: np.ndarray, motion_data: Dict[int, Dict],
                        collision_risks: Dict[int, float]) -> np.ndarray:
        """在图像上可视化运动信息"""
        vis_image = image.copy()

        for obj_id, data in motion_data.items():
            x, y, width, height = data['bbox']
            speed = data['speed']
            direction = data['direction']
            risk = collision_risks.get(obj_id, 0.0)

            # 根据风险级别选择颜色
            if risk > 0.7:
                color = (0, 0, 255)  # 红色 - 高风险
            elif risk > 0.3:
                color = (0, 165, 255)  # 橙色 - 中风险
            else:
                color = (0, 255, 0)  # 绿色 - 低风险

            # 绘制边界框
            cv2.rectangle(vis_image, (x, y), (x + width, y + height), color, 2)

            # 绘制运动向量
            center_x, center_y = x + width // 2, y + height // 2
            arrow_length = min(100, max(20, speed * 10))  # 箭头长度基于速度

            end_x = int(center_x + arrow_length * math.cos(math.radians(direction)))
            end_y = int(center_y + arrow_length * math.sin(math.radians(direction)))

            cv2.arrowedLine(vis_image, (center_x, center_y), (end_x, end_y), color, 3)

            # 显示信息
            info_text = f"ID:{obj_id} V:{speed:.1f}m/s D:{direction:.0f}° R:{risk:.2f}"
            cv2.putText(vis_image, info_text, (x, y - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

        return vis_image

def main():
    """主函数 - 测试运动分析模块"""
    print("运动分析模块测试")
    print("="*50)

    analyzer = MotionAnalyzer()

    # 模拟一些移动目标进行测试
    test_objects = [
        # (x, y, width, height, depth)
        (100, 100, 50, 80, 50.0),  # 目标1: 50米远
        (300, 200, 60, 90, 30.0),  # 目标2: 30米远
    ]

    print("模拟目标运动...")

    for frame in range(100):
        current_time = time.time()

        # 模拟目标移动
        moving_objects = []
        for i, (x, y, w, h, d) in enumerate(test_objects):
            # 目标1向右移动
            if i == 0:
                new_x = x + frame * 2
                new_y = y + frame * 1
            # 目标2向左移动
            else:
                new_x = x - frame * 1.5
                new_y = y + frame * 0.5

            moving_objects.append((int(new_x), int(new_y), w, h, d - frame * 0.1))

        # 跟踪运动
        motion_data = analyzer.track_objects(moving_objects, current_time)

        # 计算碰撞风险
        collision_risks = analyzer.calculate_collision_risk(motion_data)

        # 每10帧输出一次结果
        if frame % 10 == 0:
            print(f"\n帧 {frame}:")
            for obj_id, data in motion_data.items():
                speed = data['speed']
                direction = data['direction']
                risk = collision_risks.get(obj_id, 0.0)
                print(f"  目标{obj_id}: 速度 {speed:.1f}m/s, 方向 {direction:.0f}°, 风险 {risk:.2f}")

        time.sleep(0.05)  # 模拟20fps

    print(f"\n测试完成，共跟踪 {len(analyzer.trajectories)} 个目标")

if __name__ == "__main__":
    main()