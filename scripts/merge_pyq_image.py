#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""朋友圈配图叠字+印章"""

from PIL import Image, ImageDraw, ImageFont
import os

# 输入输出路径
input_path = r'E:/输出文章/图片/2026-08-12_事业格局/配图_事业格局.png'
output_path = r'E:/输出文章/图片/2026-08-12_事业格局/配图_事业格局_最终.jpg'
seal_path = r'D:\懂你心声小程序\miniprogram\images\seal.jpg'

# 文字内容
main_title = "事业格局"
sub_title = "不是努力不够，是格局没选对"

# 打开图片
img = Image.open(input_path)
w, h = img.size

# 确保是RGB模式
if img.mode != 'RGB':
    img = img.convert('RGB')

draw = ImageDraw.Draw(img)

# 字体大小（根据图片尺寸动态计算）
font_size_main = int(w * 0.06)  # 主标题
font_size_sub = int(w * 0.035)  # 副标题

try:
    font_main = ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc", font_size_main)
    font_sub = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", font_size_sub)
except:
    font_main = ImageFont.load_default()
    font_sub = ImageFont.load_default()

# 主标题位置（居中偏上）
text_bbox = draw.textbbox((0, 0), main_title, font=font_main)
text_w = text_bbox[2] - text_bbox[0]
x_main = (w - text_w) // 2
y_main = int(h * 0.15)

# 绘制主标题（白字黑描边）
draw.text((x_main, y_main), main_title, fill='white', font=font_main)
draw.text((x_main-1, y_main), main_title, fill='black', font=font_main)
draw.text((x_main+1, y_main), main_title, fill='black', font=font_main)
draw.text((x_main, y_main-1), main_title, fill='black', font=font_main)
draw.text((x_main, y_main+1), main_title, fill='black', font=font_main)

# 副标题位置
text_bbox = draw.textbbox((0, 0), sub_title, font=font_sub)
text_w = text_bbox[2] - text_bbox[0]
x_sub = (w - text_w) // 2
y_sub = y_main + font_size_main + int(h * 0.03)

# 绘制副标题（金色）
draw.text((x_sub, y_sub), sub_title, fill='#FFD700', font=font_sub)

# 印章（右下角）
if os.path.exists(seal_path):
    try:
        seal = Image.open(seal_path).convert('RGBA')
        seal_w = int(w * 0.11)  # 印章宽≈11%
        seal_ratio = seal.height / seal.width
        seal_h = int(seal_w * seal_ratio)
        seal = seal.resize((seal_w, seal_h), Image.Resampling.LANCZOS)
        
        # 贴到右下角
        x_seal = w - seal_w - int(w * 0.02)
        y_seal = h - seal_h - int(h * 0.02)
        
        # 使用alpha blend
        img.paste(seal, (x_seal, y_seal), seal)
    except Exception as e:
        print(f"印章处理失败: {e}")

# 保存（JPEG 95%质量）
img = img.convert('RGB')
img.save(output_path, 'JPEG', quality=95, subsampling=0)
print(f"✅ 完成: {output_path}")
print(f"📐 尺寸: {img.size}")
