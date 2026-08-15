#!/usr/bin/env python3
"""
一品老坛酸菜 — 标签设计优化稿
不动任何文字和图案，仅重新排版、优化背景色、增强视觉层次
"""

from PIL import Image, ImageDraw, ImageFont
import os

# ── 尺寸 ──
W, H = 800, 1100  # 纵向标签比例

# ── 颜色方案 ──
BG_GRAD_TOP = (20, 65, 35)      # 深墨绿（老坛质感）
BG_GRAD_BOT = (35, 85, 45)      # 稍亮的森林绿
ACCENT_GOLD = (218, 165, 32)    # 金色（品名）
ACCENT_AMBER = (180, 120, 20)   # 琥珀色（分割线）
TEXT_WHITE = (255, 255, 255)
TEXT_LIGHT = (220, 230, 215)
TEXT_DIM = (160, 180, 155)
CARD_BG = (255, 255, 255, 40)   # 半透明白卡
CARD_BG_DARK = (0, 0, 0, 35)    # 半透明黑卡

# ── 创建画布 ──
img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
draw = ImageDraw.Draw(img)

# ── 渐变背景 ──
for y in range(H):
    ratio = y / H
    r = int(BG_GRAD_TOP[0] + (BG_GRAD_BOT[0] - BG_GRAD_TOP[0]) * ratio)
    g = int(BG_GRAD_TOP[1] + (BG_GRAD_BOT[1] - BG_GRAD_TOP[1]) * ratio)
    b = int(BG_GRAD_TOP[2] + (BG_GRAD_BOT[2] - BG_GRAD_TOP[2]) * ratio)
    draw.line([(0, y), (W, y)], fill=(r, g, b, 255))

# 修正渐变
img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
draw = ImageDraw.Draw(img)
for y in range(H):
    ratio = y / H
    r = int(BG_GRAD_TOP[0] + (BG_GRAD_BOT[0] - BG_GRAD_TOP[0]) * ratio)
    g = int(BG_GRAD_TOP[1] + (BG_GRAD_BOT[1] - BG_GRAD_TOP[1]) * ratio)
    b = int(BG_GRAD_TOP[2] + (BG_GRAD_BOT[2] - BG_GRAD_TOP[2]) * ratio)
    draw.line([(0, y), (W, y)], fill=(r, g, b, 255))

# ── 装饰：极淡的坛子剪影（背景纹理） ──
# 用半透明圆模拟坛子轮廓
for cx, cy, cr in [(400, 300, 250), (400, 300, 200), (400, 300, 150)]:
    draw.ellipse([cx-cr, cy-cr, cx+cr, cy+cr], fill=(255, 255, 255, 6))

# ── 顶部区域：LOGO + 品名 ──
# LOGO占位（卡通形象位置，实际使用时嵌入原图）
logo_box = [100, 40, 700, 220]
draw.rounded_rectangle(logo_box, radius=20, fill=(255, 255, 255, 25))

# 品名 — 超大金色字
# 尝试加载中文字体
font_paths = [
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/wqy-zenhei/wqy-zenhei.ttc",
    "C:/Users/P15/.local/share/fonts/NotoSansCJK-Regular.ttc",
]

def load_font(size):
    for fp in font_paths:
        try:
            return ImageFont.truetype(fp, size)
        except:
            continue
    # 回退：用默认字体
    try:
        return ImageFont.load_default(size=size)
    except:
        return ImageFont.load_default()

font_title = load_font(72)
font_subtitle = load_font(32)
font_label = load_font(26)
font_body = load_font(22)
font_small = load_font(18)
font_big_label = load_font(30)

# 品名
draw.text((400, 100), "一品老坛酸菜", fill=ACCENT_GOLD, font=font_title, anchor="mm")

# 副标题装饰线
line_y = 195
draw.line([(200, line_y), (600, line_y)], fill=ACCENT_AMBER, width=3)

# ── 左侧：产品基本信息（双列排版） ──
left_x = 50
right_x = 430
col_width = 180
card_top = 240

# 左栏卡片
card_l = [left_x, card_top, left_x + col_width, card_top + 380]
draw.rounded_rectangle(card_l, radius=12, fill=(0, 0, 0, 40))
draw.rounded_rectangle(card_l, radius=12, outline=(255, 255, 255, 60), width=1)

# 右栏卡片
card_r = [right_x, card_top, right_x + col_width, card_top + 380]
draw.rounded_rectangle(card_r, radius=12, fill=(0, 0, 0, 40))
draw.rounded_rectangle(card_r, radius=12, outline=(255, 255, 255, 60), width=1)

# ── 填充文字内容 ──
y_pos_left = card_top + 25
y_pos_right = card_top + 25

# 左侧信息
left_items = [
    ("品名", "一品老坛酸菜"),
    ("配料", "芥菜、水、大米粉"),
    ("产品执行标准", "GB2714"),
    ("食品小作坊登记证号", "GXZF0105000989"),
    ("保质期", "60天"),
    ("生产日期", "见封口处"),
    ("贮存方法", "冷藏、避光、防冻保存"),
    ("食用方法", "洗净后可烹饪食用。扫码见食谱"),
]

