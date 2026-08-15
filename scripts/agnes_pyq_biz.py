#!/usr/bin/env python3
"""Agnes生成朋友圈配图(1080×1080) + PIL叠字 + 印章右下角
按《福运堂朋友圈制作流程标准化手册 V2.0》流水线：
①生图(Agnes替代豆包) ②无水印(Agnes天然无水印) ③品牌标识(印章图) ④LANCZOS输出1080×1080 JPEG95
"""
import base64
import json
import os
import urllib.request
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

KEY = base64.b64decode(Path.home().joinpath('.hermes/.agnes_key_b64').read_text().strip()).decode()
BASE = "https://apihub.agnes-ai.cn/v1"
MODEL = "agnes-image-2.1-flash"
SEAL = r"C:/Users/P15/AppData/Local/hermes/cache/images/img_e2906cb50246.jpg"

OUT_RAW = r"C:/Users/P15/AppData/Local/hermes/cache/images/pyq_20260809_biz_raw.png"
OUT_FINAL = r"E:/输出文章/图片/2026-08-09_乙亥日事业/配图_乙亥日事业.jpg"

NO_TEXT = " 纯图案装饰，禁止出现任何汉字文字，禁止印章文字，禁止手写文字，无水印，禁止八卦，禁止罗盘，禁止符咒，禁止鬼神形象"

prompt = (
    "中国风水意境水墨画，周日互动答疑主题：月光下的星象云图，"
    "银河与辰星闪烁，云气缭绕山峰，暖金与深蓝交织，神秘而宁静，"
    "画面留白有意境，淡雅高级，国风水墨风格" + NO_TEXT
)

# ① 生图
print("① Agnes生图...")
payload = {"model": MODEL, "prompt": prompt, "n": 1, "size": "1024x1024"}
req = urllib.request.Request(
    f"{BASE}/images/generations",
    data=json.dumps(payload).encode('utf-8'),
    headers={"Content-Type": "application/json", "Authorization": f"Bearer {KEY}"},
    method="POST",
)
with urllib.request.urlopen(req, timeout=120) as resp:
    data = json.loads(resp.read().decode('utf-8'))
url = data['data'][0]['url']
urllib.request.urlretrieve(url, OUT_RAW)
print(f"  底图OK: {url[:80]}")

# ② ③ ④ 叠加文字 + 印章 + 缩放1080
img = Image.open(OUT_RAW).convert('RGB')
w, h = img.size
print(f"  原始尺寸: {w}x{h}")

# 顶部/底部半透明带
overlay = Image.new('RGBA', (w, h), (0, 0, 0, 0))
draw = ImageDraw.Draw(overlay)
band_h = h // 3
for y in range(0, band_h):
    draw.line([(0, y), (w, y)], fill=(0, 0, 0, 80))
for y in range(h - band_h, h):
    draw.line([(0, y), (w, y)], fill=(0, 0, 0, 80))
img = Image.alpha_composite(img.convert('RGBA'), overlay)
draw = ImageDraw.Draw(img)

font_path = next((fp for fp in ["C:/Windows/Fonts/msyhbd.ttc", "C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simhei.ttf"] if os.path.exists(fp)), None)
if not font_path:
    raise SystemExit("no CJK font")

def center(text, idx, size, fill):
    font = ImageFont.truetype(font_path, size)
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    x = (w - tw) // 2
    y = h // 3 - 100 + idx * 70
    draw.text((x+2, y+2), text, font=font, fill=(0,0,0,180))
    draw.text((x, y), text, font=font, fill=fill)

center("乙 亥 日 · 周 日 答 疑", 0, 54, (212,175,55))
center("评论区报出生时间，我帮你看节奏", 1, 28, (255,255,255))
center("2026.08.09 · 互动答疑", 2, 26, (245,230,170))

# 印章右下角（代替文字署名）
if os.path.exists(SEAL):
    seal = Image.open(SEAL).convert('RGBA')
    seal_w = int(w * 0.11)
    seal_h = int(seal.height * seal_w / seal.width)
    seal = seal.resize((seal_w, seal_h), Image.LANCZOS)
    margin = int(w * 0.02)
    img.paste(seal, (w - seal_w - margin, h - seal_h - margin), seal)
    print(f"  印章右下角: {seal_w}x{seal_h}")

# LANCZOS 缩放 1080×1080
final = img.convert('RGB').resize((1080, 1080), Image.LANCZOS)
Path(OUT_FINAL).parent.mkdir(parents=True, exist_ok=True)
final.save(OUT_FINAL, 'JPEG', quality=95)
print(f"④ 输出OK: {OUT_FINAL} (1080x1080, JPEG95)")
