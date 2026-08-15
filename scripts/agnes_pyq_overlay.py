#!/usr/bin/env python3
"""在Agnes底图上叠加中文文字（朋友圈立秋主题）"""
import os
from PIL import Image, ImageDraw, ImageFont

BASE = r"C:/Users/P15/AppData/Local/hermes/cache/images/pyq_20260809_agnes.jpg"
OUT = r"C:/Users/P15/AppData/Local/hermes/cache/images/pyq_20260809_final.jpg"

img = Image.open(BASE).convert('RGB')
w, h = img.size
print(f"底图尺寸: {w}x{h}")

# 半透明遮罩（让文字清晰）
overlay = Image.new('RGBA', (w, h), (0, 0, 0, 0))
draw = ImageDraw.Draw(overlay)
# 上下两条半透明黑带
band_h = h // 3
for y in range(0, band_h):
    draw.line([(0, y), (w, y)], fill=(0, 0, 0, 80))
for y in range(h - band_h, h):
    draw.line([(0, y), (w, y)], fill=(0, 0, 0, 80))
img = Image.alpha_composite(img.convert('RGBA'), overlay)
draw = ImageDraw.Draw(img)

# 字体
font_candidates = [
    "C:/Windows/Fonts/msyhbd.ttc",
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/simhei.ttf",
]
font_path = next((fp for fp in font_candidates if os.path.exists(fp)), None)
if not font_path:
    print("ERROR: no CJK font")
    raise SystemExit(1)

title_font = ImageFont.truetype(font_path, 56)
sub_font = ImageFont.truetype(font_path, 36)
small_font = ImageFont.truetype(font_path, 26)

gold = (212, 175, 55)
white = (255, 255, 255)
light = (245, 230, 170)

def center(text, font, y, fill, shadow=True):
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    x = (w - tw) // 2
    if shadow:
        draw.text((x + 2, y + 2), text, font=font, fill=(0, 0, 0, 180))
    draw.text((x, y), text, font=font, fill=fill)

center("立 秋 · 金 气 转 场", title_font, h // 3 - 120, gold)
# 装饰线
line_y = h // 3 - 40
draw.rectangle([(w//2 - 160, line_y), (w//2 + 160, line_y + 3)], fill=gold)
center("秋来气转金当令", sub_font, h // 3 + 20, white)
center("心平气和福自临", sub_font, h // 3 + 80, white)

# 品牌署名：右下角用印章图代替文字
SEAL_PATH = r"C:/Users/P15/AppData/Local/hermes/cache/images/img_e2906cb50246.jpg"
if os.path.exists(SEAL_PATH):
    seal = Image.open(SEAL_PATH).convert('RGBA')
    # 缩放到合适尺寸（宽约100px）
    seal_w = 110
    seal_h = int(seal.height * seal_w / seal.width)
    seal = seal.resize((seal_w, seal_h), Image.LANCZOS)
    margin = 18
    sx = w - seal_w - margin
    sy = h - seal_h - margin
    img.paste(seal, (sx, sy), seal)
    print(f"印章已放入右下角: ({sx},{sy}) {seal_w}x{seal_h}")
else:
    print(f"WARN: 印章图不存在 {SEAL_PATH}")

img.convert('RGB').save(OUT, 'JPEG', quality=92)
print(f"OK: {OUT}")
