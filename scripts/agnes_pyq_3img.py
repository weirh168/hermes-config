#!/usr/bin/env python3
"""Agnes生成3张朋友圈配图 + PIL叠字"""
import base64
import json
import os
import urllib.request
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

KEY = base64.b64decode(Path.home().joinpath('.hermes/.agnes_key_b64').read_text().strip()).decode()
BASE = "https://apihub.agnes-ai.cn/v1"
MODEL = "agnes-image-2.1-flash"
OUT_DIR = Path(r"E:/输出文章/图片/2026-08-09_立秋朋友圈")

NO_TEXT = " 纯图案装饰，禁止出现任何汉字文字，禁止印章文字，禁止手写文字，无水印，禁止八卦，禁止罗盘，禁止符咒，禁止鬼神形象"

IMAGES = [
    {
        "name": "金句图_立秋转场.jpg",
        "prompt": "中国风水意境水墨画，立秋主题：金色与深蓝交织的秋日氛围，远山如黛，金黄色银杏叶飘落，河流蜿蜒，云气流动，画面留白有意境，淡雅高级" + NO_TEXT,
        "overlay": [
            ("立 秋 · 金 气 转 场", 0, 56, (212,175,55)),
            ("秋来气转金当令，心平气和福自临", 1, 34, (255,255,255)),
        ],
    },
    {
        "name": "案例图_晒背养生.jpg",
        "prompt": "清晨阳光洒在窗边的中式庭院，一位老人坐竹椅晒背，温暖晨光，银杏叶飘落，宁静祥和，水墨淡彩风格，温暖治愈" + NO_TEXT,
        "overlay": [
            ("早起晒背15分钟", 0, 44, (255,255,255)),
            ("借天阳，补身阳", 1, 30, (245,230,170)),
        ],
    },
    {
        "name": "互动图_月下转场.jpg",
        "prompt": "秋夜圆月挂天际，山间云雾缭绕，溪边银杏树金黄，一弯明月倒映水面，宁静深远的中国水墨夜景，意境悠远" + NO_TEXT,
        "overlay": [
            ("秋天开始了", 0, 44, (255,255,255)),
            ("你也该转场了", 1, 34, (245,230,170)),
        ],
    },
]

def agnes_gen(prompt, out_path):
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
    urllib.request.urlretrieve(url, out_path)
    return out_path

def overlay_text(img_path, texts):
    img = Image.open(img_path).convert('RGB')
    w, h = img.size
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

    for text, idx, size, fill in texts:
        center(text, idx, size, fill)

    # 品牌署名右下角
    small_font = ImageFont.truetype(font_path, 24)
    footer = "荣浩说易·福运堂"
    bbox = draw.textbbox((0, 0), footer, font=small_font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    fx = w - tw - 20
    fy = h - th - 20
    draw.text((fx+2, fy+2), footer, font=small_font, fill=(0,0,0,180))
    draw.text((fx, fy), footer, font=small_font, fill=(245,230,170))

    img.convert('RGB').save(img_path, 'JPEG', quality=92)

OUT_DIR.mkdir(parents=True, exist_ok=True)
for spec in IMAGES:
    out = OUT_DIR / spec["name"]
    print(f"生成: {spec['name']}")
    agnes_gen(spec["prompt"], out)
    overlay_text(out, spec["overlay"])
    print(f"  OK: {out}")

print("完成3张配图")
