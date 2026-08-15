#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""重做 12: 标题改为 事业、情感、婚姻、财富畅聊"""
import os
import re
import requests
from PIL import Image, ImageDraw, ImageFont

DIR = r"C:\Users\P15\Desktop\闲鱼账号包装"
OUT_RAW = os.path.join(DIR, "_raw_bg12c.png")

env = open(r"C:\Users\P15\AppData\Local\hermes\.env", encoding="utf-8").read()
KEY = re.search(r"^AGNES_API_KEY=(\S+)", env, re.M).group(1)
PROMPT = "中国古代书房，卷轴书案、茶杯、烛光，暖黄灯光，书卷气，禅意静谧，纯图案装饰，禁止出现任何汉字文字，无水印"

if not (os.path.exists(OUT_RAW) and os.path.getsize(OUT_RAW) > 1000):
    r = requests.post(
        "https://apihub.agnes-ai.cn/v1/images/generations",
        headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"},
        json={"model": "agnes-image-2.1-flash", "prompt": PROMPT, "n": 1, "size": "1024x1024"},
        timeout=120,
    )
    r.raise_for_status()
    url = r.json()["data"][0]["url"]
    data = requests.get(url, timeout=120).content
    with open(OUT_RAW, "wb") as f:
        f.write(data)
    print("底图已生成 (Agnes)")

FONT_B = "C:/Windows/Fonts/msyhbd.ttc"
img = Image.open(OUT_RAW).convert("RGB").resize((1024, 1024), Image.LANCZOS)
d = ImageDraw.Draw(img)

d.rounded_rectangle([40, 40, 210, 100], 12, fill=(178, 34, 34))
f = ImageFont.truetype(FONT_B, 24)
txt = "· 荣浩说易"
x = 125 - d.textlength(txt, font=f) / 2
d.text((x, 55), txt, font=f, fill=(255, 245, 220))


def ct(text, y, size, fill, stroke=(0, 0, 0)):
    f = ImageFont.truetype(FONT_B, size)
    bbox = d.textbbox((0, 0), text, font=f)
    w = bbox[2] - bbox[0]
    x = (img.width - w) / 2 - bbox[0]
    d.text((x + 2, y + 2), text, font=f, fill=(0, 0, 0, 180), stroke_width=4, stroke_fill=(0, 0, 0))
    d.text((x, y), text, font=f, fill=fill, stroke_width=4, stroke_fill=stroke)


ct("事业 · 情感 · 婚姻 · 财富", 380, 50, (255, 255, 255))
ct("畅聊", 460, 54, (255, 255, 255))
ct("一对一 · 交流 · 24小时内出方案", 556, 30, (255, 235, 180))

out = os.path.join(DIR, "12_商品主图_事业情感婚姻财富交流.png")
img.save(out, "PNG")
print("已生成:", out)
os.remove(OUT_RAW)
