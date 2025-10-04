#!/usr/bin/env python3
import cv2
import numpy as np
import time
import os
from camera_config import LEFT_CAMERA_URL, RIGHT_CAMERA_URL, SQUARE_SIZE, CHECKERBOARD_SIZE

class ImprovedStereoCalibrationCapture:
    """改进的立体校准图像采集器"""

    def __init__(self):
        self.left_url = LEFT_CAMERA_URL
        self.right_url = RIGHT_CAMERA_URL
        self.square_size = SQUARE_SIZE
        self.checkerboard_size = CHECKERBOARD_SIZE

        self.left_cap = None
        self.right_cap = None
        self.image_count = 0
        self.output_dir = "calibration_images_30mm"

        os.makedirs(self.output_dir, exist_ok=True)

        print(f"改进版立体校准采集工具")
        print(f"="*50)
        print(f"标定板参数:")
        print(f"  - 方格尺寸: {self.square_size * 1000}mm")
        print(f"  - 角点网格: {self.checkerboard_size[0]}x{self.checkerboard_size[1]}")
        print(f"  - 输出目录: {self.output_dir}")

    def initialize_cameras(self):
        """初始化摄像头"""
        print("\n初始化双摄像头...")
        self.left_cap = cv2.VideoCapture(self.left_url)
        self.right_cap = cv2.VideoCapture(self.right_url)

        # 设置参数
        self.left_cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        self.right_cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        self.left_cap.set(cv2.CAP_PROP_FPS, 15)
        self.right_cap.set(cv2.CAP_PROP_FPS, 15)

        time.sleep(2)

        # 测试连接
        ret_left, left_frame = self.left_cap.read()
        ret_right, right_frame = self.right_cap.read()

        if ret_left and ret_right:
            print("✅ 摄像头初始化成功")
            return True
        else:
            print("❌ 摄像头初始化失败")
            return False

    def enhanced_checkerboard_detection(self, image):
        """增强的角点检测功能"""
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image

        # 方法1: 标准检测
        ret1, corners1 = cv2.findChessboardCorners(gray, self.checkerboard_size, None)

        # 方法2: 使用增强标志
        flags = (cv2.CALIB_CB_ADAPTIVE_THRESH +
                cv2.CALIB_CB_NORMALIZE_IMAGE +
                cv2.CALIB_CB_FILTER_QUADS)
        ret2, corners2 = cv2.findChessboardCorners(gray, self.checkerboard_size, flags)

        # 方法3: 预处理后检测
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
        enhanced = clahe.apply(gray)
        ret3, corners3 = cv2.findChessboardCorners(enhanced, self.checkerboard_size, flags)

        # 返回最佳结果
        if ret1:
            return ret1, corners1, "标准检测"
        elif ret2:
            return ret2, corners2, "增强检测"
        elif ret3:
            return ret3, corners3, "预处理检测"
        else:
            return False, None, "检测失败"

    def real_time_checkerboard_feedback(self):
        """实时角点检测反馈"""
        print("\n="*60)
        print("实时角点检测模式")
        print("="*60)
        print("请按照以下步骤操作:")
        print("1. 将标定板放在摄像头前方")
        print("2. 观察检测状态，调整位置直到检测成功")
        print("3. 检测成功后按 's' 键保存图像")
        print("4. 按 'q' 键退出")
        print("5. 按 'r' 键重新开始检测")

        detection_count = 0
        consecutive_detections = 0

        while True:
            ret_left, left_frame = self.left_cap.read()
            ret_right, right_frame = self.right_cap.read()

            if not (ret_left and ret_right):
                print("❌ 无法获取图像")
                time.sleep(0.1)
                continue

            # 检测角点
            left_ret, left_corners, left_method = self.enhanced_checkerboard_detection(left_frame)
            right_ret, right_corners, right_method = self.enhanced_checkerboard_detection(right_frame)

            detection_count += 1

            # 显示检测状态
            if detection_count % 10 == 0:  # 每10帧显示一次状态
                left_status = "✅" if left_ret else "❌"
                right_status = "✅" if right_ret else "❌"
                print(f"\r检测状态 - 左: {left_status} ({left_method}) | 右: {right_status} ({right_method}) | 连续成功: {consecutive_detections}", end="", flush=True)

            # 计算连续成功检测次数
            if left_ret and right_ret:
                consecutive_detections += 1
            else:
                consecutive_detections = 0

            # 如果连续检测成功多次，提示可以保存
            if consecutive_detections == 30:  # 约2秒的连续检测
                print(f"\n🎉 标定板检测稳定！按 's' 保存当前图像")

            # 保存带角点的预览图
            if left_ret:
                left_preview = left_frame.copy()
                cv2.drawChessboardCorners(left_preview, self.checkerboard_size, left_corners, left_ret)
                cv2.imwrite("real_time_preview_left.jpg", left_preview)

            if right_ret:
                right_preview = right_frame.copy()
                cv2.drawChessboardCorners(right_preview, self.checkerboard_size, right_corners, right_ret)
                cv2.imwrite("real_time_preview_right.jpg", right_preview)

            # 检查键盘输入（在WSL中可能不工作，所以使用文件方式）
            # 创建一个简单的命令文件系统
            if os.path.exists("capture_command.txt"):
                with open("capture_command.txt", "r") as f:
                    cmd = f.read().strip().lower()

                if cmd == "s" and left_ret and right_ret:
                    # 保存图像
                    self.save_calibration_pair(left_frame, right_frame, left_corners, right_corners)
                    consecutive_detections = 0
                elif cmd == "q":
                    break
                elif cmd == "r":
                    consecutive_detections = 0
                    print("\n重新开始检测...")

                # 删除命令文件
                os.remove("capture_command.txt")

            time.sleep(0.03)  # 约30fps

    def save_calibration_pair(self, left_frame, right_frame, left_corners, right_corners):
        """保存校准图像对"""
        self.image_count += 1

        left_filename = f"{self.output_dir}/left_{self.image_count:02d}.jpg"
        right_filename = f"{self.output_dir}/right_{self.image_count:02d}.jpg"

        # 保存原始图像
        cv2.imwrite(left_filename, left_frame)
        cv2.imwrite(right_filename, right_frame)

        # 保存带角点的图像用于验证
        left_corners_img = left_frame.copy()
        right_corners_img = right_frame.copy()
        cv2.drawChessboardCorners(left_corners_img, self.checkerboard_size, left_corners, True)
        cv2.drawChessboardCorners(right_corners_img, self.checkerboard_size, right_corners, True)

        cv2.imwrite(f"{self.output_dir}/left_{self.image_count:02d}_corners.jpg", left_corners_img)
        cv2.imwrite(f"{self.output_dir}/right_{self.image_count:02d}_corners.jpg", right_corners_img)

        # 计算图像质量指标
        left_gray = cv2.cvtColor(left_frame, cv2.COLOR_BGR2GRAY)
        right_gray = cv2.cvtColor(right_frame, cv2.COLOR_BGR2GRAY)

        left_sharpness = cv2.Laplacian(left_gray, cv2.CV_64F).var()
        right_sharpness = cv2.Laplacian(right_gray, cv2.CV_64F).var()

        print(f"\n✅ 图像对 {self.image_count:02d} 已保存")
        print(f"   左图: {left_filename} (清晰度: {left_sharpness:.1f})")
        print(f"   右图: {right_filename} (清晰度: {right_sharpness:.1f})")
        print(f"   进度: {self.image_count}/20")

        if self.image_count >= 20:
            print("🎉 已采集足够的校准图像！")
            return True

        return False

    def quick_capture_mode(self):
        """快速采集模式"""
        print("\n="*60)
        print("快速校准采集模式")
        print("="*60)
        print("该模式将连续采集20对校准图像")
        print("请按以下提示调整标定板位置")

        poses = [
            "正对摄像头，距离3米",
            "正对摄像头，距离5米",
            "正对摄像头，距离7米",
            "左倾斜15度",
            "右倾斜15度",
            "上倾斜15度",
            "下倾斜15度",
            "顺时针旋转20度",
            "逆时针旋转20度",
            "画面左上角",
            "画面右上角",
            "画面左下角",
            "画面右下角",
            "距离近+左倾斜",
            "距离远+右倾斜",
            "上倾斜+左移",
            "下倾斜+右移",
            "自由角度1",
            "自由角度2",
            "最后一个姿势"
        ]

        for i, pose in enumerate(poses):
            print(f"\n姿势 {i+1}/20: {pose}")
            print("等待角点检测...")

            # 等待检测成功
            while True:
                ret_left, left_frame = self.left_cap.read()
                ret_right, right_frame = self.right_cap.read()

                if not (ret_left and ret_right):
                    continue

                left_ret, left_corners, left_method = self.enhanced_checkerboard_detection(left_frame)
                right_ret, right_corners, right_method = self.enhanced_checkerboard_detection(right_frame)

                if left_ret and right_ret:
                    print("✅ 角点检测成功，自动保存...")
                    finished = self.save_calibration_pair(left_frame, right_frame, left_corners, right_corners)
                    if finished:
                        return
                    break
                else:
                    print(f"\r❌ 等待检测... 左:{left_method} 右:{right_method}", end="", flush=True)
                    time.sleep(0.5)

    def generate_final_report(self):
        """生成最终报告"""
        print(f"\n🎉 校准图像采集完成！")
        print(f"共采集 {self.image_count} 对图像")
        print(f"图像保存位置: {self.output_dir}/")

        # 验证所有图像的角点检测
        print("\n验证已保存的图像...")
        success_count = 0

        for i in range(1, self.image_count + 1):
            left_img = cv2.imread(f"{self.output_dir}/left_{i:02d}.jpg")
            right_img = cv2.imread(f"{self.output_dir}/right_{i:02d}.jpg")

            left_ret, _, _ = self.enhanced_checkerboard_detection(left_img)
            right_ret, _, _ = self.enhanced_checkerboard_detection(right_img)

            if left_ret and right_ret:
                success_count += 1
                status = "✅"
            else:
                status = "⚠️"

            print(f"图像对 {i:02d}: {status}")

        print(f"\n质量报告:")
        print(f"- 成功检测: {success_count}/{self.image_count} ({success_count/self.image_count*100:.1f}%)")
        print(f"- 建议重新采集检测失败的图像对")

        if success_count >= 15:
            print("✅ 校准数据质量良好，可以进行立体校准计算")
        else:
            print("⚠️ 建议重新采集更多高质量图像")

    def cleanup(self):
        """清理资源"""
        if self.left_cap:
            self.left_cap.release()
        if self.right_cap:
            self.right_cap.release()
        print("摄像头资源已释放")

def main():
    """主函数"""
    capture = ImprovedStereoCalibrationCapture()

    if not capture.initialize_cameras():
        return

    print("\n请选择采集模式:")
    print("1. 实时反馈模式 (手动控制)")
    print("2. 快速采集模式 (自动检测)")

    # 由于WSL环境限制，默认使用实时反馈模式
    mode = "1"  # 可以通过环境变量或配置文件改变

    try:
        if mode == "1":
            print("\n创建命令文件进行控制:")
            print("- echo 's' > capture_command.txt  # 保存当前图像")
            print("- echo 'q' > capture_command.txt  # 退出程序")
            print("- echo 'r' > capture_command.txt  # 重新开始检测")
            capture.real_time_checkerboard_feedback()
        else:
            capture.quick_capture_mode()

        capture.generate_final_report()

    except KeyboardInterrupt:
        print("\n程序被用户中断")
    finally:
        capture.cleanup()

if __name__ == "__main__":
    main()