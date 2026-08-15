#!/usr/bin/env python3
"""朋友圈配图生成：PIL叠加中文文字（立秋金气主题）"""
import os
from PIL import Image, ImageDraw, ImageFont

# 输出路径
OUT = r"C:/Users/P15/AppData/Local/hermes/cache/images/pyq_20260809.jpg"

# 创建深色渐变背景 1200x800
w, h = 1200, 800
img = Image.new('RGB', (w, h))
draw = ImageDraw.Draw(img)

# 深蓝到金黄的渐变（秋意）
for y in range(h):
    r = int(20 + (y / h) * 40)
    g = int(25 + (y / h) * 60)
    b = int(45 + (y / h) * 30)
    draw.line([(0, y), (w, y)], fill=(r, g, b))

# 找中文字体
font_candidates = [
    "C:/Windows/Fonts/msyh.ttc",      # 微软雅黑
    "C:/Windows/Fonts/msyhbd.ttc",    # 微软雅黑粗体
    "C:/Windows/Fonts/simhei.ttf",    # 黑体
    "C:/Windows/Fonts/simsun.ttc",    # 宋体
]
font_path = None
for fp in font_candidates:
    if os.path.exists(fp):
        font_path = fp
        break

if not font_path:
    print("ERROR: no CJK font found")
    raise SystemExit(1)

# 主标题字体
try:
    title_font = ImageFont.truetype(font_path, 72)
    sub_font = ImageFont.truetype(font_path, 40)
    small_font = ImageFont.truetype(font_path, 28)
except Exception:
    title_font = ImageFont.load_default()
    sub_font = ImageFont.load_default()
    small_font = ImageFont.load_default()

# 绘制文字
title = "立秋 · 金气转场"
sub1 = "秋来气转金当令"
sub2 = "心平气和福自临"
footer = "荣浩说易·福运堂"

# 主标题居中（金色）
def draw_center(text, font, y, fill, outline=None):
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    x = (w - tw) // 2
    if outline:
        draw.text((x+2, y+2), text, font=font, fill=outline)
    draw.text((x, y), text, font=font, fill=fill)

# 金色描边
gold = (212, 175, 55)
light_gold = (240, 210, 120)
white = (255, 255, 255)

draw_center(title, title_font, 200, gold, outline=(0,0,0))
draw_center(sub1, sub_font, 380, white, outline=(0,0,0))
draw_center(sub2, sub_font, 450, white, outline=(0,0,0))
draw_center(footer, small_font, 650, light_gold, outline=(0,0,0))

# 简单装饰线
draw.rectangle([(400, 330), (800, 334)], fill=gold)
draw.rectangle([(450, 560), (750, 564)], fill=gold)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
img.save(OUT, 'JPEG', quality=92)
print(f"OK: {OUT}")
