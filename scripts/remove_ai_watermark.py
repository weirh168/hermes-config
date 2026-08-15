#!/usr/bin/env python3
"""检测并清除图片中"由AI生成"标签（OpenCV修复算法），再添加@荣浩说易水印"""
import sys, os
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

def remove_ai_watermark(img):
    """OpenCV图像修复，自然填补AI水印区域"""
    w, h = img.size
    cv_img = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)
    rw, rh = int(w * 0.35), int(h * 0.08)
    x1, y1 = w - rw, h - rh
    mask = np.zeros((h, w), dtype=np.uint8)
    expand = int(w * 0.02)
    mask[max(y1-expand,0):h, max(x1-expand,0):w] = 255
    result = cv2.inpaint(cv_img, mask, inpaintRadius=5, flags=cv2.INPAINT_TELEA)
    return Image.fromarray(cv2.cvtColor(result, cv2.COLOR_BGR2RGB))

def add_brand_watermark(img):
    w, h = img.size
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    fs = max(int(w * 0.04), 18)
    f = None
    for fp in ["/mnt/c/Windows/Fonts/msyh.ttc",
               "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
               "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
               "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"]:
        if os.path.exists(fp):
            f = ImageFont.truetype(fp, fs)
            break
    if not f:
        f = ImageFont.load_default()
    text = "@荣浩说易"
    bb = d.textbbox((0, 0), text, font=f)
    tw, th = bb[2]-bb[0], bb[3]-bb[1]
    m = int(w * 0.04)
    x, y = w - tw - m, h - th - m
    # 深色阴影（右下偏移2px）
    d.text((x+2, y+2), text, font=f, fill=(0, 0, 0, 160))
    # 白色主文字
    d.text((x, y), text, font=f, fill=(255, 255, 255, 230))
    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")

def process(input_path, output_path=None):
    img = Image.open(input_path).convert("RGB")
    img = remove_ai_watermark(img)
    img = add_brand_watermark(img)
    out = output_path or input_path
    img.save(out, quality=95)
    print(f"✅ {out}")
    return out

if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "/tmp/friend_circle_img.png"
    out = sys.argv[2] if len(sys.argv) > 2 else path
    process(path, out)
