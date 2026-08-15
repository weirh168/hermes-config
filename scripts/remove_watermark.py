#!/usr/bin/env python3
"""
去除 AI 生成图片的水印（裁剪底部水印区域 + 拉伸回原尺寸）
统一输出为 JPEG（保持合理文件大小）

用法：
  python3 remove_watermark.py input.png [output.jpg]
  不指定 output 则替换原文件（保持原后缀）
"""
import sys, os
from PIL import Image

def remove_wm(in_path, out_path=None, crop_px=80):
    """裁剪底部 crop_px 像素（水印区域），拉伸回原尺寸"""
    if out_path is None:
        out_path = in_path

    img = Image.open(in_path).convert("RGB")
    w, h = img.size

    # 裁剪底部水印区域
    region = img.crop((0, 0, w, h - crop_px))
    # 拉伸回原尺寸
    cleaned = region.resize((w, h), Image.LANCZOS)

    # 存为 JPEG（保持文件大小合理）
    # 如果输出路径是 .png，改存同名的 .jpg
    ext = os.path.splitext(out_path)[1].lower()
    if ext == '.png':
        out_path = out_path.rsplit('.', 1)[0] + '.jpg'

    cleaned.save(out_path, 'JPEG', quality=88)
    return out_path


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python3 remove_watermark.py input.png [output.jpg]")
        sys.exit(1)

    inp = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else None

    if not os.path.exists(inp):
        print(f"文件不存在: {inp}")
        sys.exit(1)

    size_before = os.path.getsize(inp)
    out_path = remove_wm(inp, out)
    size_after = os.path.getsize(out_path)
    print(f"✅ 水印已清除: {os.path.basename(out_path)} ({size_before//1024}KB → {size_after//1024}KB)")
