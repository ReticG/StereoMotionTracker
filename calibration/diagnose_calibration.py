#!/usr/bin/env python3
import cv2
import numpy as np
import time
import os
from camera_config import LEFT_CAMERA_URL, RIGHT_CAMERA_URL, SQUARE_SIZE, CHECKERBOARD_SIZE

def test_camera_connection():
    """测试摄像头连接"""
    print("测试摄像头连接...")
    print(f"左摄像头URL: {LEFT_CAMERA_URL}")
    print(f"右摄像头URL: {RIGHT_CAMERA_URL}")

    left_cap = cv2.VideoCapture(LEFT_CAMERA_URL)
    right_cap = cv2.VideoCapture(RIGHT_CAMERA_URL)

    # 设置参数
    left_cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    right_cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    time.sleep(2)  # 等待连接稳定

    # 测试读取
    ret_left, left_frame = left_cap.read()
    ret_right, right_frame = right_cap.read()

    print(f"左摄像头连接: {'✅ 成功' if ret_left else '❌ 失败'}")
    print(f"右摄像头连接: {'✅ 成功' if ret_right else '❌ 失败'}")

    if ret_left:
        print(f"左摄像头图像尺寸: {left_frame.shape}")
        # 保存测试图像
        cv2.imwrite("test_left.jpg", left_frame)
        print("测试图像已保存: test_left.jpg")

    if ret_right:
        print(f"右摄像头图像尺寸: {right_frame.shape}")
        # 保存测试图像
        cv2.imwrite("test_right.jpg", right_frame)
        print("测试图像已保存: test_right.jpg")

    left_cap.release()
    right_cap.release()

    return ret_left and ret_right

def test_checkerboard_detection():
    """测试角点检测功能"""
    print(f"\n测试角点检测功能...")
    print(f"标定板参数: {CHECKERBOARD_SIZE} 网格, {SQUARE_SIZE*1000}mm 方格")

    # 检查是否有测试图像
    if not (os.path.exists("test_left.jpg") and os.path.exists("test_right.jpg")):
        print("❌ 没有找到测试图像，请先运行摄像头连接测试")
        return False

    # 读取测试图像
    left_img = cv2.imread("test_left.jpg")
    right_img = cv2.imread("test_right.jpg")

    if left_img is None or right_img is None:
        print("❌ 无法读取测试图像")
        return False

    # 转换为灰度图
    left_gray = cv2.cvtColor(left_img, cv2.COLOR_BGR2GRAY)
    right_gray = cv2.cvtColor(right_img, cv2.COLOR_BGR2GRAY)

    print("分析图像特征...")
    print(f"左图像: 平均亮度 {np.mean(left_gray):.1f}, 标准差 {np.std(left_gray):.1f}")
    print(f"右图像: 平均亮度 {np.mean(right_gray):.1f}, 标准差 {np.std(right_gray):.1f}")

    # 尝试不同的角点检测参数
    print("\n尝试角点检测...")

    # 标准检测
    left_ret, left_corners = cv2.findChessboardCorners(left_gray, CHECKERBOARD_SIZE, None)
    right_ret, right_corners = cv2.findChessboardCorners(right_gray, CHECKERBOARD_SIZE, None)

    print(f"标准检测 - 左图: {'✅' if left_ret else '❌'}, 右图: {'✅' if right_ret else '❌'}")

    # 尝试带标志的检测
    flags = cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE + cv2.CALIB_CB_FILTER_QUADS
    left_ret2, left_corners2 = cv2.findChessboardCorners(left_gray, CHECKERBOARD_SIZE, flags)
    right_ret2, right_corners2 = cv2.findChessboardCorners(right_gray, CHECKERBOARD_SIZE, flags)

    print(f"优化检测 - 左图: {'✅' if left_ret2 else '❌'}, 右图: {'✅' if right_ret2 else '❌'}")

    # 如果检测成功，保存角点图像
    if left_ret or left_ret2:
        corners_to_use = left_corners if left_ret else left_corners2
        left_corners_img = left_img.copy()
        cv2.drawChessboardCorners(left_corners_img, CHECKERBOARD_SIZE, corners_to_use, True)
        cv2.imwrite("left_corners.jpg", left_corners_img)
        print("✅ 左图角点检测图像已保存: left_corners.jpg")

    if right_ret or right_ret2:
        corners_to_use = right_corners if right_ret else right_corners2
        right_corners_img = right_img.copy()
        cv2.drawChessboardCorners(right_corners_img, CHECKERBOARD_SIZE, corners_to_use, True)
        cv2.imwrite("right_corners.jpg", right_corners_img)
        print("✅ 右图角点检测图像已保存: right_corners.jpg")

    return (left_ret or left_ret2) and (right_ret or right_ret2)

def suggest_improvements():
    """提供改进建议"""
    print("\n改进建议:")
    print("1. 确保标定板完全平整，没有弯曲")
    print("2. 检查光照是否均匀，避免阴影和反光")
    print("3. 标定板应该完全在画面内，边缘有足够余量")
    print("4. 确保镜头对焦清晰")
    print("5. 标定板与摄像头距离应在2-8米之间")
    print("6. 尝试不同角度，避免完全正对")

def main():
    """主诊断流程"""
    print("立体校准诊断工具")
    print("="*50)

    # 1. 测试摄像头连接
    connection_ok = test_camera_connection()

    if not connection_ok:
        print("\n❌ 摄像头连接失败，请检查:")
        print("1. 摄像头是否正常工作")
        print("2. 网络连接是否正常")
        print("3. RTSP URL是否正确")
        print("4. 用户名密码是否正确")
        return

    # 使用已经保存的测试图像进行角点检测测试
    print("\n使用当前采集的图像进行角点检测测试...")

    # 2. 测试角点检测
    detection_ok = test_checkerboard_detection()

    if detection_ok:
        print("\n✅ 角点检测成功！可以开始校准采集")
    else:
        print("\n❌ 角点检测失败")
        suggest_improvements()

if __name__ == "__main__":
    main()