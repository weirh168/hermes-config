#!/usr/bin/env python3
"""仅叠加品牌印章：在图片右下角原水印位置盖红色太极印章"""
import os, sys
from PIL import Image

BRAND_TAG = os.path.expanduser("~/.hermes/profiles/mingli/cache/images/brand_tag.png")

def apply_brand(input_path, output_path=None):
    if output_path is None:
        output_path = input_path.replace('.png','_branded.png').replace('.jpg','_branded.png')
    
    img = Image.open(input_path).convert("RGBA")
    w, h = img.size
    print(f"图片: {w}x{h}")
    
    brand = Image.open(BRAND_TAG).convert("RGBA")
    
    # 品牌印章放大+往右调：x:80%-97%, y:82%-97%
    wm_x1, wm_x2 = int(w*0.80), int(w*0.97)
    wm_y1, wm_y2 = int(h*0.82), int(h*0.97)
    tag_w = wm_x2 - wm_x1
    tag_h = wm_y2 - wm_y1
    brand_resized = brand.resize((tag_w, tag_h), Image.LANCZOS)
    img.paste(brand_resized, (wm_x1, wm_y1), brand_resized)
    
    img.save(output_path, "PNG")
    print(f"✅ 品牌印章已覆盖: {output_path}")
    return output_path

if __name__ == "__main__":
    inp = sys.argv[1] if len(sys.argv) > 1 else None
    if not inp:
        print("用法: python3 apply_brand_stamp.py <图片路径>")
        sys.exit(1)
    out = sys.argv[2] if len(sys.argv) > 2 else None
    apply_brand(inp, out)
