#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简化版立体校准工具 - 命令行版本
"""

import cv2
import numpy as np
import pickle
import os
import time
import socket

class SimpleStereoCalibration:
    def __init__(self):
        # 摄像头参数（会被自动检测覆盖）
        self.left_ip = "169.254.96.47"  # 左摄像头
        self.right_ip = "169.254.111.95"  # 右摄像头

        # 棋盘格参数
        self.pattern_size = (8, 5)  # 内角点数量（列，行）- 改为8×5
        self.square_size = 30.0  # 每个格子的大小（mm）

        # 校准数据
        self.image_pairs = []
        self.image_points_left = []
        self.image_points_right = []
        self.object_points = []

        # 准备对象点
        self.objp = np.zeros((self.pattern_size[0] * self.pattern_size[1], 3), np.float32)
        self.objp[:, :2] = np.mgrid[0:self.pattern_size[0], 0:self.pattern_size[1]].T.reshape(-1, 2)
        self.objp *= self.square_size

    def scan_cameras(self):
        """自动扫描并检测摄像头IP"""
        print("\n" + "="*60)
        print("  自动扫描海康威视摄像头")
        print("="*60)
        print("\n正在扫描局域网 169.254.x.x ...")
        print("这需要约30-60秒，请耐心等待...\n")

        found_cameras = []

        # 快速扫描常见IP范围
        common_ranges = [
            (96, range(1, 50)),      # 169.254.96.x
            (96, range(220, 230)),
            (110, range(160, 180)),  # 169.254.110.x
            (111, range(90, 100)),   # 169.254.111.x
            (120, range(220, 230)),  # 169.254.120.x
        ]

        for third_octet, ip_range in common_ranges:
            for last_octet in ip_range:
                ip = f"169.254.{third_octet}.{last_octet}"
                if self.check_rtsp_port(ip):
                    print(f"  ✅ 发现摄像头: {ip}")
                    found_cameras.append(ip)

        print("\n" + "="*60)
        print(f"扫描完成！找到 {len(found_cameras)} 个摄像头")
        print("="*60)

        return found_cameras

    def check_rtsp_port(self, ip, port=554, timeout=0.2):
        """检查IP的RTSP端口是否开放"""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout)
            result = sock.connect_ex((ip, port))
            sock.close()
            return result == 0
        except:
            return False

    def auto_detect_cameras(self):
        """自动检测并配置摄像头"""
        cameras = self.scan_cameras()

        if len(cameras) == 0:
            print("\n❌ 未找到任何摄像头！")
            print("\n请检查：")
            print("  1. 摄像头是否通电")
            print("  2. 网线是否连接")
            print("  3. 网络适配器是否正常")
            return False

        elif len(cameras) == 1:
            print(f"\n⚠️  只找到1个摄像头: {cameras[0]}")
            print("需要2个摄像头才能进行立体校准")
            return False

        elif len(cameras) == 2:
            # 自动分配（按IP降序，大的在左，小的在右）
            cameras.sort(reverse=True)
            self.left_ip = cameras[0]
            self.right_ip = cameras[1]

            print(f"\n✅ 自动配置：")
            print(f"  左摄像头: {self.left_ip}")
            print(f"  右摄像头: {self.right_ip}")
            print("\n如果左右分配错误，请手动修改脚本中的IP顺序")
            return True

        else:
            # 找到多个摄像头，让用户选择
            print(f"\n发现 {len(cameras)} 个摄像头：")
            for i, ip in enumerate(cameras, 1):
                print(f"  {i}. {ip}")

            try:
                left_choice = int(input("\n左摄像头编号（1-{}）: ".format(len(cameras))))
                right_choice = int(input("右摄像头编号（1-{}）: ".format(len(cameras))))

                if 1 <= left_choice <= len(cameras) and 1 <= right_choice <= len(cameras):
                    self.left_ip = cameras[left_choice - 1]
                    self.right_ip = cameras[right_choice - 1]

                    print(f"\n✅ 已配置：")
                    print(f"  左摄像头: {self.left_ip}")
                    print(f"  右摄像头: {self.right_ip}")
                    return True
                else:
                    print("\n❌ 无效的选择")
                    return False
            except:
                print("\n❌ 输入错误")
                return False

    def connect_cameras(self):
        """连接摄像头"""
        print("\n连接双摄像头...")
        print(f"左摄像头: {self.left_ip}")
        print(f"右摄像头: {self.right_ip}")

        left_url = f"rtsp://admin:gjc200205@{self.left_ip}:554/Streaming/Channels/101"
        right_url = f"rtsp://admin:gjc200205@{self.right_ip}:554/Streaming/Channels/101"

        self.left_cap = cv2.VideoCapture(left_url, cv2.CAP_FFMPEG)
        self.right_cap = cv2.VideoCapture(right_url, cv2.CAP_FFMPEG)

        if not self.left_cap.isOpened():
            print("❌ 错误：无法连接左摄像头")
            return False

        if not self.right_cap.isOpened():
            print("❌ 错误：无法连接右摄像头")
            self.left_cap.release()
            return False

        # 优化RTSP流设置，减少延迟
        self.left_cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        self.right_cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        self.left_cap.set(cv2.CAP_PROP_FPS, 30)
        self.right_cap.set(cv2.CAP_PROP_FPS, 30)

        print("✅ 双摄像头连接成功！")
        print("⏳ 正在优化延迟，请稍候...")

        # 刷新缓冲区
        for _ in range(5):
            self.left_cap.grab()
            self.right_cap.grab()

        print("✅ 优化完成！")
        return True

    def reconnect_camera(self, camera_name, cap, url):
        """重连摄像头"""
        print(f"⏳ 正在重连{camera_name}...")
        cap.release()
        time.sleep(1)
        new_cap = cv2.VideoCapture(url, cv2.CAP_FFMPEG)
        if new_cap.isOpened():
            new_cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            print(f"✅ {camera_name}重连成功")
            return new_cap
        else:
            print(f"❌ {camera_name}重连失败")
            return None

    def capture_images(self, num_images=15):
        """采集标定图像"""
        print(f"\n开始采集 {num_images} 对标定图像")
        print("\n采集指南（推荐15对高质量图像）：")
        print("- 阶段一：近距离(1.5m) - 5个位置（左、中、右、上、下）")
        print("- 阶段二：中距离(2.5-3m) - 5个位置+角度")
        print("- 阶段三：倾斜角度(1.5m) - 5个角度变化")
        print("\n" + "="*60)
        print("⚠️  重要：请先用鼠标点击OpenCV窗口，确保窗口获得焦点！")
        print("="*60)
        print("\n按键说明：")
        print("  SPACE 键 = 采集图像")
        print("  Q 键     = 结束采集（至少15对）")
        print("\n等待按键中...\n")

        count = 0
        error_count = 0
        max_errors = 5

        left_url = f"rtsp://admin:gjc200205@{self.left_ip}:554/Streaming/Channels/101"
        right_url = f"rtsp://admin:gjc200205@{self.right_ip}:554/Streaming/Channels/101"

        while count < num_images:
            # 主动刷新缓冲区（每次循环刷新5帧）
            try:
                for _ in range(5):
                    self.left_cap.grab()
                    self.right_cap.grab()

                # 读取最新帧
                ret_left, left_frame = self.left_cap.retrieve()
                ret_right, right_frame = self.right_cap.retrieve()

                if not ret_left or not ret_right:
                    error_count += 1
                    if error_count >= max_errors:
                        print(f"❌ 连续{max_errors}次读取失败，尝试重连...")

                        # 重连左摄像头
                        if not ret_left:
                            new_cap = self.reconnect_camera("左摄像头", self.left_cap, left_url)
                            if new_cap:
                                self.left_cap = new_cap
                            else:
                                print("❌ 左摄像头重连失败，无法继续")
                                return False

                        # 重连右摄像头
                        if not ret_right:
                            new_cap = self.reconnect_camera("右摄像头", self.right_cap, right_url)
                            if new_cap:
                                self.right_cap = new_cap
                            else:
                                print("❌ 右摄像头重连失败，无法继续")
                                return False

                        error_count = 0
                    continue

                # 成功读取，重置错误计数
                error_count = 0

            except Exception as e:
                print(f"⚠️  读取异常: {e}")
                error_count += 1
                if error_count >= max_errors:
                    print("❌ 错误次数过多，尝试重连...")
                    error_count = 0
                continue

            # 转灰度
            gray_left = cv2.cvtColor(left_frame, cv2.COLOR_BGR2GRAY)
            gray_right = cv2.cvtColor(right_frame, cv2.COLOR_BGR2GRAY)

            # 查找角点（使用更宽松的标志）
            flags = cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE
            ret_left, corners_left = cv2.findChessboardCorners(gray_left, self.pattern_size, flags=flags)
            ret_right, corners_right = cv2.findChessboardCorners(gray_right, self.pattern_size, flags=flags)

            # 绘制预览
            display_left = left_frame.copy()
            display_right = right_frame.copy()

            # 显示检测状态
            left_status = "✅ 左" if ret_left else "❌ 左"
            right_status = "✅ 右" if ret_right else "❌ 右"

            if ret_left and ret_right:
                cv2.drawChessboardCorners(display_left, self.pattern_size, corners_left, ret_left)
                cv2.drawChessboardCorners(display_right, self.pattern_size, corners_right, ret_right)
                status = f"✅ 检测成功 ({left_status} {right_status}) - 按SPACE采集"
            else:
                status = f"❌ 检测失败 ({left_status} {right_status})"

            # 显示状态
            cv2.putText(display_left, status, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            cv2.putText(display_left, f"已采集: {count}/{num_images}", (10, 70), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

            # 调整大小显示
            display_left = cv2.resize(display_left, (960, 540))
            display_right = cv2.resize(display_right, (960, 540))
            combined = np.hstack([display_left, display_right])

            cv2.imshow('Stereo Calibration - Left | Right', combined)

            key = cv2.waitKey(30) & 0xFF  # 增加等待时间到30ms

            # 调试：显示按键
            if key != 255:
                print(f"[调试] 检测到按键: {key} (SPACE=32, Q=113)")

            # SPACE键采集
            if key == 32:  # 检测到SPACE键
                if ret_left and ret_right:
                    print(f"\n⏳ 正在同步采集...")

                    # 强制同步：大量刷新后同时读取
                    for _ in range(30):
                        self.left_cap.grab()
                        self.right_cap.grab()

                    # 同时读取最新帧
                    ret_sync_left, sync_left = self.left_cap.retrieve()
                    ret_sync_right, sync_right = self.right_cap.retrieve()

                    if not ret_sync_left or not ret_sync_right:
                        print("⚠️  同步采集失败，使用缓存帧")
                        sync_left = left_frame
                        sync_right = right_frame

                    # 转灰度
                    gray_sync_left = cv2.cvtColor(sync_left, cv2.COLOR_BGR2GRAY)
                    gray_sync_right = cv2.cvtColor(sync_right, cv2.COLOR_BGR2GRAY)

                    # 重新检测角点（使用同步后的图像）
                    ret_sync_left, corners_sync_left = cv2.findChessboardCorners(gray_sync_left, self.pattern_size, flags=flags)
                    ret_sync_right, corners_sync_right = cv2.findChessboardCorners(gray_sync_right, self.pattern_size, flags=flags)

                    if not ret_sync_left or not ret_sync_right:
                        print("⚠️  同步后检测失败，请重试")
                        continue

                    # 精细化角点（使用同步后的角点）
                    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)
                    corners_left = cv2.cornerSubPix(gray_sync_left, corners_sync_left, (11, 11), (-1, -1), criteria)
                    corners_right = cv2.cornerSubPix(gray_sync_right, corners_sync_right, (11, 11), (-1, -1), criteria)

                    # 保存
                    self.image_points_left.append(corners_left)
                    self.image_points_right.append(corners_right)
                    self.object_points.append(self.objp)
                    count += 1

                    print(f"✅ 已采集第 {count} 对图像")

                    # 短暂闪烁提示
                    cv2.imshow('Stereo Calibration - Left | Right', np.ones_like(combined) * 255)
                    cv2.waitKey(200)

                    # 快速刷新缓冲区，更新到最新画面
                    print("   ⏳ 刷新画面中...")
                    for _ in range(15):
                        self.left_cap.grab()
                        self.right_cap.grab()
                    print("   ✅ 画面已更新，可以移动棋盘格到下一个位置")
                else:
                    print(f"⚠️  无法采集：左摄像头检测={ret_left}, 右摄像头检测={ret_right}")
                    print(f"   请确保棋盘格完全在画面内，清晰可见")

            # Q键退出 (支持大小写)
            elif key == 113 or key == 81:  # q或Q
                if count >= 15:
                    print(f"\n✅ 采集完成！共 {count} 对图像")
                    break
                else:
                    print(f"\n⚠️  至少需要15对图像，当前只有 {count} 对")
                    print("继续采集...")

        cv2.destroyAllWindows()

        if count < 15:
            print(f"\n❌ 图像数量不足！需要至少15对，当前只有 {count} 对")
            return False

        self.img_shape = gray_left.shape[::-1]
        return True

    def calibrate(self):
        """执行校准"""
        print("\n开始校准计算...")
        print("这可能需要1-2分钟，请耐心等待...\n")

        # 单目校准 - 左摄像头
        print("1/5 左摄像头单目校准...")
        ret_left, K_left, dist_left, rvecs_left, tvecs_left = cv2.calibrateCamera(
            self.object_points, self.image_points_left, self.img_shape, None, None
        )
        print(f"   重投影误差: {ret_left:.4f} 像素")

        # 单目校准 - 右摄像头
        print("2/5 右摄像头单目校准...")
        ret_right, K_right, dist_right, rvecs_right, tvecs_right = cv2.calibrateCamera(
            self.object_points, self.image_points_right, self.img_shape, None, None
        )
        print(f"   重投影误差: {ret_right:.4f} 像素")

        # 立体校准
        print("3/5 立体校准...")
        flags = cv2.CALIB_FIX_INTRINSIC
        criteria_stereo = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 1e-6)

        ret_stereo, K_left, dist_left, K_right, dist_right, R, T, E, F = cv2.stereoCalibrate(
            self.object_points,
            self.image_points_left,
            self.image_points_right,
            K_left, dist_left,
            K_right, dist_right,
            self.img_shape,
            criteria=criteria_stereo,
            flags=flags
        )
        print(f"   重投影误差: {ret_stereo:.4f} 像素")

        # 立体校正
        print("4/5 立体校正...")
        R1, R2, P1, P2, Q, roi_left, roi_right = cv2.stereoRectify(
            K_left, dist_left,
            K_right, dist_right,
            self.img_shape, R, T,
            alpha=0
        )

        # 生成映射表
        print("5/5 生成校正映射表...")
        map_left_x, map_left_y = cv2.initUndistortRectifyMap(
            K_left, dist_left, R1, P1, self.img_shape, cv2.CV_32FC1
        )
        map_right_x, map_right_y = cv2.initUndistortRectifyMap(
            K_right, dist_right, R2, P2, self.img_shape, cv2.CV_32FC1
        )

        # 计算基线和焦距
        baseline = abs(T[0][0])  # mm
        focal_length = P1[0, 0]  # 像素

        print("\n" + "="*60)
        print("校准完成！")
        print("="*60)
        print(f"✅ 重投影误差: {ret_stereo:.4f} 像素")

        if ret_stereo < 0.5:
            print("   质量评价: ⭐⭐⭐ 优秀")
        elif ret_stereo < 1.0:
            print("   质量评价: ⭐⭐ 很好")
        elif ret_stereo < 1.5:
            print("   质量评价: ⭐ 可用")
        else:
            print("   质量评价: ⚠️  建议重新校准")

        print(f"\n基线距离: {baseline:.2f} mm")
        print(f"焦距: {focal_length:.2f} 像素")
        print("="*60 + "\n")

        # 保存校准结果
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
            'map_left_x': map_left_x,
            'map_left_y': map_left_y,
            'map_right_x': map_right_x,
            'map_right_y': map_right_y,
            'baseline': baseline,
            'focal_length': focal_length,
            'reprojection_error': ret_stereo,
            'image_size': self.img_shape
        }

        return ret_stereo < 1.5

    def save_calibration(self, filename='stereo_calibration.pkl'):
        """保存校准文件"""
        if self.calibration_result is None:
            print("❌ 错误：没有校准结果")
            return False

        try:
            with open(filename, 'wb') as f:
                pickle.dump(self.calibration_result, f)
            print(f"\n✅ 校准文件已保存: {filename}")
            print(f"   文件大小: {os.path.getsize(filename) / 1024:.2f} KB")
            return True
        except Exception as e:
            print(f"❌ 保存失败: {e}")
            return False

    def cleanup(self):
        """清理资源"""
        if self.left_cap is not None:
            self.left_cap.release()
        if self.right_cap is not None:
            self.right_cap.release()
        cv2.destroyAllWindows()

def main():
    print("="*60)
    print("    立体校准工具 - StereoMotion Tracker v2.4.0")
    print("="*60)

    calibrator = SimpleStereoCalibration()

    try:
        # 1. 自动检测摄像头IP
        if not calibrator.auto_detect_cameras():
            print("\n⚠️  摄像头检测失败，程序退出")
            return

        # 2. 连接摄像头
        if not calibrator.connect_cameras():
            return

        time.sleep(1)

        # 3. 采集图像
        if not calibrator.capture_images(15):
            return

        # 4. 执行校准
        if not calibrator.calibrate():
            print("\n⚠️  校准质量不佳，建议重新校准")
            response = input("是否仍要保存校准文件？ (y/n): ")
            if response.lower() != 'y':
                return

        # 5. 保存结果
        calibrator.save_calibration()

        print("\n✅ 校准流程完成！")
        print("\n下一步：")
        print("1. 双击运行: run_calibrated_app.bat")
        print("2. 点击'加载校准'，选择 stereo_calibration.pkl")
        print("3. 初始化系统并启动检测")

    except KeyboardInterrupt:
        print("\n\n⚠️  用户中断")
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()
    finally:
        calibrator.cleanup()

if __name__ == '__main__':
    main()
