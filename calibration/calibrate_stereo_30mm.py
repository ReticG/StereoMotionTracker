#!/usr/bin/env python3
import cv2
import numpy as np
import glob
import os
from camera_config import CHECKERBOARD_SIZE, SQUARE_SIZE

class StereoCalibrator:
    """立体校准器 - 针对30mm标定板"""
    
    def __init__(self):
        self.checkerboard_size = CHECKERBOARD_SIZE  # (9, 6)
        self.square_size = SQUARE_SIZE  # 0.03 meters (30mm)
        
        # 存储校准数据
        self.obj_points = []    # 3D点（世界坐标）
        self.img_points_left = []  # 左图像2D点
        self.img_points_right = [] # 右图像2D点
        
        # 生成世界坐标点
        self.objp = np.zeros((self.checkerboard_size[0] * self.checkerboard_size[1], 3), np.float32)
        self.objp[:, :2] = np.mgrid[0:self.checkerboard_size[0], 0:self.checkerboard_size[1]].T.reshape(-1, 2)
        self.objp *= self.square_size
        
        # 校准结果
        self.calibration_result = {}
        
        print(f"立体校准器初始化完成")
        print(f"标定板参数: {self.checkerboard_size[0]}x{self.checkerboard_size[1]}角点, {self.square_size*1000}mm方格")
    
    def load_calibration_images(self, image_dir="calibration_images_30mm"):
        """加载校准图像"""
        print(f"\n从目录加载图像: {image_dir}")
        
        left_images = sorted(glob.glob(os.path.join(image_dir, "left_*.jpg")))
        right_images = sorted(glob.glob(os.path.join(image_dir, "right_*.jpg")))
        
        if len(left_images) != len(right_images):
            print("❌ 左右图像数量不匹配")
            return False
        
        if len(left_images) < 10:
            print("❌ 需要至少10对图像进行校准")
            return False
        
        print(f"找到 {len(left_images)} 对校准图像")
        return left_images, right_images
    
    def find_corners(self, left_images, right_images):
        """查找所有图像的角点"""
        print("\n开始角点检测...")
        
        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)
        
        successful_pairs = 0
        
        for i, (left_path, right_path) in enumerate(zip(left_images, right_images)):
            left_img = cv2.imread(left_path)
            right_img = cv2.imread(right_path)
            
            if left_img is None or right_img is None:
                print(f"❌ 无法读取图像对 {i+1}")
                continue
            
            left_gray = cv2.cvtColor(left_img, cv2.COLOR_BGR2GRAY)
            right_gray = cv2.cvtColor(right_img, cv2.COLOR_BGR2GRAY)
            
            # 查找角点
            left_ret, left_corners = cv2.findChessboardCorners(left_gray, self.checkerboard_size, None)
            right_ret, right_corners = cv2.findChessboardCorners(right_gray, self.checkerboard_size, None)
            
            if left_ret and right_ret:
                # 提高角点精度
                left_corners_refined = cv2.cornerSubPix(left_gray, left_corners, (11, 11), (-1, -1), criteria)
                right_corners_refined = cv2.cornerSubPix(right_gray, right_corners, (11, 11), (-1, -1), criteria)
                
                self.obj_points.append(self.objp)
                self.img_points_left.append(left_corners_refined)
                self.img_points_right.append(right_corners_refined)
                
                successful_pairs += 1
                print(f"✅ 图像对 {i+1}: 找到角点")
                
                # 保存带角点的图像（可选）
                cv2.drawChessboardCorners(left_img, self.checkerboard_size, left_corners_refined, left_ret)
                cv2.drawChessboardCorners(right_img, self.checkerboard_size, right_corners_refined, right_ret)
                
                cv2.imwrite(f'corners_left_{i+1:02d}.jpg', left_img)
                cv2.imwrite(f'corners_right_{i+1:02d}.jpg', right_img)
            else:
                print(f"❌ 图像对 {i+1}: 角点检测失败")
        
        print(f"\n角点检测完成: {successful_pairs}/{len(left_images)} 对成功")
        return successful_pairs >= 10  # 需要至少10对成功
    
    def calibrate_cameras(self):
        """执行立体校准"""
        if len(self.obj_points) < 10:
            print("❌ 角点数量不足，无法校准")
            return False
        
        print("\n开始立体校准...")
        
        # 获取图像尺寸（假设所有图像尺寸相同）
        sample_img = cv2.imread(glob.glob("calibration_images_30mm/left_*.jpg")[0])
        image_size = (sample_img.shape[1], sample_img.shape[0])
        
        print(f"图像尺寸: {image_size}")
        
        # 单目标定（左右摄像头分别校准）
        print("进行单目标定...")
        left_ret, left_camera_matrix, left_distortion, left_rvecs, left_tvecs = cv2.calibrateCamera(
            self.obj_points, self.img_points_left, image_size, None, None)
        
        right_ret, right_camera_matrix, right_distortion, right_rvecs, right_tvecs = cv2.calibrateCamera(
            self.obj_points, self.img_points_right, image_size, None, None)
        
        print("单目标定完成")
        print(f"左摄像头重投影误差: {left_ret:.4f} 像素")
        print(f"右摄像头重投影误差: {right_ret:.4f} 像素")
        
        # 立体校准
        print("进行立体校准...")
        flags = cv2.CALIB_FIX_ASPECT_RATIO + cv2.CALIB_ZERO_TANGENT_DIST + cv2.CALIB_SAME_FOCAL_LENGTH
        
        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 100, 1e-5)
        
        ret, left_camera_matrix, left_distortion, right_camera_matrix, right_distortion, R, T, E, F = cv2.stereoCalibrate(
            self.obj_points, self.img_points_left, self.img_points_right,
            left_camera_matrix, left_distortion,
            right_camera_matrix, right_distortion,
            image_size, criteria=criteria, flags=flags)
        
        print(f"立体校准重投影误差: {ret:.4f} 像素")
        
        # 立体校正
        print("计算立体校正映射...")
        R1, R2, P1, P2, Q, validPixROI1, validPixROI2 = cv2.stereoRectify(
            left_camera_matrix, left_distortion,
            right_camera_matrix, right_distortion,
            image_size, R, T)
        
        # 生成校正映射
        left_map1, left_map2 = cv2.initUndistortRectifyMap(
            left_camera_matrix, left_distortion, R1, P1, image_size, cv2.CV_16SC2)
        
        right_map1, right_map2 = cv2.initUndistortRectifyMap(
            right_camera_matrix, right_distortion, R2, P2, image_size, cv2.CV_16SC2)
        
        # 保存校准结果
        self.calibration_result = {
            'ret': ret,
            'left_camera_matrix': left_camera_matrix,
            'left_distortion': left_distortion,
            'right_camera_matrix': right_camera_matrix,
            'right_distortion': right_distortion,
            'R': R,
            'T': T,
            'E': E,
            'F': F,
            'R1': R1,
            'R2': R2,
            'P1': P1,
            'P2': P2,
            'Q': Q,
            'left_map1': left_map1,
            'left_map2': left_map2,
            'right_map1': right_map1,
            'right_map2': right_map2,
            'image_size': image_size
        }
        
        return True
    
    def save_calibration_results(self):
        """保存校准结果"""
        print("\n保存校准结果...")
        
        # 保存为NPZ文件
        np.savez('stereo_calibration_30mm.npz',
                 left_camera_matrix=self.calibration_result['left_camera_matrix'],
                 left_distortion=self.calibration_result['left_distortion'],
                 right_camera_matrix=self.calibration_result['right_camera_matrix'],
                 right_distortion=self.calibration_result['right_distortion'],
                 R=self.calibration_result['R'],
                 T=self.calibration_result['T'],
                 E=self.calibration_result['E'],
                 F=self.calibration_result['F'],
                 R1=self.calibration_result['R1'],
                 R2=self.calibration_result['R2'],
                 P1=self.calibration_result['P1'],
                 P2=self.calibration_result['P2'],
                 Q=self.calibration_result['Q'],
                 image_size=self.calibration_result['image_size'])
        
        # 生成校准报告
        self.generate_calibration_report()
        
        print("✅ 校准结果已保存: stereo_calibration_30mm.npz")
    
    def generate_calibration_report(self):
        """生成校准报告"""
        report_content = f'''
立体校准报告 - 30mm标定板
=======================

校准时间: {np.datetime64('now')}
标定板参数:
- 方格尺寸: {self.square_size * 1000} mm
- 角点网格: {self.checkerboard_size[0]} x {self.checkerboard_size[1]}
- 使用图像对: {len(self.obj_points)} 对

校准结果:
- 立体重投影误差: {self.calibration_result['ret']:.4f} 像素
- 图像尺寸: {self.calibration_result['image_size']}

相机内参:
左相机矩阵:
{self.calibration_result['left_camera_matrix']}

右相机矩阵:
{self.calibration_result['right_camera_matrix']}

相对位姿:
旋转矩阵 R:
{self.calibration_result['R']}

平移向量 T:
{self.calibration_result['T']} (米)

重投影矩阵 Q:
{self.calibration_result['Q']}

质量评估:
- 重投影误差 < 0.5像素: {'✅ 优秀' if self.calibration_result['ret'] < 0.5 else '⚠️ 一般'}
- 平移向量合理性: {'✅ 合理' if abs(self.calibration_result['T'][0]) > 0.5 else '⚠️ 检查'}

下一步:
1. 运行立体校正测试: python test_rectification.py
2. 进行深度计算验证
3. 集成到障碍物检测系统
'''
        
        with open("calibration_report_30mm.md", "w", encoding="utf-8") as f:
            f.write(report_content)
        
        print("✅ 校准报告已生成: calibration_report_30mm.md")

def main():
    """主函数"""
    print("30mm标定板立体校准")
    print("=" * 50)
    
    calibrator = StereoCalibrator()
    
    # 加载图像
    images = calibrator.load_calibration_images()
    if not images:
        return
    
    left_images, right_images = images
    
    # 查找角点
    if not calibrator.find_corners(left_images, right_images):
        return
    
    # 执行校准
    if calibrator.calibrate_cameras():
        # 保存结果
        calibrator.save_calibration_results()
        print("\n🎉 立体校准完成！")
    else:
        print("❌ 立体校准失败")

if __name__ == "__main__":
    main()