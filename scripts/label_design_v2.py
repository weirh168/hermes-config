#!/usr/bin/env python3
"""
一品老坛酸菜 — 标签设计优化稿 V2
更精细的设计：更好的排版、装饰元素、层次结构
"""

from PIL import Image, ImageDraw, ImageFont
import os

W, H = 1200, 1650

# 颜色方案
BG_TOP = (18, 55, 28)
BG_MID = (25, 70, 35)
BG_BOT = (30, 80, 40)
GOLD = (230, 180, 40)
AMBER = (200, 140, 30)
WHITE = (255, 255, 255)
LIGHT = (210, 225, 205)
DIM = (150, 170, 145)
CARD_DARK = (0, 0, 0, 50)
CARD_LIGHT = (255, 255, 255, 15)
DIVIDER = (200, 160, 40, 120)

def load_font(size):
    paths = [
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    ]
    for p in paths:
        try:
            return ImageFont.truetype(p, size)
        except:
            continue
    return ImageFont.load_default()

font_90 = load_font(90)
font_60 = load_font(60)
font_42 = load_font(42)
font_36 = load_font(36)
font_30 = load_font(30)
font_26 = load_font(26)
font_24 = load_font(24)
font_20 = load_font(20)
font_18 = load_font(18)

img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
draw = ImageDraw.Draw(img)

# ═══ 渐变背景 ═══
for y in range(H):
    ratio = y / H
    if ratio < 0.5:
        r = int(BG_TOP[0] + (BG_MID[0] - BG_TOP[0]) * ratio * 2)
        g = int(BG_TOP[1] + (BG_MID[1] - BG_TOP[1]) * ratio * 2)
        b = int(BG_TOP[2] + (BG_MID[2] - BG_TOP[2]) * ratio * 2)
    else:
        r2 = (ratio - 0.5) * 2
        r = int(BG_MID[0] + (BG_BOT[0] - BG_MID[0]) * r2)
        g = int(BG_MID[1] + (BG_BOT[1] - BG_MID[1]) * r2)
        b = int(BG_MID[2] + (BG_BOT[2] - BG_MID[2]) * r2)
    draw.line([(0, y), (W, y)], fill=(r, g, b, 255))

# ═══ 装饰：坛子剪影（极淡背景纹理） ═══
# 用椭圆模拟坛子轮廓
for cx, cy, rx, ry, alpha in [
    (600, 500, 350, 300, 8),
    (600, 500, 280, 240, 6),
    (600, 500, 200, 170, 4),
]:
    draw.ellipse([cx-rx, cy-ry, cx+rx, cy+ry], fill=(255, 255, 255, alpha))

# ═══ 顶部装饰线 ═══
draw.line([(100, 50), (1100, 50)], fill=GOLD, width=2)

# ═══ 品名区域 ═══
# 品名 — 金色大字
draw.text((600, 120), "一品老坛酸菜", fill=GOLD, font=font_90, anchor="mm")

# 品名下装饰线
line_y = 200
draw.line([(300, line_y), (900, line_y)], fill=AMBER, width=4)
# 中间加个小装饰
draw.polygon([(600, line_y-8), (615, line_y), (600, line_y+8), (585, line_y)], fill=GOLD)

# ═══ 左侧信息卡 ═══
card_w = 500
card_h = 480
card_l = [80, 240, 80 + card_w, 240 + card_h]
draw.rounded_rectangle(card_l, radius=16, fill=CARD_DARK)
draw.rounded_rectangle(card_l, radius=16, outline=(255, 255, 255, 40), width=2)

# 卡内标题
draw.text((330, 275), "产品基本信息", fill=GOLD, font=font_36, anchor="mm")

# 分割线
draw.line([(120, 310), (540, 310)], fill=DIVIDER, width=1)

# 左侧信息项
left_items = [
    ("品名", "一品老坛酸菜"),
    ("配料", "芥菜、水、大米粉"),
    ("执行标准", "GB2714"),
    ("登记证号", "GXZF0105000989"),
    ("保质期", "60天"),
    ("生产日期", "见封口处"),
    ("贮存方法", "冷藏、避光、防冻保存"),
    ("食用方法", "洗净后可烹饪食用。扫码见食谱"),
]

