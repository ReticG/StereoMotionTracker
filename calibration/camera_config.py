# 双摄像头配置 - 自动检测更新
# 更新时间: 2025-10-02 15:09:09

# 摄像头连接信息 - 自动检测
LEFT_CAMERA_IP = "169.254.96.47"
RIGHT_CAMERA_IP = "169.254.110.175"
LEFT_CAMERA_URL = "rtsp://admin:gjc200205@169.254.96.47:554/Streaming/Channels/101"
RIGHT_CAMERA_URL = "rtsp://admin:gjc200205@169.254.110.175:554/Streaming/Channels/101"
USERNAME = "admin"
PASSWORD = "gjc200205"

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
