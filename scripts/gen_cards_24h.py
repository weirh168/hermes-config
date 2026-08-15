#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""批量重做 09/11/12: 交付时间统一 24小时内出方案"""
import os
import re
import requests
from PIL import Image, ImageDraw, ImageFont

DIR = r"C:\Users\P15\Desktop\闲鱼账号包装"
RAW = os.path.join(DIR, "_raw_t24")
os.makedirs(RAW, exist_ok=True)

env = open(r"C:\Users\P15\AppData\Local\hermes\.env", encoding="utf-8").read()
KEY = re.search(r"^AGNES_API_KEY=(\S+)", env, re.M).group(1)
FONT_B = "C:/Windows/Fonts/msyhbd.ttc"

JOBS = [
    ("09_商品主图_居住美学198.png",
     "中式庭院一角，木格窗、茶壶、绿竹，阳光洒落，禅意茶室氛围，暖色调，无水印无文字",
     ["居住美学咨询", "空间布局优化建议"], "环境美学+传统文化 · 24小时内出方案", "¥198"),
    ("11_商品主图_好日子策划68.png",
     "中国传统节气历法意象，黄历纸张、朱红印章、文房四宝、灯笼，喜庆雅致，无水印无文字",
     ["好日子策划", "重要日子挑个良辰参考"], "节气+传统历法参考 · 24小时内出方案", "¥68"),
    ("12_商品主图_人生专项分析69.png",
     "中国古代书房，卷轴书案、茶杯、烛光，暖黄灯光，书卷气，禅意静谧，无水印无文字",
     ["人生专项分析", "事业方向感情走向深度解读"], "一对一 · 6大维度 · 24小时内出方案", "¥69"),
]


def agnes_bg(name, prompt):
    path = os.path.join(RAW, name + ".png")
    if os.path.exists(path) and os.path.getsize(path) > 1000:
        return path
    print(f"  [gen] {name} ...", flush=True)
    r = requests.post(
        "https://apihub.agnes-ai.cn/v1/images/generations",
        headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"},
        json={"model": "agnes-image-2.1-flash", "prompt": prompt, "n": 1, "size": "1024x1024"},
        timeout=120,
    )
    r.raise_for_status()
    url = r.json()["data"][0]["url"]
    data = requests.get(url, timeout=120).content
    with open(path, "wb") as f:
        f.write(data)
    print(f"  [ok]  {name}", flush=True)
    return path


def card(out_name, bg, title_lines, subtitle, price):
    img = Image.open(bg).convert("RGB").resize((1024, 1024), Image.LANCZOS)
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

    y = 380
    for ln in title_lines:
        ct(ln, y, 54, (255, 255, 255))
        y += 78
    ct(subtitle, y + 10, 30, (255, 235, 180))
    ct(price, 860, 56, (255, 60, 60), (80, 0, 0))
    out = os.path.join(DIR, out_name)
    img.save(out, "PNG")
    print(f"  [card] {out_name}", flush=True)


for out_name, prompt, title, sub, price in JOBS:
    bg = agnes_bg(out_name, prompt)
    card(out_name, bg, title, sub, price)

for f in os.listdir(RAW):
    os.remove(os.path.join(RAW, f))
os.rmdir(RAW)
print("== 完成 ==")
