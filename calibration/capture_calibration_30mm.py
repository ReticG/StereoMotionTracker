#!/usr/bin/env python3
import cv2
import numpy as np
import time
import os
from camera_config import LEFT_CAMERA_URL, RIGHT_CAMERA_URL, SQUARE_SIZE, CHECKERBOARD_SIZE

class StereoCalibrationCapture:
    """立体校准图像采集器 - 针对30mm标定板优化"""
    
    def __init__(self):
        self.left_url = LEFT_CAMERA_URL
        self.right_url = RIGHT_CAMERA_URL
        self.square_size = SQUARE_SIZE  # 30mm
        self.checkerboard_size = CHECKERBOARD_SIZE  # (9, 6)
        
        self.left_cap = None
        self.right_cap = None
        self.image_count = 0
        self.output_dir = "calibration_images_30mm"
        
        # 创建输出目录
        os.makedirs(self.output_dir, exist_ok=True)
        
        print(f"标定板参数确认:")
        print(f"  - 方格尺寸: {self.square_size * 1000}mm")
        print(f"  - 角点网格: {self.checkerboard_size[0]}x{self.checkerboard_size[1]}")
        print(f"  - 输出目录: {self.output_dir}")
    
    def initialize_cameras(self):
        """初始化摄像头"""
        print("初始化双摄像头...")
        self.left_cap = cv2.VideoCapture(self.left_url)
        self.right_cap = cv2.VideoCapture(self.right_url)
        
        # 优化参数
        self.left_cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        self.right_cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        self.left_cap.set(cv2.CAP_PROP_FPS, 15)
        self.right_cap.set(cv2.CAP_PROP_FPS, 15)
        
        # 等待摄像头稳定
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
    
    def check_checkerboard_visibility(self):
        """检查标定板在画面中的可见性"""
        print("\n检查标定板可见性...")
        print("请将标定板放置在摄像头前，确保在两个画面中都能清晰可见")
        input("按回车键开始检查...")
        
        ret_left, left_frame = self.left_cap.read()
        ret_right, right_frame = self.right_cap.read()
        
        if ret_left and ret_right:
            # 尝试检测角点
            left_gray = cv2.cvtColor(left_frame, cv2.COLOR_BGR2GRAY)
            right_gray = cv2.cvtColor(right_frame, cv2.COLOR_BGR2GRAY)
            
            left_ret, left_corners = cv2.findChessboardCorners(left_gray, self.checkerboard_size, None)
            right_ret, right_corners = cv2.findChessboardCorners(right_gray, self.checkerboard_size, None)
            
            if left_ret and right_ret:
                print("✅ 标定板在两个摄像头中都能正确检测")
                
                # 绘制角点并保存预览
                cv2.drawChessboardCorners(left_frame, self.checkerboard_size, left_corners, left_ret)
                cv2.drawChessboardCorners(right_frame, self.checkerboard_size, right_corners, right_ret)
                
                cv2.imwrite(f'{self.output_dir}/preview_left.jpg', left_frame)
                cv2.imwrite(f'{self.output_dir}/preview_right.jpg', right_frame)
                print("✅ 预览图像已保存")
                
                return True
            else:
                print("❌ 无法检测到标定板角点，请调整位置")
                return False
        return False
    
    def capture_calibration_pair(self, pose_description=""):
        """采集一对校准图像"""
        print(f"\n采集图像对 {self.image_count + 1:02d} - {pose_description}")
        
        # 采集多帧以确保稳定性
        left_frames = []
        right_frames = []
        left_qualities = []
        right_qualities = []
        
        for i in range(8):  # 采集8帧选择最佳
            ret_left, left_frame = self.left_cap.read()
            ret_right, right_frame = self.right_cap.read()
            
            if ret_left and ret_right:
                left_frames.append(left_frame)
                right_frames.append(right_frame)
                
                # 计算图像质量（清晰度）
                left_gray = cv2.cvtColor(left_frame, cv2.COLOR_BGR2GRAY)
                right_gray = cv2.cvtColor(right_frame, cv2.COLOR_BGR2GRAY)
                
                left_quality = cv2.Laplacian(left_gray, cv2.CV_64F).var()
                right_quality = cv2.Laplacian(right_gray, cv2.CV_64F).var()
                
                left_qualities.append(left_quality)
                right_qualities.append(right_quality)
            
            time.sleep(0.05)  # 短暂间隔
        
        if not left_frames or not right_frames:
            print("❌ 采集失败")
            return False
        
        # 选择质量最好的帧
        best_left_idx = np.argmax(left_qualities)
        best_right_idx = np.argmax(right_qualities)
        
        best_left_frame = left_frames[best_left_idx]
        best_right_frame = right_frames[best_right_idx]
        
        # 保存图像
        left_filename = f"{self.output_dir}/left_{self.image_count + 1:02d}.jpg"
        right_filename = f"{self.output_dir}/right_{self.image_count + 1:02d}.jpg"
        
        cv2.imwrite(left_filename, best_left_frame)
        cv2.imwrite(right_filename, best_right_frame)
        
        # 验证角点可检测性
        left_gray = cv2.cvtColor(best_left_frame, cv2.COLOR_BGR2GRAY)
        right_gray = cv2.cvtColor(best_right_frame, cv2.COLOR_BGR2GRAY)
        
        left_ret, left_corners = cv2.findChessboardCorners(left_gray, self.checkerboard_size, None)
        right_ret, right_corners = cv2.findChessboardCorners(right_gray, self.checkerboard_size, None)
        
        if left_ret and right_ret:
            status = "✅ 角点检测成功"
        else:
            status = "⚠️ 角点检测失败（可能需要手动检查）"
        
        print(f"  左图: {left_filename} (质量: {left_qualities[best_left_idx]:.1f})")
        print(f"  右图: {right_filename} (质量: {right_qualities[best_right_idx]:.1f})")
        print(f"  状态: {status}")
        
        self.image_count += 1
        return True
    
    def guided_calibration_session(self):
        """引导式校准采集会话"""
        print("\n" + "="*60)
        print("立体校准图像采集引导")
        print("="*60)
        print("请按照以下顺序调整标定板姿势：")
        
        # 校准姿势方案 - 针对30mm标定板优化
        calibration_poses = [
            # 距离变化系列
            ("正对摄像头，距离2-3米", "基准姿势"),
            ("正对摄像头，距离4-5米", "中距离"),
            ("正对摄像头，距离7-8米", "远距离"),
            ("靠近左摄像头，远离右摄像头", "非对称距离"),
            ("靠近右摄像头，远离左摄像头", "非对称距离"),
            
            # 角度变化系列
            ("向左倾斜15-20度", "左倾斜"),
            ("向右倾斜15-20度", "右倾斜"), 
            ("向上倾斜15-20度", "上倾斜"),
            ("向下倾斜15-20度", "下倾斜"),
            ("顺时针旋转15-20度", "右旋转"),
            ("逆时针旋转15-20度", "左旋转"),
            
            # 位置变化系列
            ("移动到画面左上角", "左上区域"),
            ("移动到画面右上角", "右上区域"), 
            ("移动到画面左下角", "左下区域"),
            ("移动到画面右下角", "右下区域"),
            
            # 组合姿势
            ("左倾斜 + 上倾斜", "组合倾斜"),
            ("右倾斜 + 下倾斜", "组合倾斜"),
            ("自由姿势1", "自定义"),
            ("自由姿势2", "自定义"),
        ]
        
        if not self.initialize_cameras():
            return
        
        if not self.check_checkerboard_visibility():
            print("❌ 标定板可见性检查失败，请调整后重新开始")
            return
        
        print("\n开始采集校准图像对...")
        print("总共需要采集约20对图像")
        print("按回车键继续，输入 'q' 退出")
        
        try:
            for i, (pose, description) in enumerate(calibration_poses):
                if i >= 20:  # 最多采集20对
                    break
                    
                print(f"\n姿势 {i+1}/20: {pose}")
                print(f"描述: {description}")
                
                user_input = input("调整好姿势后按回车采集 (q退出): ").strip().lower()
                
                if user_input == 'q':
                    break
                
                success = self.capture_calibration_pair(description)
                
                if not success:
                    print("❌ 采集失败，跳过此姿势")
                    continue
                
                print(f"进度: {i+1}/20 完成")
                
                # 每5对提示一次
                if (i + 1) % 5 == 0:
                    print(f"✅ 已完成 {i+1} 对图像采集")
        
        except KeyboardInterrupt:
            print("\n采集被用户中断")
        finally:
            self.cleanup()
            
        print(f"\n🎉 采集完成！共采集 {self.image_count} 对校准图像")
        print(f"图像保存在: {self.output_dir}/")
        
        # 生成采集报告
        self.generate_acquisition_report()
    
    def generate_acquisition_report(self):
        """生成采集报告"""
        report_content = f'''
立体校准图像采集报告
==================

采集时间: {time.strftime("%Y-%m-%d %H:%M:%S")}
标定板参数:
- 方格尺寸: {self.square_size * 1000} mm
- 角点网格: {self.checkerboard_size[0]} x {self.checkerboard_size[1]}
- 采集数量: {self.image_count} 对图像

文件清单:
'''
        
        # 列出所有采集的文件
        left_files = sorted([f for f in os.listdir(self.output_dir) if f.startswith('left_')])
        right_files = sorted([f for f in os.listdir(self.output_dir) if f.startswith('right_')])
        
        for left_file, right_file in zip(left_files, right_files):
            report_content += f"- {left_file} ↔ {right_file}\n"
        
        report_content += f'''
下一步操作:
1. 运行立体校准算法: python calibrate_stereo.py
2. 检查校准精度
3. 验证深度计算

注意事项:
- 确保所有图像中的标定板角点都能被正确检测
- 如发现模糊或检测失败的图像，可重新采集替换
'''
        
        with open(f"{self.output_dir}/acquisition_report.md", "w", encoding="utf-8") as f:
            f.write(report_content)
        
        print(f"✅ 采集报告已生成: {self.output_dir}/acquisition_report.md")
    
    def cleanup(self):
        """清理资源"""
        if self.left_cap:
            self.left_cap.release()
        if self.right_cap:
            self.right_cap.release()
        print("摄像头资源已释放")

def main():
    """主函数"""
    print("30mm标定板立体校准采集工具")
    print("=" * 50)
    
    capture = StereoCalibrationCapture()
    capture.guided_calibration_session()

if __name__ == "__main__":
    main()