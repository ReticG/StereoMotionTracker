#!/usr/bin/env python3
import cv2
import numpy as np

def create_optimized_checkerboard():
    """生成针对1080p摄像头优化的标定板"""
    
    # 参数优化 - 针对1920×1080分辨率
    pattern_size = (9, 6)     # 内部角点 (宽×高)
    square_size_mm = 40       # 40mm方格，更适合850mm基线
    dpi = 300                 # 打印分辨率
    
    # 计算像素尺寸 (300DPI: 1mm = 11.81像素)
    square_size_px = int(square_size_mm * 11.81)
    margin_px = 100           # 边缘留白
    
    # 计算图像尺寸
    width = pattern_size[0] * square_size_px + 2 * margin_px
    height = pattern_size[1] * square_size_px + 2 * margin_px
    
    print("生成优化标定板")
    print(f"设计尺寸: {pattern_size[0]*square_size_mm} × {pattern_size[1]*square_size_mm} mm")
    print(f"方格尺寸: {square_size_mm} mm")
    print(f"图像分辨率: {width} × {height} 像素")
    
    # 创建高对比度图像
    img = np.ones((height, width), dtype=np.uint8) * 255
    
    # 绘制棋盘格
    for i in range(pattern_size[1]):
        for j in range(pattern_size[0]):
            x_start = margin_px + j * square_size_px
            y_start = margin_px + i * square_size_px
            x_end = x_start + square_size_px
            y_end = y_start + square_size_px
            
            if (i + j) % 2 == 0:
                img[y_start:y_end, x_start:x_end] = 0  # 纯黑色
    
    # 添加角点标记（更明显的标记）
    for i in range(pattern_size[1] + 1):
        for j in range(pattern_size[0] + 1):
            x = margin_px + j * square_size_px
            y = margin_px + i * square_size_px
            
            # 更大的角点标记
            cv2.circle(img, (x, y), 20, 128, -1)
            cv2.circle(img, (x, y), 10, 200, -1)
            cv2.circle(img, (x, y), 5, 255, -1)
    
    # 添加尺寸标注和编号
    font = cv2.FONT_HERSHEY_SIMPLEX
    
    # 水平尺寸线
    cv2.line(img, (margin_px, margin_px-20), 
             (margin_px + square_size_px, margin_px-20), 0, 2)
    cv2.putText(img, f"{square_size_mm}mm", 
                (margin_px + square_size_px//2 - 30, margin_px-25), 
                font, 0.6, 0, 2)
    
    # 角点编号
    for i in range(pattern_size[1]):
        for j in range(pattern_size[0]):
            x_center = margin_px + j * square_size_px + square_size_px//2
            y_center = margin_px + i * square_size_px + square_size_px//2
            cv2.putText(img, f"{j},{i}", (x_center-15, y_center+5), 
                       font, 0.4, 128, 1)
    
    # 保存高质量图像
    cv2.imwrite('calibration_board_40mm.png', img)
    
    # 生成预览图
    preview = cv2.resize(img, (800, 600))
    cv2.imwrite('calibration_preview.jpg', preview)
    
    print("✅ 优化标定板已生成:")
    print(f"  主文件: calibration_board_40mm.png")
    print(f"  预览文件: calibration_preview.jpg")
    
    return img

def create_calibration_plan():
    """生成立体校准计划文档"""
    
    plan_content = f'''
立体校准执行计划
===============

校准环境配置
-----------
- 摄像头分辨率: 1920 × 1080
- 基线距离: 850mm
- 帧率: 19.6 FPS
- 标定板方格: 40mm

图像采集方案
-----------
需要采集15-20对校准图像，覆盖以下姿势：

### 距离变化 (5组)
1. 近距离 (~2-3米)
2. 中距离 (~5-7米) 
3. 远距离 (~10-15米)
4. 左摄像头近/右摄像头远
5. 右摄像头近/左摄像头远

### 角度变化 (10组)
1. 正对平行 (基准)
2. 左倾斜 15-20度
3. 右倾斜 15-20度
4. 上倾斜 15-20度
5. 下倾斜 15-20度
6. 左旋转 15-20度
7. 右旋转 15-20度
8. 组合倾斜 (左倾+上倾)
9. 组合倾斜 (右倾+下倾)
10. 自由角度

### 位置变化 (5组)
1. 画面中心
2. 画面左上区域
3. 画面右上区域
4. 画面左下区域
5. 画面右下区域

拍摄要求
-------
- 每对图像确保标定板在两个摄像头中完全可见
- 保持标定板平整，避免弯曲
- 光照均匀，避免强烈反光
- 每个姿势稳定保持2-3秒
- 标定板占据画面1/3到2/3面积

文件命名规范
-----------
左摄像头: left_001.jpg, left_002.jpg, ...
右摄像头: right_001.jpg, right_002.jpg, ...
配对规则: left_001.jpg ↔ right_001.jpg

校准执行步骤
-----------
1. 准备阶段: 打印标定板，测量实际尺寸
2. 采集阶段: 按照上述方案拍摄图像对
3. 验证阶段: 检查图像质量，剔除模糊图像
4. 计算阶段: 运行立体校准算法
5. 验证阶段: 检查校准精度

预期结果
-------
- 重投影误差: < 0.5像素
- 立体校正质量: 良好
- 深度计算精度: 距离误差 < 2%@10米
'''

    with open("calibration_plan.md", "w", encoding="utf-8") as f:
        f.write(plan_content)
    
    print("✅ 校准计划已生成: calibration_plan.md")

def create_calibration_script():
    """生成立体校准采集脚本"""
    
    script_content = '''#!/usr/bin/env python3
import cv2
import numpy as np
import time
import os
from camera_config import LEFT_CAMERA_URL, RIGHT_CAMERA_URL

class CalibrationImageCapture:
    """立体校准图像采集器"""
    
    def __init__(self):
        self.left_url = LEFT_CAMERA_URL
        self.right_url = RIGHT_CAMERA_URL
        self.left_cap = None
        self.right_cap = None
        self.image_count = 0
        self.output_dir = "calibration_images"
        
        # 创建输出目录
        os.makedirs(self.output_dir, exist_ok=True)
    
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
        print("摄像头初始化完成")
    
    def capture_pair(self, description=""):
        """采集一对图像"""
        print(f"采集图像对 {self.image_count + 1:02d} {description}")
        
        # 采集多帧以确保稳定性
        left_frames = []
        right_frames = []
        
        for i in range(5):
            ret_left, left_frame = self.left_cap.read()
            ret_right, right_frame = self.right_cap.read()
            
            if ret_left and ret_right:
                left_frames.append(left_frame)
                right_frames.append(right_frame)
            time.sleep(0.1)
        
        if not left_frames or not right_frames:
            print("采集失败，请检查摄像头连接")
            return False
        
        # 使用最清晰的一帧（基于拉普拉斯方差）
        left_frame = max(left_frames, key=lambda f: cv2.Laplacian(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var())
        right_frame = max(right_frames, key=lambda f: cv2.Laplacian(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var())
        
        # 保存图像
        left_filename = f"{self.output_dir}/left_{self.image_count + 1:02d}.jpg"
        right_filename = f"{self.output_dir}/right_{self.image_count + 1:02d}.jpg"
        
        cv2.imwrite(left_filename, left_frame)
        cv2.imwrite(right_filename, right_frame)
        
        # 计算图像质量
        left_sharpness = cv2.Laplacian(cv2.cvtColor(left_frame, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var()
        right_sharpness = cv2.Laplacian(cv2.cvtColor(right_frame, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var()
        
        print(f"  左图: {left_filename} (清晰度: {left_sharpness:.1f})")
        print(f"  右图: {right_filename} (清晰度: {right_sharpness:.1f})")
        
        self.image_count += 1
        return True
    
    def interactive_capture(self):
        """交互式采集模式"""
        print("立体校准图像采集模式")
        print("=" * 50)
        print("请按照校准计划调整标定板姿势")
        print("按回车键采集图像对，输入 'q' 退出")
        print("=" * 50)
        
        self.initialize_cameras()
        
        try:
            while True:
                user_input = input("准备就绪后按回车采集 (q退出): ").strip().lower()
                
                if user_input == 'q':
                    break
                
                description = input("输入姿势描述 (可选): ").strip()
                self.capture_pair(description)
                
                print(f"已采集 {self.image_count} 对图像")
                print("-" * 30)
        
        except KeyboardInterrupt:
            print("\\n采集中断")
        finally:
            self.cleanup()
    
    def cleanup(self):
        """清理资源"""
        if self.left_cap:
            self.left_cap.release()
        if self.right_cap:
            self.right_cap.release()
        print(f"采集完成，共 {self.image_count} 对图像")

def main():
    """主函数"""
    capture = CalibrationImageCapture()
    capture.interactive_capture()

if __name__ == "__main__":
    main()
'''

    with open("capture_calibration.py", "w") as f:
        f.write(script_content)
    
    print("✅ 校准采集脚本已生成: capture_calibration.py")

def main():
    """主函数"""
    print("立体校准准备工具")
    print("=" * 50)
    
    # 生成优化标定板
    checkerboard = create_optimized_checkerboard()
    
    # 生成校准计划
    create_calibration_plan()
    
    # 生成采集脚本
    create_calibration_script()
    
    print("\n🎯 下一步行动清单:")
    print("1. 打印 calibration_board_40mm.png 文件")
    print("2. 精确测量打印后的实际方格尺寸（应该是40mm）")
    print("3. 将标定板固定在平整硬板上")
    print("4. 准备均匀光照的拍摄环境")
    print("5. 运行: python capture_calibration.py 开始采集")
    print("6. 按照 calibration_plan.md 中的方案拍摄15-20对图像")

if __name__ == "__main__":
    main()