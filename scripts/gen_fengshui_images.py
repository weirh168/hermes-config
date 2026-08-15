from PIL import Image, ImageDraw, ImageFont
import os

out_dir = "C:/Users/P15/Desktop/福运堂文章/images"
os.makedirs(out_dir, exist_ok=True)

# Load font
try:
    font_lg = ImageFont.truetype("C:/Users/P15/.fonts/simhei.ttf", 28)
    font_md = ImageFont.truetype("C:/Users/P15/.fonts/simhei.ttf", 20)
    font_sm = ImageFont.truetype("C:/Users/P15/.fonts/simhei.ttf", 16)
except:
    font_lg = ImageFont.load_default()
    font_md = font_lg
    font_sm = font_lg

# --- 图1：藏风示意图 ---
img = Image.new('RGB', (600, 400), '#f0f5f0')
draw = ImageDraw.Draw(img)

mountains = [(50, 200), (200, 120), (350, 180)]
for cx, cy in mountains:
    draw.polygon([(cx-80, 400), (cx, cy), (cx+80, 400)], fill='#4a7c4a', outline='#2d5a2d', width=2)

draw.rectangle([250, 280, 320, 350], fill='#d4a574', outline='#8b6f47', width=2)
draw.polygon([(245, 280), (285, 250), (325, 280)], fill='#c0392b', outline='#8b6f47', width=2)

for x, y in [(100, 60), (280, 50), (450, 70)]:
    draw.line([(x-20, y-20), (x+20, y+20)], fill='#e74c3c', width=3)
    draw.line([(x+20, y+20), (x, y+25)], fill='#e74c3c', width=3)

draw.text((380, 50), '风被山挡住', fill='#c0392b', font=font_md)
draw.text((260, 360), '气聚之地', fill='#2d5a2d', font=font_md)

img.save(os.path.join(out_dir, 'cangfeng.png'))
print('cangfeng.png OK')

# --- 图2：水抱示意图 ---
img2 = Image.new('RGB', (600, 400), '#f0f8ff')
draw2 = ImageDraw.Draw(img2)

points = [(0, 200), (100, 180), (200, 250), (300, 300), (400, 280), (500, 310), (600, 290)]
for i in range(len(points)-1):
    draw2.line([points[i], points[i+1]], fill='#3498db', width=25)

draw2.rectangle([230, 180, 290, 240], fill='#d4a574', outline='#8b6f47', width=2)
draw2.polygon([(225, 180), (260, 155), (295, 180)], fill='#c0392b', outline='#8b6f47', width=2)

draw2.text((30, 30), '水抱住的地方，气在此聚集', fill='#2980b9', font=font_md)
draw2.text((260, 250), '吉地', fill='#27ae60', font=font_sm)

img2.save(os.path.join(out_dir, 'shuibao.png'))
print('shuibao.png OK')

# --- 图3：郭璞《葬书》引用图 ---
img3 = Image.new('RGB', (600, 250), '#faf6ed')
draw3 = ImageDraw.Draw(img3)

draw3.rectangle([30, 20, 570, 200], fill='#fff9f0', outline='#c0392b', width=2)
draw3.text((60, 40), '《葬书》郭璞', fill='#8b4513', font=font_lg)
draw3.text((60, 90), '气乘风则散，界水则止。', fill='#333', font=font_md)
draw3.text((60, 125), '古人聚之使不散，行之使有止，', fill='#333', font=font_md)
draw3.text((60, 160), '故谓之风水。', fill='#333', font=font_md)

img3.save(os.path.join(out_dir, 'zangshu.png'))
print('zangshu.png OK')

print('\n3张配图已生成')
