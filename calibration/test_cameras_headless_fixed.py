#!/usr/bin/env python3
import cv2
import numpy as np
import time
import os
import sys

# 彻底禁用所有图形相关的环境变量
os.environ['OPENCV_VIDEOIO_DEBUG'] = '0'
os.environ['OPENCV_LOG_LEVEL'] = 'ERROR'
os.environ['QT_DEBUG_PLUGINS'] = '0'
if 'DISPLAY' in os.environ:
    del os.environ['DISPLAY']

print("海康威视双摄像头连接测试（完全无头模式）")
print("=" * 60)

def test_rtsp_connection(ip, username, password, camera_name):
    """测试RTSP连接（完全无头模式）"""
    
    # 尝试几种常见的海康威视RTSP URL格式
    rtsp_formats = [
        f"rtsp://{username}:{password}@{ip}:554/Streaming/Channels/101",  # 主码流
        f"rtsp://{username}:{password}@{ip}:554/Streaming/Channels/102",  # 子码流
        f"rtsp://{username}:{password}@{ip}:554/cam/realmonitor?channel=1&subtype=0",
        f"rtsp://{username}:{password}@{ip}:554/h264/ch1/main/av_stream",
    ]
    
    for i, rtsp_url in enumerate(rtsp_formats):
        safe_url = rtsp_url.split('@')[0] + '@' + rtsp_url.split('@')[1].split('/')[0]  # 隐藏密码后的路径
        print(f"尝试格式 {i+1}: {safe_url}")
        
        try:
            # 设置OpenCV不使用GUI后端
            cap = cv2.VideoCapture(rtsp_url)
            cap.set(cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 5000)  # 5秒超时
            
            if not cap.isOpened():
                print(f"  格式 {i+1} 无法打开")
                cap.release()
                continue
            
            # 尝试读取几帧
            success_count = 0
            frame_shape = None
            for attempt in range(10):  # 尝试10次
                ret, frame = cap.read()
                if ret and frame is not None and frame.size > 0:
                    success_count += 1
                    frame_shape = frame.shape
                    if success_count >= 3:  # 成功读取3帧就认为连接稳定
                        print(f"✓ {camera_name} 连接成功！格式 {i+1} 可用")
                        print(f"  图像尺寸: {frame_shape}")
                        
                        # 保存一张测试图片到文件（不显示）
                        test_filename = f"{camera_name.replace(' ', '_')}_test.jpg"
                        cv2.imwrite(test_filename, frame)
                        print(f"  测试图像已保存为: {test_filename}")
                        cap.release()
                        return rtsp_url, frame_shape
                time.sleep(0.1)
            
            cap.release()
            if success_count > 0:
                print(f"  格式 {i+1} 部分成功（{success_count}/10 帧），但连接不稳定")
            else:
                print(f"  格式 {i+1} 读取帧失败")
                
        except Exception as e:
            print(f"  格式 {i+1} 出现异常: {e}")
            continue
    
    print(f"✗ {camera_name} 所有RTSP格式都失败")
    return None, None

def check_frame_sync(left_url, right_url, test_duration=5):
    """检查双摄像头的帧同步情况"""
    print(f"\n检查双摄像头帧同步（持续{test_duration}秒）...")
    
    left_cap = cv2.VideoCapture(left_url)
    right_cap = cv2.VideoCapture(right_url)
    
    # 设置摄像头参数
    left_cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    right_cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    
    sync_data = []
    start_time = time.time()
    
    while time.time() - start_time < test_duration:
        left_ret = left_cap.grab()  # 只抓取不解码，更快
        right_ret = right_cap.grab()
        
        timestamp = time.time() - start_time
        sync_data.append((timestamp, left_ret, right_ret))
        
        if left_ret and right_ret:
            sys.stdout.write('✓')
        else:
            sys.stdout.write('✗')
        sys.stdout.flush()
        time.sleep(0.02)  # 短暂延迟
    
    print()  # 换行
    
    left_cap.release()
    right_cap.release()
    
    # 分析同步数据
    total_frames = len(sync_data)
    successful_pairs = sum(1 for _, left, right in sync_data if left and right)
    sync_rate = successful_pairs / total_frames * 100
    
    print(f"  总检查次数: {total_frames}")
    print(f"  成功同步对数: {successful_pairs}")
    print(f"  同步成功率: {sync_rate:.1f}%")
    
    return sync_rate > 80

