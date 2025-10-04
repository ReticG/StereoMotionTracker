# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

import os
import sys

# Get the base path
base_path = os.path.abspath(os.getcwd())

# Collect all necessary files
added_files = [
    ('src/*.py', 'src'),
]

# Add YOLO model if exists
if os.path.exists('src/yolov8n.pt'):
    added_files.append(('src/yolov8n.pt', 'src'))
elif os.path.exists('yolov8n.pt'):
    added_files.append(('yolov8n.pt', '.'))

# Try to add calibration if it exists
if os.path.exists('calibration'):
    added_files.append(('calibration/*.py', 'calibration'))

# Add documentation
doc_files = [
    'README.md',
    '三版本完整对比.txt',
    '双摄像头优化版说明.txt',
]
for doc in doc_files:
    if os.path.exists(doc):
        added_files.append((doc, '.'))

a = Analysis(
    ['windows_app_optimized.py'],
    pathex=[base_path],
    binaries=[],
    datas=added_files,
    hiddenimports=[
        'PIL._tkinter_finder',
        'tkinter',
        'tkinter.ttk',
        'tkinter.scrolledtext',
        'cv2',
        'numpy',
        'ultralytics',
        'torch',
        'torchvision',
        'PIL',
        'PIL.Image',
        'PIL.ImageTk',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='StereoMotionTracker_Optimized',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='StereoMotionTracker_Optimized',
)
