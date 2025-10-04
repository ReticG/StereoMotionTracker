#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
极简低延迟校准工具 - 快照模式
不显示实时视频，只在按键时采集图像
"""

import cv2
import numpy as np
import pickle
import os
import time

class QuickStereoCalibration:
    def __init__(self):
        # 摄像头参数
        self.left_ip = "169.254.96.47"
        self.right_ip = "169.254.110.175"

        # 棋盘格参数
        self.pattern_size = (8, 5)  # 内角点数量（列，行）
        self.square_size = 30.0  # 每个格子的大小（mm）

        # 校准数据
        self.image_points_left = []
        self.image_points_right = []
        self.object_points = []

        # 准备对象点
        self.objp = np.zeros((self.pattern_size[0] * self.pattern_size[1], 3), np.float32)
        self.objp[:, :2] = np.mgrid[0:self.pattern_size[0], 0:self.pattern_size[1]].T.reshape(-1, 2)
        self.objp *= self.square_size

    def connect_cameras(self):
        """连接摄像头"""
        print("\n连接双摄像头...")
        print(f"左摄像头: {self.left_ip}")
        print(f"右摄像头: {self.right_ip}")

        left_url = f"rtsp://admin:gjc200205@{self.left_ip}:554/Streaming/Channels/101"
        right_url = f"rtsp://admin:gjc200205@{self.right_ip}:554/Streaming/Channels/101"

        self.left_cap = cv2.VideoCapture(left_url, cv2.CAP_FFMPEG)
        self.right_cap = cv2.VideoCapture(right_url, cv2.CAP_FFMPEG)

        if not self.left_cap.isOpened() or not self.right_cap.isOpened():
            print("❌ 错误：无法连接摄像头")
            return False

        # 最小缓冲
        self.left_cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        self.right_cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        print("✅ 双摄像头连接成功！")
        return True

    def capture_one_pair(self):
        """采集一对图像（快照模式）"""
        # 刷新缓冲区10次，获取最新帧
        for _ in range(10):
            self.left_cap.grab()
            self.right_cap.grab()

        ret_left, left_frame = self.left_cap.retrieve()
        ret_right, right_frame = self.right_cap.retrieve()

        if not ret_left or not ret_right:
            return None, None, False, False

        # 转灰度
        gray_left = cv2.cvtColor(left_frame, cv2.COLOR_BGR2GRAY)
        gray_right = cv2.cvtColor(right_frame, cv2.COLOR_BGR2GRAY)

        # 查找角点
        flags = cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE
        ret_left, corners_left = cv2.findChessboardCorners(gray_left, self.pattern_size, flags=flags)
        ret_right, corners_right = cv2.findChessboardCorners(gray_right, self.pattern_size, flags=flags)

        # 显示检测结果
        if ret_left and ret_right:
            # 精细化角点
            criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)
            corners_left = cv2.cornerSubPix(gray_left, corners_left, (11, 11), (-1, -1), criteria)
            corners_right = cv2.cornerSubPix(gray_right, corners_right, (11, 11), (-1, -1), criteria)

            # 绘制检测结果用于确认
            display_left = left_frame.copy()
            display_right = right_frame.copy()
            cv2.drawChessboardCorners(display_left, self.pattern_size, corners_left, ret_left)
            cv2.drawChessboardCorners(display_right, self.pattern_size, corners_right, ret_right)

            # 显示
            display_left = cv2.resize(display_left, (960, 540))
            display_right = cv2.resize(display_right, (960, 540))
            combined = np.hstack([display_left, display_right])
            cv2.imshow('Captured Image', combined)
            cv2.waitKey(1000)  # 显示1秒
            cv2.destroyAllWindows()

            return corners_left, corners_right, True, True
        else:
            return None, None, ret_left, ret_right

    def capture_images_interactive(self, num_images=25):
        """交互式采集（无延迟模式）"""
        print("\n" + "="*60)
        print("  快照模式校准 - 按需采集，无实时视频延迟")
        print("="*60)
        print("\n采集要求：")
        print("- 覆盖5个位置：左、中、右、上、下")
        print("- 覆盖3种距离：近(1-2m)、中(3-5m)、远(5-10m)")
        print("- 覆盖5种角度：正面、左倾、右倾、上倾、下倾")
        print("\n操作说明：")
        print("  1. 放置棋盘格到指定位置")
        print("  2. 保持静止3秒")
        print("  3. 按 ENTER 键采集当前位置")
        print("  4. 采集完成后输入 'q' 退出（至少15对）")
        print("\n" + "="*60 + "\n")

        count = 0

        while count < num_images:
            print(f"\n[{count}/{num_images}] 当前位置建议：", end="")

            # 给出位置建议
            if count < 5:
                positions = ["画面左侧", "画面中央", "画面右侧", "画面上部", "画面下部"]
                print(f"近距离(1-2m) - {positions[count % 5]} - 正面")
            elif count < 10:
                positions = ["画面左侧", "画面中央", "画面右侧", "画面上部", "画面下部"]
                print(f"近距离(1-2m) - {positions[count % 5]} - 倾斜20°")
            elif count < 15:
                positions = ["画面左侧", "画面中央", "画面右侧", "画面上部", "画面下部"]
                print(f"中距离(3-5m) - {positions[count % 5]} - 正面")
            elif count < 20:
                positions = ["画面左侧", "画面中央", "画面右侧", "画面上部", "画面下部"]
                print(f"中距离(3-5m) - {positions[count % 5]} - 倾斜20°")
            else:
                print(f"远距离(5-10m) - 随机位置和角度")

            cmd = input("  准备好后按 ENTER 采集，或输入 'q' 退出: ").strip().lower()

            if cmd == 'q':
                if count >= 15:
                    print(f"\n✅ 采集完成！共 {count} 对图像")
                    break
                else:
                    print(f"\n⚠️  至少需要15对图像，当前只有 {count} 对")
                    continue

            print("  📸 正在采集...")
            corners_left, corners_right, ret_left, ret_right = self.capture_one_pair()

            if ret_left and ret_right:
                self.image_points_left.append(corners_left)
                self.image_points_right.append(corners_right)
                self.object_points.append(self.objp)
                count += 1
                print(f"  ✅ 采集成功！已保存第 {count} 对图像")
            else:
                print(f"  ❌ 检测失败：左={ret_left}, 右={ret_right}")
                print("  提示：确保棋盘格完全在画面内，清晰可见")
                retry = input("  是否重试当前位置？(y/n): ").strip().lower()
                if retry != 'y':
                    continue

        if count < 15:
            print(f"\n❌ 图像数量不足！需要至少15对，当前只有 {count} 对")
            return False

        self.img_shape = (1920, 1080)  # 使用原始分辨率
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
    print("  快照模式立体校准工具 - StereoMotion Tracker v2.4.0")
    print("  (无实时视频延迟)")
    print("="*60)

    calibrator = QuickStereoCalibration()

    try:
        # 1. 连接摄像头
        if not calibrator.connect_cameras():
            return

        time.sleep(1)

        # 2. 采集图像
        if not calibrator.capture_images_interactive(25):
            return

        # 3. 执行校准
        if not calibrator.calibrate():
            print("\n⚠️  校准质量不佳，建议重新校准")
            response = input("是否仍要保存校准文件？ (y/n): ")
            if response.lower() != 'y':
                return

        # 4. 保存结果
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
