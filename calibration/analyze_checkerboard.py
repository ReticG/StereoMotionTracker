#!/usr/bin/env python3
import cv2
import numpy as np
import os
from camera_config import CHECKERBOARD_SIZE, SQUARE_SIZE

def analyze_checkerboard_image(image_path, image_name):
    """分析图像，尝试找出角点检测失败的原因"""

    if not os.path.exists(image_path):
        print(f"❌ 图像文件不存在: {image_path}")
        return

    img = cv2.imread(image_path)
    if img is None:
        print(f"❌ 无法读取图像: {image_path}")
        return

    print(f"\n分析 {image_name} ({image_path})")
    print("="*50)

    # 基本图像信息
    height, width = img.shape[:2]
    print(f"图像尺寸: {width}x{height}")

    # 转换为灰度图
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # 图像质量分析
    brightness = np.mean(gray)
    contrast = np.std(gray)
    sharpness = cv2.Laplacian(gray, cv2.CV_64F).var()

    print(f"图像质量:")
    print(f"  - 亮度: {brightness:.1f}")
    print(f"  - 对比度: {contrast:.1f}")
    print(f"  - 清晰度: {sharpness:.1f}")

    # 尝试不同的角点检测方法
    methods = [
        ("标准检测", None),
        ("自适应阈值", cv2.CALIB_CB_ADAPTIVE_THRESH),
        ("标准化图像", cv2.CALIB_CB_NORMALIZE_IMAGE),
        ("过滤四边形", cv2.CALIB_CB_FILTER_QUADS),
        ("组合标志", cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE + cv2.CALIB_CB_FILTER_QUADS)
    ]

    print(f"\n角点检测尝试:")

    best_corners = None
    best_method = "无"

    for method_name, flags in methods:
        try:
            if flags is None:
                ret, corners = cv2.findChessboardCorners(gray, CHECKERBOARD_SIZE, None)
            else:
                ret, corners = cv2.findChessboardCorners(gray, CHECKERBOARD_SIZE, flags)

            status = "✅ 成功" if ret else "❌ 失败"
            print(f"  - {method_name}: {status}")

            if ret and best_corners is None:
                best_corners = corners
                best_method = method_name

        except Exception as e:
            print(f"  - {method_name}: ❌ 错误 ({e})")

    # 尝试预处理后检测
    print(f"\n图像预处理尝试:")

    # 1. CLAHE (对比度限制自适应直方图均衡)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
    clahe_img = clahe.apply(gray)
    ret_clahe, corners_clahe = cv2.findChessboardCorners(clahe_img, CHECKERBOARD_SIZE,
                                                        cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE)
    print(f"  - CLAHE增强: {'✅ 成功' if ret_clahe else '❌ 失败'}")
    if ret_clahe and best_corners is None:
        best_corners = corners_clahe
        best_method = "CLAHE增强"

    # 2. 高斯模糊 + 锐化
    blur = cv2.GaussianBlur(gray, (3, 3), 0)
    kernel = np.array([[-1,-1,-1], [-1,9,-1], [-1,-1,-1]])
    sharpened = cv2.filter2D(blur, -1, kernel)
    ret_sharp, corners_sharp = cv2.findChessboardCorners(sharpened, CHECKERBOARD_SIZE,
                                                        cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE)
    print(f"  - 锐化处理: {'✅ 成功' if ret_sharp else '❌ 失败'}")
    if ret_sharp and best_corners is None:
        best_corners = corners_sharp
        best_method = "锐化处理"

    # 3. 伽马校正
    gamma = 1.5
    gamma_img = np.power(gray / 255.0, gamma) * 255.0
    gamma_img = gamma_img.astype(np.uint8)
    ret_gamma, corners_gamma = cv2.findChessboardCorners(gamma_img, CHECKERBOARD_SIZE,
                                                        cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE)
    print(f"  - 伽马校正: {'✅ 成功' if ret_gamma else '❌ 失败'}")
    if ret_gamma and best_corners is None:
        best_corners = corners_gamma
        best_method = "伽马校正"

    # 保存处理后的图像供检查
    cv2.imwrite(f"processed_{image_name}_clahe.jpg", clahe_img)
    cv2.imwrite(f"processed_{image_name}_sharp.jpg", sharpened)
    cv2.imwrite(f"processed_{image_name}_gamma.jpg", gamma_img)

    # 结果总结
    print(f"\n检测结果总结:")
    if best_corners is not None:
        print(f"✅ 最佳检测方法: {best_method}")

        # 保存带角点的图像
        result_img = img.copy()
        cv2.drawChessboardCorners(result_img, CHECKERBOARD_SIZE, best_corners, True)
        cv2.imwrite(f"detected_{image_name}_corners.jpg", result_img)
        print(f"✅ 角点检测图像已保存: detected_{image_name}_corners.jpg")

        # 角点精度优化
        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)
        refined_corners = cv2.cornerSubPix(gray, best_corners, (11,11), (-1,-1), criteria)

        # 保存精细化角点图像
        refined_img = img.copy()
        cv2.drawChessboardCorners(refined_img, CHECKERBOARD_SIZE, refined_corners, True)
        cv2.imwrite(f"refined_{image_name}_corners.jpg", refined_img)
        print(f"✅ 精细化角点图像已保存: refined_{image_name}_corners.jpg")

    else:
        print(f"❌ 所有方法都无法检测到角点")
        print(f"可能的问题:")
        print(f"  - 标定板不够清晰或有扭曲")
        print(f"  - 光照不均匀或有阴影")
        print(f"  - 标定板尺寸与配置不匹配")
        print(f"  - 标定板角度过于倾斜")
        print(f"  - 标定板距离过近或过远")

    return best_corners is not None

def suggest_improvements():
    """根据分析结果提供改进建议"""
    print(f"\n改进建议:")
    print(f"1. 检查标定板质量:")
    print(f"   - 确保打印质量高，黑白对比清晰")
    print(f"   - 标定板必须完全平整，无弯曲")
    print(f"   - 尺寸必须准确（30mm方格）")

    print(f"\n2. 调整光照条件:")
    print(f"   - 使用均匀的漫反射光照")
    print(f"   - 避免直射光源造成阴影")
    print(f"   - 避免标定板表面反光")

    print(f"\n3. 调整拍摄条件:")
    print(f"   - 距离保持在3-8米之间")
    print(f"   - 确保标定板完全在画面内")
    print(f"   - 标定板边缘要有足够余量")
    print(f"   - 避免过度倾斜角度")

    print(f"\n4. 检查摄像头设置:")
    print(f"   - 确保摄像头对焦正确")
    print(f"   - 检查镜头是否干净")
    print(f"   - 调整曝光设置避免过亮或过暗")

def main():
    """主函数"""
    print("标定板角点检测详细分析工具")
    print("="*50)

    # 分析最新的测试图像
    left_success = analyze_checkerboard_image("test_left.jpg", "left")
    right_success = analyze_checkerboard_image("test_right.jpg", "right")

    print(f"\n最终分析结果:")
    print(f"左摄像头: {'✅ 检测成功' if left_success else '❌ 检测失败'}")
    print(f"右摄像头: {'✅ 检测成功' if right_success else '❌ 检测失败'}")

    if left_success and right_success:
        print(f"\n🎉 两个摄像头都能检测到角点！可以开始校准采集")
    else:
        suggest_improvements()

if __name__ == "__main__":
    main()