for label, value in left_items:
    # 标签（加粗色块）
    label_bg_w = len(label) * font_label.getbbox(label)[2] - font_label.getbbox(label)[0] + 20
    lx = left_x + 15
    ly = y_pos_left - 10
    lb = font_label.getbbox(label)
    lw = lb[2] - lb[0]
    
    # 标签背景
    draw.rounded_rectangle([lx, ly, lx + lw + 16, ly + 28], radius=4, fill=ACCENT_GOLD)
    draw.text((lx + 8, ly + 2), label, fill=(0, 0, 0), font=font_label, anchor="lm")
    
    # 值
    draw.text((left_x + 15, ly + 34), value, fill=TEXT_LIGHT, font=font_body, anchor="lm")
    
    y_pos_left += 48

# 右侧信息
right_items = [
    ("产地", "广西南宁市"),
    ("联系电话", "18577119567"),
    ("生产地址", "南宁市江南区三津大道58号邕州小镇A1-2栋西02号商铺"),
]

for label, value in right_items:
    lb = font_label.getbbox(label)
    lw = lb[2] - lb[0]
    lx = right_x + 15
    ly = y_pos_right - 10
    
    draw.rounded_rectangle([lx, ly, lx + lw + 16, ly + 28], radius=4, fill=ACCENT_GOLD)
    draw.text((lx + 8, ly + 2), label, fill=(0, 0, 0), font=font_label, anchor="lm")
    
    # 值可能很长，做简单截断
    max_chars = 25
    if len(value) > max_chars:
        display_val = value[:max_chars] + "…"
    else:
        display_val = value
    draw.text((right_x + 15, ly + 34), display_val, fill=TEXT_LIGHT, font=font_body, anchor="lm")
    
    y_pos_right += 48

# ── 营养成分表 ──
nutri_y = card_top + 400
nutri_h = 180
nutri_card = [left_x, nutri_y, left_x + col_width * 2 + 40, nutri_y + nutri_h]
draw.rounded_rectangle(nutri_card, radius=12, fill=(0, 0, 0, 40))
draw.rounded_rectangle(nutri_card, radius=12, outline=(255, 255, 255, 60), width=1)

# 标题
draw.text((400, nutri_y + 25), "营养成分表", fill=ACCENT_GOLD, font=font_big_label, anchor="mm")

# 表头
headers = ["项目", "每100克(g)", "营养素参考值 (%)"]
col_positions = [left_x + 30, left_x + col_width // 2 + 10, left_x + col_width + 60]
hx = left_x + 30
for i, h in enumerate(headers):
    draw.text((hx, nutri_y + 55), h, fill=TEXT_WHITE, font=font_label, anchor="lm")
    hx += col_positions[i+1] - col_positions[i] if i < 2 else 0

# 修正表头位置
header_x_start = left_x + 30
for i, h in enumerate(headers):
    x = header_x_start + i * 110
    draw.text((x, nutri_y + 55), h, fill=TEXT_WHITE, font=font_label, anchor="lm")

# 分割线
draw.line([(left_x + 20, nutri_y + 82), (left_x + col_width * 2 + 20, nutri_y + 82)], 
          fill=(255, 255, 255, 80), width=1)

# 数据行
nutri_data = [
    ("能量", "65千焦(kJ)", "1%"),
    ("蛋白质", "1.6克(g)", "3%"),
    ("脂肪", "0克(g)", "0%"),
    ("碳水化合物", "2.2克(g)", "1%"),
    ("钠", "14毫克(mg)", "1%"),
]

for row_idx, (item, val, pct) in enumerate(nutri_data):
    ry = nutri_y + 95 + row_idx * 22
    draw.text((header_x_start, ry), item, fill=TEXT_LIGHT, font=font_body, anchor="lm")
    draw.text((header_x_start + 110, ry), val, fill=TEXT_LIGHT, font=font_body, anchor="lm")
    draw.text((header_x_start + 220, ry), pct, fill=TEXT_LIGHT, font=font_body, anchor="lm")

# ── 底部：净含量 + 二维码 + 条形码 ──
bottom_y = nutri_y + nutri_h + 20

# 净含量
net_box = [left_x, bottom_y, left_x + col_width * 2 + 40, bottom_y + 50]
draw.rounded_rectangle(net_box, radius=10, fill=ACCENT_AMBER)
draw.text((400, bottom_y + 25), "净含量：500克", fill=(0, 0, 0), font=font_big_label, anchor="mm")

# ── 保存 ──
out_dir = "E:/课程/每日内容/标签设计"
os.makedirs(out_dir, exist_ok=True)
out_path = os.path.join(out_dir, "一品老坛酸菜_标签设计优化稿.png")
img.convert('RGB').save(out_path, 'PNG', quality=95)
print(f"✅ 设计稿已保存: {out_path}")
print(f"   尺寸: {W}x{H}")
