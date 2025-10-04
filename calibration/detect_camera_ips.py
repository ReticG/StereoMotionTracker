#!/usr/bin/env python3
import cv2
import numpy as np
import time
import os
import subprocess

class CameraIPDetector:
    """摄像头IP地址检测器"""
    
    def __init__(self, username="admin", password="gjc200205"):
        self.username = username
        self.password = password
        self.known_ips = [
            "169.254.120.223",  # 当前左摄像头
            "169.254.45.160",   # 当前右摄像头
            "169.254.96.47",    # 历史左摄像头
            "169.254.110.175",  # 历史右摄像头
        ]
        
    def scan_network(self):
        """扫描网络中的海康威视摄像头"""
        print("扫描网络中的摄像头...")
        
        # 常见的海康威视IP段
        ip_ranges = [
            "169.254.{}.{}",  # 链路本地地址
            "192.168.1.{}",   # 常见局域网段
            "192.168.0.{}",   # 常见局域网段
        ]
        
        found_cameras = []
        
        # 快速扫描已知IP段
        for ip_range in ip_ranges:
            if "{}" in ip_range:
                # 扫描小范围
                for i in range(1, 50):
                    ip = ip_range.format(i)
                    if self.test_camera_ip(ip):
                        found_cameras.append(ip)
                        print(f"✅ 发现摄像头: {ip}")
            else:
                if self.test_camera_ip(ip_range):
                    found_cameras.append(ip_range)
        
        return found_cameras
    
    def test_camera_ip(self, ip, timeout=2):
        """测试单个IP地址是否是海康威视摄像头"""
        try:
            # 尝试常见的RTSP端口
            rtsp_url = f"rtsp://{self.username}:{self.password}@{ip}:554/Streaming/Channels/101"
            cap = cv2.VideoCapture(rtsp_url)
            cap.set(cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, timeout * 1000)
            
            if cap.isOpened():
                # 快速测试读取一帧
                ret, frame = cap.read()
                cap.release()
                return ret and frame is not None
            cap.release()
        except:
            pass
        return False
    
    def identify_cameras(self, ip_list):
        """识别左右摄像头"""
        if len(ip_list) < 2:
            print("❌ 发现的摄像头数量不足2个")
            return None, None
        
        print(f"发现 {len(ip_list)} 个摄像头，正在识别左右摄像头...")
        
        # 简单的方法：假设第一个是左，第二个是右
        # 在实际应用中，可能需要更复杂的识别逻辑
        left_ip = ip_list[0]
        right_ip = ip_list[1]
        
        print(f"假设左摄像头: {left_ip}")
        print(f"假设右摄像头: {right_ip}")
        
        return left_ip, right_ip
    
    def update_config_file(self, left_ip, right_ip):
        """更新配置文件"""
        config_content = f'''# 双摄像头配置 - 自动检测更新
# 更新时间: {time.strftime("%Y-%m-%d %H:%M:%S")}

# 摄像头连接信息 - 自动检测
LEFT_CAMERA_IP = "{left_ip}"
RIGHT_CAMERA_IP = "{right_ip}"
LEFT_CAMERA_URL = "rtsp://{self.username}:{self.password}@{left_ip}:554/Streaming/Channels/101"
RIGHT_CAMERA_URL = "rtsp://{self.username}:{self.password}@{right_ip}:554/Streaming/Channels/101"
USERNAME = "{self.username}"
PASSWORD = "{self.password}"

# 系统参数
BASELINE_DISTANCE = 0.85  # 850mm基线距离
SYNC_RATE = 0.0  # 需要重新测试
SYNC_QUALITY = "unknown"  # 需要重新测试
ESTIMATED_FPS = 0.0  # 需要重新测试

# 校准参数
CALIBRATION_READY = True
CHECKERBOARD_SIZE = (9, 6)  # 角点网格尺寸
SQUARE_SIZE = 0.03  # 30mm标定板

# 状态标记
AUTO_DETECTED = True
NEEDS_RETEST = True
'''

        with open('camera_config.py', 'w') as f:
            f.write(config_content)
        
        print(f"✅ 配置文件已更新")
        print(f"   左摄像头: {left_ip}")
        print(f"   右摄像头: {right_ip}")

def main():
    """主函数"""
    print("摄像头IP地址自动检测")
    print("=" * 50)
    
    detector = CameraIPDetector()
    
    # 1. 首先测试已知的IP地址
    print("测试已知IP地址...")
    current_ips = []
    
    for ip in detector.known_ips:
        if detector.test_camera_ip(ip):
            print(f"✅ {ip} 连接成功")
            current_ips.append(ip)
        else:
            print(f"❌ {ip} 连接失败")
    
    # 2. 如果已知IP不足，扫描网络
    if len(current_ips) < 2:
        print("\n已知IP不足，扫描网络中...")
        found_ips = detector.scan_network()
        current_ips.extend(found_ips)
    
    # 3. 识别左右摄像头并更新配置
    if len(current_ips) >= 2:
        left_ip, right_ip = detector.identify_cameras(current_ips)
        if left_ip and right_ip:
            detector.update_config_file(left_ip, right_ip)
            
            print("\n🎯 下一步:")
            print("1. 运行连接测试: python test_camera_connection.py")
            print("2. 开始采集校准图像")
        else:
            print("❌ 无法识别左右摄像头")
    else:
        print(f"❌ 只找到 {len(current_ips)} 个摄像头，需要2个摄像头")

if __name__ == "__main__":
    main()