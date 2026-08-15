#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""复制朋友圈配图到剪贴板"""
import os
import sys
import subprocess
from pathlib import Path

# 检查是否有pyperclip
try:
    import pyperclip
    HAS_PYPERCLIP = True
except ImportError:
    HAS_PYPERCLIP = False

def copy_image_to_clipboard(image_path):
    """将图片复制到剪贴板"""
    # 先复制文件到临时位置
    temp_path = Path(r"C:/Users/P15/AppData/Local/Temp/wechat_image.png")
    temp_path.parent.mkdir(parents=True, exist_ok=True)
    
    # 复制图片
    import shutil
    shutil.copy2(image_path, temp_path)
    
    # 使用 pyperclip 复制到剪贴板
    if HAS_PYPERCLIP:
        import base64
        from PIL import Image
        img = Image.open(temp_path)
        import io
        buf = io.BytesIO()
        img.save(buf, format='PNG')
        pyperclip.copy(base64.b64encode(buf.getvalue()).decode())
        print(f"✅ 图片已复制到剪贴板")
        print(f"   请打开微信，粘贴发送")
    else:
        # 使用其他方式
        subprocess.run(['powershell', '-Command', f"Set-Clipboard -Path '{temp_path}'"])
        print(f"✅ 图片已复制到剪贴板")
    
    return str(temp_path)

if __name__ == "__main__":
    if len(sys.argv) > 1:
        image_path = sys.argv[1]
    else:
        # 默认使用最新的朋友圈配图
        image_dir = Path(r"E:/输出文章/图片")
        dirs = sorted([d for d in image_dir.iterdir() if d.is_dir()], reverse=True)
        if dirs:
            latest = dirs[0]
            image_path = latest / "配图_*.jpg"
            import glob
            images = glob.glob(str(image_path))
            if not images:
                images = glob.glob(str(latest / "配图_*.png"))
            if images:
                image_path = images[0]
            else:
                print(f"❌ 未找到配图")
                sys.exit(1)
        else:
            print(f"❌ 未找到图片目录")
            sys.exit(1)
    
    copy_image_to_clipboard(image_path)
