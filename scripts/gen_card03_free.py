#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""重新生成 03 商品主图: 免费体验版(Agnes 底图 + PIL 文字)"""
import os
import re
import requests
from PIL import Image, ImageDraw, ImageFont

DIR = r"C:\Users\P15\Desktop\闲鱼账号包装"
OUT_RAW = os.path.join(DIR, "_raw_bg03.png")

# ── Agnes 文生图 ──
env = open(r"C:\Users\P15\AppData\Local\hermes\.env", encoding="utf-8").read()
KEY = re.search(r"^AGNES_API_KEY=(\S+)", env, re.M).group(1)
PROMPT = "中国传统月相星空，深蓝夜色，一轮明月与星轨，山水剪影，东方美学，氛围静谧，无水印无文字"

if not (os.path.exists(OUT_RAW) and os.path.getsize(OUT_RAW) > 1000):
    resp = requests.post(
        "https://apihub.agnes-ai.cn/v1/images/generations",
        headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"},
        json={"model": "agnes-image-2.1-flash", "prompt": PROMPT, "n": 1, "size": "1024x1024"},
        timeout=120,
    )
    resp.raise_for_status()
    url = resp.json()["data"][0]["url"]
    data = requests.get(url, timeout=120).content
    with open(OUT_RAW, "wb") as f:
        f.write(data)
    print("底图已重新生成 (Agnes)")
else:
    print("底图复用已有")

# ── 画卡 ──
FONT_B = "C:/Windows/Fonts/msyhbd.ttc"
FONT_R = "C:/Windows/Fonts/msyh.ttc"

img = Image.open(OUT_RAW).convert("RGB").resize((1024, 1024), Image.LANCZOS)
d = ImageDraw.Draw(img)


def center_text(text, y, size, fill, stroke=(0, 0, 0)):
    f = ImageFont.truetype(FONT_B, size)
    bbox = d.textbbox((0, 0), text, font=f)
    w = bbox[2] - bbox[0]
    x = (img.width - w) / 2 - bbox[0]
    d.text((x + 2, y + 2), text, font=f, fill=(0, 0, 0, 180), stroke_width=4, stroke_fill=(0, 0, 0))
    d.text((x, y), text, font=f, fill=fill, stroke_width=4, stroke_fill=stroke)


# 品牌章(无福运堂, 只有 "· 荣浩说易")
d.rounded_rectangle([40, 40, 210, 100], 12, fill=(178, 34, 34))
f = ImageFont.truetype(FONT_B, 24)
txt = "· 荣浩说易"
x = 125 - d.textlength(txt, font=f) / 2
d.text((x, 55), txt, font=f, fill=(255, 245, 220))

# 标题
center_text("出生时间解读", 380, 54, (255, 255, 255))
center_text("了解你的性格底色", 458, 54, (255, 255, 255))
# 副标题
center_text("传统文化视角 · 24小时出解读", 556, 30, (255, 235, 180))
# 价格: 免费体验(金色, 无"引流体验款")
center_text("免费体验", 850, 56, (255, 215, 90), stroke=(90, 60, 0))

out = os.path.join(DIR, "03_商品主图_出生时间解读_免费体验.png")
img.save(out, "PNG")
print("已生成:", out)
# 移除旧的 9.9 版本(备份仍在 _原版备份)
old = os.path.join(DIR, "03_商品主图_出生时间解读9.9.png")
if os.path.exists(old):
    os.remove(old)
    print("已删除旧版 03_...9.9.png")
os.remove(OUT_RAW)
