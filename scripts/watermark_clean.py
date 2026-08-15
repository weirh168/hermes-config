#!/usr/bin/env python3
"""去AI水印 + 顶部品牌标签 v2（品牌标签在顶部居中）"""
import cv2, numpy as np, os, sys
from PIL import Image, ImageDraw, ImageFont

BRAND_TAG = os.path.expanduser("~/.hermes/profiles/mingli/cache/images/brand_tag.png")

def process(input_path, output_path=None):
    if output_path is None:
        output_path = input_path.replace('.png','_clean.png').replace('.jpg','_clean.png')
    
    img = cv2.imread(input_path)
    if img is None:
        print(f"❌ 无法读取: {input_path}")
        return None
    
    h, w = img.shape[:2]
    print(f"图片: {w}x{h}")
    
    # ═══ 去AI水印（右下角）═══
    # 第1轮：大范围覆盖
    x1, x2 = int(w*0.75), int(w*0.95)
    y1, y2 = int(h*0.76), int(h*0.92)
    r1 = img[y1:y2, x1:x2]
    if r1.size > 0:
        g1 = cv2.cvtColor(r1, cv2.COLOR_BGR2GRAY)
        _, m1 = cv2.threshold(g1, 180, 255, cv2.THRESH_BINARY)
        k = np.ones((9,9), np.uint8)
        m1 = cv2.dilate(m1, k, iterations=3)
        r1 = cv2.inpaint(r1, m1, 7, cv2.INPAINT_NS)
        img[y1:y2, x1:x2] = r1
    
    # 第2轮：精准水印区（x:80%-97%, y:82%-97%）
    wm_x1, wm_x2 = int(w*0.80), int(w*0.97)
    wm_y1, wm_y2 = int(h*0.82), int(h*0.97)
    r2 = img[wm_y1:wm_y2, wm_x1:wm_x2]
    if r2.size > 0:
        g2 = cv2.cvtColor(r2, cv2.COLOR_BGR2GRAY)
        _, mw = cv2.threshold(g2, 200, 255, cv2.THRESH_BINARY)
        _, mb = cv2.threshold(g2, 60, 255, cv2.THRESH_BINARY_INV)
        m2 = cv2.bitwise_or(mw, mb)
        m2 = cv2.dilate(m2, k, iterations=3)
        r2 = cv2.inpaint(r2, m2, 7, cv2.INPAINT_NS)
        img[wm_y1:wm_y2, wm_x1:wm_x2] = r2
    
    # 第3轮：最精确的文字行
    x5, x6 = int(w*0.80), int(w*0.91)
    y5, y6 = int(h*0.80), int(h*0.89)
    r3 = img[y5:y6, x5:x6]
    if r3.size > 0:
        g3 = cv2.cvtColor(r3, cv2.COLOR_BGR2GRAY)
        _, m3 = cv2.threshold(g3, 180, 255, cv2.THRESH_BINARY)
        m3 = cv2.dilate(m3, k, iterations=2)
        r3 = cv2.inpaint(r3, m3, 5, cv2.INPAINT_NS)
        img[y5:y6, x5:x6] = r3
    
    # ═══ 品牌标签放在右下角 ═══
    cv2.imwrite("/tmp/_clean_no_brand.png", img, [cv2.IMWRITE_JPEG_QUALITY, 95])
    
    img_pil = Image.open("/tmp/_clean_no_brand.png").convert("RGB")
    draw = ImageDraw.Draw(img_pil, "RGBA")
    
    brand = Image.open(BRAND_TAG).convert("RGBA")
    # 品牌标签放大+往右：x:80%-97%, y:82%-97%
    wm_x1, wm_x2 = int(w*0.80), int(w*0.97)
    wm_y1, wm_y2 = int(h*0.82), int(h*0.97)
    tag_w = wm_x2 - wm_x1
    tag_h = wm_y2 - wm_y1
    brand_resized = brand.resize((tag_w, tag_h), Image.LANCZOS)
    # 居中放在原水印区域
    cx = wm_x1 + (tag_w - brand_resized.width) // 2
    cy = wm_y1 + (tag_h - brand_resized.height) // 2
    img_pil.paste(brand_resized, (cx, cy), brand_resized)
    
    img_pil.save(output_path, "PNG")
    print(f"✅ 完成: {output_path}")
    print(f"✅ 品牌标签已放在右下角")
    
    os.remove("/tmp/_clean_no_brand.png")
    return output_path

if __name__ == "__main__":
    inp = sys.argv[1] if len(sys.argv) > 1 else None
    if not inp:
        print("用法: python3 watermark_clean_v2.py <图片路径>")
        sys.exit(1)
    out = sys.argv[2] if len(sys.argv) > 2 else None
    process(inp, out)
