#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
海康威视摄像头IP扫描工具
自动扫描局域网内的海康摄像头
"""

import socket
import subprocess
import re
import time

def scan_hikvision_cameras():
    """扫描局域网内的海康威视摄像头"""

    print("="*60)
    print("  海康威视摄像头IP扫描工具")
    print("="*60)
    print("\n正在扫描局域网 169.254.x.x ...")
    print("这可能需要1-2分钟，请耐心等待...\n")

    found_cameras = []

    # 扫描169.254.0.0/16网段的常用IP
    # 只扫描最后一位，减少扫描时间
    common_ranges = [
        range(1, 50),      # 169.254.x.1-49
        range(96, 130),    # 169.254.x.96-129
        range(160, 180),   # 169.254.x.160-179
        range(220, 230)    # 169.254.x.220-229
    ]

    for third_octet in [45, 96, 110, 120]:  # 常见的第三段
        print(f"扫描 169.254.{third_octet}.x ...")
        for ip_range in common_ranges:
            for last_octet in ip_range:
                ip = f"169.254.{third_octet}.{last_octet}"

                # 尝试连接RTSP端口554
                if check_rtsp_port(ip):
                    print(f"  ✅ 发现摄像头: {ip}")
                    found_cameras.append(ip)

    print("\n" + "="*60)
    print(f"扫描完成！找到 {len(found_cameras)} 个摄像头")
    print("="*60)

    if found_cameras:
        print("\n发现的摄像头IP：")
        for i, ip in enumerate(found_cameras, 1):
            print(f"  {i}. {ip}")
    else:
        print("\n❌ 未找到任何摄像头")
        print("\n可能原因：")
        print("  1. 摄像头未通电")
        print("  2. 网络未连接")
        print("  3. IP地址不在扫描范围内")

    return found_cameras

def check_rtsp_port(ip, port=554, timeout=0.3):
    """检查IP的RTSP端口是否开放"""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        result = sock.connect_ex((ip, port))
        sock.close()
        return result == 0
    except:
        return False

def update_calibration_script(left_ip, right_ip):
    """更新校准脚本中的IP地址"""

    files_to_update = [
        'calibrate_stereo_simple.py',
        'stereo_calibration_tool.py',
        'windows_app_calibrated.py',
        'windows_app_optimized.py'
    ]

    print("\n" + "="*60)
    print("更新脚本文件中的IP地址...")
    print("="*60)

    for filename in files_to_update:
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                content = f.read()

            # 替换左摄像头IP
            content = re.sub(
                r'self\.left_ip\s*=\s*["\']169\.254\.\d+\.\d+["\']',
                f'self.left_ip = "{left_ip}"',
                content
            )

            # 替换右摄像头IP
            content = re.sub(
                r'self\.right_ip\s*=\s*["\']169\.254\.\d+\.\d+["\']',
                f'self.right_ip = "{right_ip}"',
                content
            )

            with open(filename, 'w', encoding='utf-8') as f:
                f.write(content)

            print(f"  ✅ 已更新: {filename}")
        except FileNotFoundError:
            print(f"  ⚠️  跳过: {filename} (文件不存在)")
        except Exception as e:
            print(f"  ❌ 失败: {filename} - {e}")

    print("\n✅ IP地址更新完成！")

def main():
    # 扫描摄像头
    cameras = scan_hikvision_cameras()

    if len(cameras) >= 2:
        print("\n" + "="*60)
        print("配置摄像头")
        print("="*60)
        print("\n请指定哪个是左摄像头，哪个是右摄像头：")

        for i, ip in enumerate(cameras, 1):
            print(f"{i}. {ip}")

        try:
            left_choice = int(input("\n左摄像头编号（1-{}）: ".format(len(cameras))))
            right_choice = int(input("右摄像头编号（1-{}）: ".format(len(cameras))))

            if 1 <= left_choice <= len(cameras) and 1 <= right_choice <= len(cameras):
                left_ip = cameras[left_choice - 1]
                right_ip = cameras[right_choice - 1]

                print(f"\n配置：")
                print(f"  左摄像头: {left_ip}")
                print(f"  右摄像头: {right_ip}")

                confirm = input("\n确认更新所有脚本？(y/n): ").strip().lower()
                if confirm == 'y':
                    update_calibration_script(left_ip, right_ip)

                    print("\n" + "="*60)
                    print("完成！现在可以运行校准工具了")
                    print("="*60)
                else:
                    print("\n已取消")
            else:
                print("\n❌ 无效的选择")
        except ValueError:
            print("\n❌ 输入无效")

    elif len(cameras) == 1:
        print("\n⚠️  只找到1个摄像头，需要2个摄像头才能进行立体校准")
        print(f"   已找到: {cameras[0]}")

    print("\n" + "="*60)

if __name__ == '__main__':
    main()
