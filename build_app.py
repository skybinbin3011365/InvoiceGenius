#!/usr/bin/env python
"""
转换PNG到ICO并打包应用
"""

import os
import subprocess
from PIL import Image

# 检查PNG文件是否存在
png_path = "InvoiceGenius.png"
ico_path = "InvoiceGenius.ico"

if os.path.exists(png_path):
    print("找到了InvoiceGenius.png文件")

    # 转换为ICO格式
    try:
        img = Image.open(png_path)
        img.save(ico_path, format="ICO")
        print("成功创建InvoiceGenius.ico文件")
    except Exception as e:
        print(f"转换图标失败: {e}")
        ico_path = None
else:
    print("未找到InvoiceGenius.png文件，使用默认图标")
    ico_path = None

# 打包应用（目录形式，无控制台窗口）
print("开始打包应用...")

if ico_path:
    cmd = [
        "pyinstaller",
        "--name",
        "InvoiceGenius",
        "--onedir",
        "--windowed",
        f"--icon={ico_path}",
        "run.py",
    ]
else:
    cmd = ["pyinstaller", "--name", "InvoiceGenius", "--onedir", "--windowed", "run.py"]

result = subprocess.run(cmd, capture_output=True, text=True)

if result.returncode == 0:
    print("打包完成！可执行文件位于 dist/InvoiceGenius/ 目录")

    # 复制软件使用说明到输出目录
    dist_dir = "dist/InvoiceGenius"
    if os.path.exists(dist_dir):
        import shutil

        if os.path.exists("软件使用说明.md"):
            shutil.copy("软件使用说明.md", dist_dir)
            print("已复制软件使用说明到输出目录")
else:
    print(f"打包失败: {result.stderr}")

print("完成！")
