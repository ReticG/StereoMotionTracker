#!/usr/bin/env python3
import cv2
import numpy as np
import time
import os
from camera_config import LEFT_CAMERA_URL, RIGHT_CAMERA_URL

def quick_connection_test():
    """快速连接测试"""
    print("快速连接测试 - 新IP地址")
    print("=" * 40)
    
    # 测试左摄像头
    print(f"测试左摄像头: {LEFT_CAMERA_URL.split('@')[1].split(':')[0]}")
    left_cap = cv2.VideoCapture(LEFT_CAMERA_URL)
    
    if left_cap.isOpened():
        ret, frame = left_cap.read()
        if ret:
            print("✅ 左摄像头连接成功")
            print(f"   图像尺寸: {frame.shape}")
            cv2.imwrite('left_test_new.jpg', frame)
        else:
            print("❌ 左摄像头读取失败")
        left_cap.release()
    else:
        print("❌ 左摄像头无法连接")
    
    # 测试右摄像头
    print(f"测试右摄像头: {RIGHT_CAMERA_URL.split('@')[1].split(':')[0]}")
    right_cap = cv2.VideoCapture(RIGHT_CAMERA_URL)
    
    if right_cap.isOpened():
        ret, frame = right_cap.read()
        if ret:
            print("✅ 右摄像头连接成功")
            print(f"   图像尺寸: {frame.shape}")
            cv2.imwrite('right_test_new.jpg', frame)
        else:
            print("❌ 右摄像头读取失败")
        right_cap.release()
    else:
        print("❌ 右摄像头无法连接")
    
    # 测试同步性
    print("\n测试双摄像头同步性...")
    left_cap = cv2.VideoCapture(LEFT_CAMERA_URL)
    right_cap = cv2.VideoCapture(RIGHT_CAMERA_URL)
    
    success_count = 0
    for i in range(10):
        left_ret, left_frame = left_cap.read()
        right_ret, right_frame = right_cap.read()
        
        if left_ret and right_ret:
            success_count += 1
            print("✓", end="", flush=True)
        else:
            print("✗", end="", flush=True)
        
        time.sleep(0.1)
    
    print(f"\n同步测试: {success_count}/10 成功")
    
    left_cap.release()
    right_cap.release()
    
    if success_count >= 8:
        print("✅ 同步性良好")
        return True
    else:
        print("⚠️ 同步性一般")
        return False

def update_calibration_scripts():
    """更新校准脚本中的IP引用"""
    print("\n更新校准脚本...")
    
    # 确保使用最新的配置文件
    with open('capture_calibration_30mm.py', 'r') as f:
        content = f.read()
    
    # 检查是否需要更新导入语句
    if 'from camera_config import' in content:
        print("✅ 校准脚本已使用动态配置，无需更新")
    else:
        print("⚠️ 需要更新校准脚本使用动态配置")
    
    return True

def main():
    """主函数"""
    print("新IP地址连接验证")
    print("=" * 50)
    
    # 测试连接
    success = quick_connection_test()
    
    if success:
        # 更新脚本
        update_calibration_scripts()
        
        print("\n🎉 新IP地址验证成功！")
        print("可以继续采集校准图像:")
        print("python capture_calibration_30mm.py")
    else:
        print("\n❌ 连接测试失败，请检查:")
        print("1. 摄像头电源和网络连接")
        print("2. 用户名和密码是否正确")
        print("3. RTSP服务是否启用")

if __name__ == "__main__":
    main()