def main():
    # 摄像头配置
    cameras = [
        {"ip": "169.254.96.47", "username": "admin", "password": "gjc200205", "name": "左摄像头"},
        {"ip": "169.254.110.175", "username": "admin", "password": "gjc200205", "name": "右摄像头"}  # 假设右摄像头IP
    ]
    
    successful_urls = {}
    camera_shapes = {}
    
    # 测试单个摄像头连接
    for cam in cameras:
        print(f"\n测试 {cam['name']} ({cam['ip']})")
        print("-" * 40)
        
        rtsp_url, shape = test_rtsp_connection(cam['ip'], cam['username'], cam['password'], cam['name'])
        
        if rtsp_url:
            successful_urls[cam['name']] = rtsp_url
            camera_shapes[cam['name']] = shape
    
    # 测试双摄像头同步
    if len(successful_urls) == 2:
        sync_ok = check_frame_sync(successful_urls['左摄像头'], successful_urls['右摄像头'])
        
        if sync_ok:
            print("✓ 双摄像头同步良好")
        else:
            print("⚠️ 双摄像头同步存在一些问题，后续可能需要时间戳对齐")
    
    # 总结结果
    print(f"\n{'='*60}")
    print("测试结果总结:")
    print(f"{'='*60}")
    
    for name, url in successful_urls.items():
        shape = camera_shapes.get(name, "未知")
        safe_url = url.split('@')[0] + '@' + url.split('@')[1].split('/')[0] + '/...'
        print(f"✓ {name}:")
        print(f"  URL: {safe_url}")
        print(f"  分辨率: {shape}")
    
    if len(successful_urls) == 2:
        print("\n🎉 双摄像头都连接成功！")
        
        # 保存配置
        with open('camera_config.py', 'w') as f:
            f.write(f"# 摄像头配置 - 自动生成\n")
            f.write(f"LEFT_CAMERA_URL = '{successful_urls['左摄像头']}'\n")
            f.write(f"RIGHT_CAMERA_URL = '{successful_urls['右摄像头']}'\n")
            f.write(f"LEFT_CAMERA_SHAPE = {camera_shapes['左摄像头']}\n")
            f.write(f"RIGHT_CAMERA_SHAPE = {camera_shapes['右摄像头']}\n")
        print("📁 摄像头配置已保存到 camera_config.py")
        
        # 创建基础的双摄像头类
        create_camera_class()
        
        print("\n下一步：进行立体校准")
        print("请运行: python calibrate_cameras.py")
        
    else:
        print(f"\n⚠️  只有 {len(successful_urls)}/2 个摄像头连接成功")

def create_camera_class():
    """创建基础的双摄像头类文件"""
    camera_class_code = '''#!/usr/bin/env python3
import cv2
import threading
import time
import os
import numpy as np

# 彻底禁用图形相关功能
os.environ['OPENCV_VIDEOIO_DEBUG'] = '0'
os.environ['OPENCV_LOG_LEVEL'] = 'ERROR'

class StereoCamera:
    """双摄像头类（WSL无头模式优化版）"""
    
    def __init__(self, left_url=None, right_url=None):
        from camera_config import LEFT_CAMERA_URL, RIGHT_CAMERA_URL
        self.left_url = left_url or LEFT_CAMERA_URL
        self.right_url = right_url or RIGHT_CAMERA_URL
        self.left_frame = None
        self.right_frame = None
        self.running = False
        self.left_cap = None
        self.right_cap = None
        self.frame_count = 0
        self.lock = threading.Lock()
        
    def start(self):
        """启动双摄像头"""
        print("启动双摄像头...")
        
        self.running = True
        self.left_cap = cv2.VideoCapture(self.left_url)
        self.right_cap = cv2.VideoCapture(self.right_url)
        
        # 设置摄像头参数以减少延迟
        self.left_cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        self.right_cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        self.left_cap.set(cv2.CAP_PROP_FPS, 15)
        self.right_cap.set(cv2.CAP_PROP_FPS, 15)
        
        # 启动读取线程
        self.left_thread = threading.Thread(target=self._update_left)
        self.right_thread = threading.Thread(target=self._update_right)
        self.left_thread.daemon = True
        self.right_thread.daemon = True
        self.left_thread.start()
        self.right_thread.start()
        
        # 等待第一帧数据
        time.sleep(1)
        print("双摄像头启动完成")
        
    def _update_left(self):
        """更新左摄像头帧"""
        while self.running:
            ret, frame = self.left_cap.read()
            if ret and frame is not None:
                with self.lock:
                    self.left_frame = frame
                    self.frame_count += 0.5
    
    def _update_right(self):
        """更新右摄像头帧"""
        while self.running:
            ret, frame = self.right_cap.read()
            if ret and frame is not None:
                with self.lock:
                    self.right_frame = frame
                    self.frame_count += 0.5
    
    def get_frames(self):
        """获取当前帧对"""
        with self.lock:
            return self.left_frame, self.right_frame
    
    def save_current_frames(self, left_path='left_frame.jpg', right_path='right_frame.jpg'):
        """保存当前帧到文件"""
        left_frame, right_frame = self.get_frames()
        if left_frame is not None:
            cv2.imwrite(left_path, left_frame)
            print(f"左帧保存为: {left_path}")
        if right_frame is not None:
            cv2.imwrite(right_path, right_frame)
            print(f"右帧保存为: {right_path}")
    
    def get_frame_count(self):
        """获取总帧数（估算）"""
        return int(self.frame_count)
    
    def stop(self):
        """停止摄像头"""
        print("停止双摄像头...")
        self.running = False
        time.sleep(0.2)  # 给线程时间退出
        
        if self.left_cap and self.left_cap.isOpened():
            self.left_cap.release()
        if self.right_cap and self.right_cap.isOpened():
            self.right_cap.release()
        print("双摄像头已停止")

if __name__ == "__main__":
    # 测试代码
    cam = StereoCamera()
    try:
        cam.start()
        time.sleep(3)  # 运行3秒
        print(f"捕获帧数: {cam.get_frame_count()}")
        cam.save_current_frames()
    finally:
        cam.stop()
'''
    
    with open('stereo_camera.py', 'w') as f:
        f.write(camera_class_code)
    print("📁 双摄像头类已保存到 stereo_camera.py")

if __name__ == "__main__":
    main()