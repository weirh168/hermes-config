#!/usr/bin/env python3
"""去AI水印 + 顶部品牌标签（供自动化脚本调用）"""
import cv2, numpy as np, os, sys
from PIL import Image, ImageDraw, ImageFont

BRAND_TAG = os.path.expanduser("~/.hermes/profiles/mingli/cache/images/brand_tag.png")

def clean_and_brand(input_path, output_path=None):
    if output_path is None:
        output_path = input_path.replace('.png','_clean.png').replace('.jpg','_clean.png')
    
    img = cv2.imread(input_path)
    if img is None:
        print(f"❌ 无法读取: {input_path}")
        return None
    
    h, w = img.shape[:2]
    print(f"图片: {w}x{h}")
    
    # 去水印（3轮）
    k = np.ones((9,9), np.uint8)
    for (x1,x2,y1,y2), th, dil in [
        ((int(w*0.75),int(w*0.95),int(h*0.76),int(h*0.92)), 180, 3),
        ((int(w*0.79),int(w*0.92),int(h*0.78),int(h*0.90)), 200, 3),
        ((int(w*0.80),int(w*0.91),int(h*0.80),int(h*0.89)), 180, 2),
    ]:
        r = img[y1:y2, x1:x2]
        if r.size > 0:
            g = cv2.cvtColor(r, cv2.COLOR_BGR2GRAY)
            if th == 200:
                _, mw = cv2.threshold(g, 200, 255, cv2.THRESH_BINARY)
                _, mb = cv2.threshold(g, 60, 255, cv2.THRESH_BINARY_INV)
                m = cv2.bitwise_or(mw, mb)
            else:
                _, m = cv2.threshold(g, th, 255, cv2.THRESH_BINARY)
            m = cv2.dilate(m, k, iterations=dil)
            img[y1:y2, x1:x2] = cv2.inpaint(r, m, 7, cv2.INPAINT_NS)
    
    # 品牌标签覆盖在原AI水印位置
    cv2.imwrite("/tmp/_cb_temp.png", img, [cv2.IMWRITE_JPEG_QUALITY, 95])
    img_pil = Image.open("/tmp/_cb_temp.png").convert("RGB")
    
    brand = Image.open(BRAND_TAG).convert("RGBA")
    # 原水印区域 x:80%-97%, y:82%-97%（放大+往右）
    wm_x1, wm_x2 = int(w*0.80), int(w*0.97)
    wm_y1, wm_y2 = int(h*0.82), int(h*0.97)
    tag_w = wm_x2 - wm_x1
    tag_h = wm_y2 - wm_y1
    brand_resized = brand.resize((tag_w, tag_h), Image.LANCZOS)
    cx = wm_x1 + (tag_w - brand_resized.width) // 2
    cy = wm_y1 + (tag_h - brand_resized.height) // 2
    img_pil.paste(brand_resized, (cx, cy), brand_resized)
    
    img_pil.save(output_path, "PNG")
    print(f"✅ {output_path}")
    os.remove("/tmp/_cb_temp.png")
    return output_path

if __name__ == "__main__":
    inp = sys.argv[1] if len(sys.argv) > 1 else None
    if not inp:
        print("用法: python3 watermark_clean_no_brand.py <图片路径>")
        sys.exit(1)
    out = sys.argv[2] if len(sys.argv) > 2 else None
    clean_and_brand(inp, out)