y = 340
for label, value in left_items:
    # 标签
    lb = font_26.getbbox(label)
    lw = lb[2] - lb[0]
    tag_bg = [120, y - 8, 120 + lw + 20, y + 22]
    draw.rounded_rectangle(tag_bg, radius=4, fill=GOLD)
    draw.text((130, y + 7), label, fill=(0, 0, 0), font=font_26, anchor="lm")
    
    # 值
    draw.text((130, y + 38), value, fill=LIGHT, font=font_24, anchor="lm")
    
    y += 55

# ═══ 右侧信息卡 ═══
card_r = [620, 240, 620 + card_w, 240 + card_h]
draw.rounded_rectangle(card_r, radius=16, fill=CARD_DARK)
draw.rounded_rectangle(card_r, radius=16, outline=(255, 255, 255, 40), width=2)

draw.text((870, 275), "厂家信息", fill=GOLD, font=font_36, anchor="mm")
draw.line([(660, 310), (1080, 310)], fill=DIVIDER, width=1)

right_items = [
    ("产地", "广西南宁市"),
    ("联系电话", "18577119567"),
    ("生产地址", "南宁市江南区三津大道58号邕州小镇A1-2栋西02号商铺"),
]

y = 340
for label, value in right_items:
    lb = font_26.getbbox(label)
    lw = lb[2] - lb[0]
    tag_bg = [660, y - 8, 660 + lw + 20, y + 22]
    draw.rounded_rectangle(tag_bg, radius=4, fill=GOLD)
    draw.text((670, y + 7), label, fill=(0, 0, 0), font=font_26, anchor="lm")
    
    # 长文本换行
    max_w = 400
    words = value
    if len(words) > 20:
        words = words[:20] + "..."
    draw.text((670, y + 38), words, fill=LIGHT, font=font_24, anchor="lm")
    
    y += 60

# ═══ 营养成分表 ═══
nutri_y = 750
nutri_h = 220
nutri_card = [80, nutri_y, 1120, nutri_y + nutri_h]
draw.rounded_rectangle(nutri_card, radius=16, fill=CARD_DARK)
draw.rounded_rectangle(nutri_card, radius=16, outline=(255, 255, 255, 40), width=2)

draw.text((600, nutri_y + 35), "营养成分表", fill=GOLD, font=font_42, anchor="mm")
draw.line([(120, nutri_y + 65), (1080, nutri_y + 65)], fill=DIVIDER, width=1)

# 表头
headers = ["项目", "每100克(g)", "营养素参考值 (%)"]
for i, h in enumerate(headers):
    x = 200 + i * 320
    draw.text((x, nutri_y + 90), h, fill=WHITE, font=font_26, anchor="lm")

# 数据
nutri_data = [
    ("能量", "65千焦(kJ)", "1%"),
    ("蛋白质", "1.6克(g)", "3%"),
    ("脂肪", "0克(g)", "0%"),
    ("碳水化合物", "2.2克(g)", "1%"),
    ("钠", "14毫克(mg)", "1%"),
]

for ri, (item, val, pct) in enumerate(nutri_data):
    ry = nutri_y + 120 + ri * 26
    draw.text((200, ry), item, fill=LIGHT, font=font_24, anchor="lm")
    draw.text((520, ry), val, fill=LIGHT, font=font_24, anchor="lm")
    draw.text((840, ry), pct, fill=LIGHT, font=font_24, anchor="lm")

# ═══ 底部净含量 ═══
bottom_y = nutri_y + nutri_h + 30
net_h = 80
net_card = [80, bottom_y, 1120, bottom_y + net_h]
draw.rounded_rectangle(net_card, radius=16, fill=AMBER)
draw.text((600, bottom_y + 40), "净含量：500克", fill=(0, 0, 0), font=font_60, anchor="mm")

# ═══ 底部装饰线 ═══
draw.line([(100, H - 50), (1100, H - 50)], fill=GOLD, width=2)

# ═══ 保存 ═══
out_dir = "E:/课程/每日内容/标签设计"
os.makedirs(out_dir, exist_ok=True)
out_path = os.path.join(out_dir, "一品老坛酸菜_标签设计_V2.png")
img.convert('RGB').save(out_path, 'PNG', quality=95)
print(f"✅ V2设计稿已保存: {out_path}")
