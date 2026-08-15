#!/usr/bin/env python3
"""重建 brand_tag.png：红色方形太极印章（韦荣浩说 + 太极镂空）"""
import os, sys
from PIL import Image, ImageDraw, ImageFont

SS = 4          # 超采样倍数
S = 512
BIG = S * SS    # 2048
RED = (196, 30, 58)   # 朱红 #C41E3A

FONT_CANDIDATES = [
    "/mnt/c/Windows/Fonts/simkai.ttf",      # 楷体
    "/mnt/c/Windows/Fonts/msyh.ttc",        # 微软雅黑
    "/mnt/c/Windows/Fonts/simhei.ttf",      # 黑体
    "/mnt/c/Windows/Fonts/NotoSansSC-VF.ttf",
]

def build_seal(R_RATIO=0.295, CHAR_RATIO=0.118, CHAR_OFF=0.105, FRAME_RATIO=0.035,
               FRAME_W=0.012, EYE_RATIO=0.042):
    mask = Image.new('L', (BIG, BIG), 255)   # 0=镂空(透底), 255=朱红
    d = ImageDraw.Draw(mask)
    cx = cy = BIG // 2

    # 内边框细线（镂空）
    fr = int(BIG * FRAME_RATIO)
    fw = int(BIG * FRAME_W)
    d.rectangle([fr, fr, BIG - fr, BIG - fr], outline=0, width=fw)

    R = int(BIG * R_RATIO)
    r2 = R // 2

    # 1) 太极外圆整盘镂空
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=0)
    # 2) 下半圆恢复朱红
    d.pieslice([cx - R, cy - R, cx + R, cy + R], 180, 360, fill=255)
    # 3) 左小圆恢复朱红（上弧为S线）
    d.ellipse([cx - r2 - r2, cy - r2, cx - r2 + r2, cy + r2], fill=255)
    # 4) 右小圆镂空（下弧为S线）
    d.ellipse([cx + r2 - r2, cy - r2, cx + r2 + r2, cy + r2], fill=0)

    # 5) 鱼眼：白鱼之眼恢复朱红(上)，黑鱼之眼镂空(下)
    eye = int(BIG * EYE_RATIO)
    d.ellipse([cx - eye, cy - r2 - eye, cx + eye, cy - r2 + eye], fill=255)
    d.ellipse([cx - eye, cy + r2 - eye, cx + eye, cy + r2 + eye], fill=0)

    # 6) 四字：韦上 荣右 浩下 说左（镂空）
    font = None
    for fp in FONT_CANDIDATES:
        if os.path.exists(fp):
            try:
                font = ImageFont.truetype(fp, int(BIG * CHAR_RATIO))
                break
            except Exception as e:
                print("font fail", fp, e)
    if font is None:
        raise RuntimeError("no font")

    off = int(BIG * CHAR_OFF)
    r_off = R + off
    pos = {
        "韦": (cx, cy - r_off),
        "荣": (cx + r_off, cy),
        "浩": (cx, cy + r_off),
        "说": (cx - r_off, cy),
    }
    for ch, (tx, ty) in pos.items():
        bbox = d.textbbox((0, 0), ch, font=font)
        w = bbox[2] - bbox[0]
        h = bbox[3] - bbox[1]
        d.text((tx - w / 2 - bbox[0], ty - h / 2 - bbox[1]), ch, font=font, fill=0)

    # 缩放到最终尺寸（抗锯齿）
    mask_small = mask.resize((S, S), Image.LANCZOS)
    img = Image.new('RGBA', (S, S), RED + (255,))
    img.putalpha(mask_small)
    return img

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "/tmp/seal_test.png"
    img = build_seal()
    img.save(out)
    print("saved:", out, img.size)
