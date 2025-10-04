#!/usr/bin/env python3
import cv2
import numpy as np
import time
import os
from camera_config import LEFT_CAMERA_URL, RIGHT_CAMERA_URL, SQUARE_SIZE, CHECKERBOARD_SIZE

class Calibration8x5Capture:
    """8x5标定板校准图像采集器"""

    def __init__(self):
        self.left_url = LEFT_CAMERA_URL
        self.right_url = RIGHT_CAMERA_URL
        self.square_size = SQUARE_SIZE
        self.checkerboard_size = CHECKERBOARD_SIZE  # (8, 5)

        self.left_cap = None
        self.right_cap = None
        self.image_count = 0
        self.output_dir = "calibration_images_8x5"

        os.makedirs(self.output_dir, exist_ok=True)

        print("🎯 8x5标定板立体校准采集工具")
        print("="*50)
        print(f"✅ 标定板配置已修正:")
        print(f"  - 角点网格: {self.checkerboard_size[0]}x{self.checkerboard_size[1]} (8x5)")
        print(f"  - 方格尺寸: {self.square_size * 1000}mm")
        print(f"  - 输出目录: {self.output_dir}")

    def initialize_cameras(self):
        """初始化摄像头"""
        print("\n初始化双摄像头...")
        self.left_cap = cv2.VideoCapture(self.left_url)
        self.right_cap = cv2.VideoCapture(self.right_url)

        self.left_cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        self.right_cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        self.left_cap.set(cv2.CAP_PROP_FPS, 15)
        self.right_cap.set(cv2.CAP_PROP_FPS, 15)

        time.sleep(2)

        ret_left, left_frame = self.left_cap.read()
        ret_right, right_frame = self.right_cap.read()

        if ret_left and ret_right:
            print("✅ 摄像头初始化成功")
            return True
        else:
            print("❌ 摄像头初始化失败")
            return False

    def detect_checkerboard(self, image):
        """使用最佳参数检测8x5标定板"""
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image

        # 使用诊断中发现的最佳配置
        ret, corners = cv2.findChessboardCorners(gray, self.checkerboard_size, None)

        if ret:
            # 角点精细化
            criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)
            corners = cv2.cornerSubPix(gray, corners, (11,11), (-1,-1), criteria)

        return ret, corners

    def quick_calibration_capture(self):
        """快速校准采集模式 - 针对8x5标定板优化"""
        print("\n" + "="*60)
        print("8x5标定板快速校准采集")
        print("="*60)
        print("目标：采集20对高质量校准图像")

        poses = [
            "正对摄像头，距离3米",
            "正对摄像头，距离5米",
            "正对摄像头，距离7米",
            "左倾斜15度",
            "右倾斜15度",
            "上倾斜15度",
            "下倾斜15度",
            "顺时针旋转15度",
            "逆时针旋转15度",
            "画面左上角区域",
            "画面右上角区域",
            "画面左下角区域",
            "画面右下角区域",
            "距离近+左倾斜",
            "距离远+右倾斜",
            "上倾斜+左移",
            "下倾斜+右移",
            "自由角度组合1",
            "自由角度组合2",
            "最终姿势"
        ]

        for i, pose in enumerate(poses):
            print(f"\n📍 姿势 {i+1}/20: {pose}")
            print("等待8x5标定板角点检测...")

            attempts = 0
            max_attempts = 60  # 最多等待30秒

            while attempts < max_attempts:
                ret_left, left_frame = self.left_cap.read()
                ret_right, right_frame = self.right_cap.read()

                if not (ret_left and ret_right):
                    attempts += 1
                    continue

                # 检测角点
                left_ret, left_corners = self.detect_checkerboard(left_frame)
                right_ret, right_corners = self.detect_checkerboard(right_frame)

                if left_ret and right_ret:
                    # 计算图像质量
                    left_gray = cv2.cvtColor(left_frame, cv2.COLOR_BGR2GRAY)
                    right_gray = cv2.cvtColor(right_frame, cv2.COLOR_BGR2GRAY)

                    left_sharpness = cv2.Laplacian(left_gray, cv2.CV_64F).var()
                    right_sharpness = cv2.Laplacian(right_gray, cv2.CV_64F).var()

                    print(f"✅ 8x5角点检测成功！自动保存...")

                    # 保存图像
                    self.image_count += 1
                    left_filename = f"{self.output_dir}/left_{self.image_count:02d}.jpg"
                    right_filename = f"{self.output_dir}/right_{self.image_count:02d}.jpg"

                    cv2.imwrite(left_filename, left_frame)
                    cv2.imwrite(right_filename, right_frame)

                    # 保存带角点的验证图像
                    left_corners_img = left_frame.copy()
                    right_corners_img = right_frame.copy()
                    cv2.drawChessboardCorners(left_corners_img, self.checkerboard_size, left_corners, True)
                    cv2.drawChessboardCorners(right_corners_img, self.checkerboard_size, right_corners, True)

                    cv2.imwrite(f"{self.output_dir}/left_{self.image_count:02d}_corners.jpg", left_corners_img)
                    cv2.imwrite(f"{self.output_dir}/right_{self.image_count:02d}_corners.jpg", right_corners_img)

                    print(f"  📁 左图: {left_filename} (清晰度: {left_sharpness:.1f})")
                    print(f"  📁 右图: {right_filename} (清晰度: {right_sharpness:.1f})")
                    print(f"  📊 进度: {self.image_count}/20")

                    if self.image_count >= 20:
                        print("\n🎉 已采集足够的校准图像！")
                        return True

                    break
                else:
                    attempts += 1
                    left_status = "✅" if left_ret else "❌"
                    right_status = "✅" if right_ret else "❌"
                    print(f"\r  等待检测... 左:{left_status} 右:{right_status} ({attempts}/{max_attempts})", end="", flush=True)
                    time.sleep(0.5)

            if attempts >= max_attempts:
                print(f"\n⚠️ 姿势 {i+1} 检测超时，跳过此姿势")
                print("请调整标定板位置后继续")

        return False

    def verify_collected_images(self):
        """验证已采集的图像质量"""
        print("\n📋 验证已采集的图像...")

        success_count = 0
        failed_images = []

        for i in range(1, self.image_count + 1):
            left_img = cv2.imread(f"{self.output_dir}/left_{i:02d}.jpg")
            right_img = cv2.imread(f"{self.output_dir}/right_{i:02d}.jpg")

            if left_img is None or right_img is None:
                failed_images.append(f"图像对 {i:02d} - 文件读取失败")
                continue

            left_ret, _ = self.detect_checkerboard(left_img)
            right_ret, _ = self.detect_checkerboard(right_img)

            if left_ret and right_ret:
                success_count += 1
                status = "✅"
            else:
                status = "❌"
                failed_images.append(f"图像对 {i:02d} - 角点检测失败")

            print(f"图像对 {i:02d}: {status}")

        print(f"\n📊 质量验证报告:")
        print(f"- 成功检测: {success_count}/{self.image_count} ({success_count/self.image_count*100:.1f}%)")

        if failed_images:
            print(f"- 失败的图像:")
            for failed in failed_images:
                print(f"  {failed}")

        if success_count >= 15:
            print("✅ 校准数据质量优秀！可以进行立体校准计算")
        elif success_count >= 10:
            print("⚠️ 校准数据质量一般，建议重新采集失败的图像")
        else:
            print("❌ 校准数据质量不足，需要重新采集")

        return success_count

    def generate_calibration_report(self):
        """生成校准采集报告"""
        print(f"\n📄 生成校准采集报告...")

        report_content = f'''
# 8x5标定板立体校准采集报告

## 采集信息
- **采集时间**: {time.strftime("%Y-%m-%d %H:%M:%S")}
- **标定板规格**: {self.checkerboard_size[0]}x{self.checkerboard_size[1]} (8x5)
- **方格尺寸**: {self.square_size * 1000}mm
- **采集数量**: {self.image_count} 对图像
- **基线距离**: 850mm

## 文件清单
'''

        # 列出所有文件
        left_files = sorted([f for f in os.listdir(self.output_dir) if f.startswith('left_') and not f.endswith('_corners.jpg')])
        right_files = sorted([f for f in os.listdir(self.output_dir) if f.startswith('right_') and not f.endswith('_corners.jpg')])

        for left_file, right_file in zip(left_files, right_files):
            report_content += f"- {left_file} ↔ {right_file}\n"

        report_content += f'''

## 质量验证
验证结果已显示在控制台中。

## 下一步操作
1. **立体校准计算**: `python stereo_calibration_8x5.py`
2. **深度计算验证**: 验证校准参数的准确性
3. **系统集成**: 集成到完整的障碍物检测系统

## 注意事项
- 所有图像使用8x5标定板配置进行采集
- 已优化角点检测算法以适应当前摄像头和光照条件
- 建议保留带角点标注的验证图像用于质量检查

---
生成时间: {time.strftime("%Y-%m-%d %H:%M:%S")}
'''

        with open(f"{self.output_dir}/calibration_report.md", "w", encoding="utf-8") as f:
            f.write(report_content)

        print(f"✅ 校准报告已保存: {self.output_dir}/calibration_report.md")

    def cleanup(self):
        """清理资源"""
        if self.left_cap:
            self.left_cap.release()
        if self.right_cap:
            self.right_cap.release()
        print("📹 摄像头资源已释放")

def main():
    """主函数"""
    capture = Calibration8x5Capture()

    if not capture.initialize_cameras():
        print("❌ 摄像头初始化失败，程序退出")
        return

    try:
        # 执行快速校准采集
        success = capture.quick_calibration_capture()

        if success:
            # 验证图像质量
            verified_count = capture.verify_collected_images()

            # 生成报告
            capture.generate_calibration_report()

            print(f"\n🎉 校准图像采集完成！")
            print(f"📊 成功采集: {capture.image_count} 对图像")
            print(f"✅ 质量验证: {verified_count} 对通过检测")
            print(f"📁 保存位置: {capture.output_dir}/")
        else:
            print(f"\n⚠️ 校准采集未完全完成")
            print(f"📊 已采集: {capture.image_count} 对图像")

    except KeyboardInterrupt:
        print(f"\n⛔ 采集被用户中断")
        print(f"📊 已采集: {capture.image_count} 对图像")
    finally:
        capture.cleanup()

if __name__ == "__main__":
    main()