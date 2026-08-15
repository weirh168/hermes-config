#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""批量重做 5 张商品图: 去掉价格(全新底图)"""
import os
import re
import requests
from PIL import Image, ImageDraw, ImageFont

DIR = r"C:\Users\P15\Desktop\闲鱼账号包装"
RAW = os.path.join(DIR, "_raw_noprice")
os.makedirs(RAW, exist_ok=True)

env = open(r"C:\Users\P15\AppData\Local\hermes\.env", encoding="utf-8").read()
KEY = re.search(r"^AGNES_API_KEY=(\S+)", env, re.M).group(1)
FONT_B = "C:/Windows/Fonts/msyhbd.ttc"

JOBS = [
    ("03_商品主图_出生时间解读.png",
     "中国传统月相星空，深蓝夜色，一轮明月与星轨，山水剪影，东方美学，氛围静谧，纯图案装饰，禁止出现任何汉字文字，无水印",
     ["出生时间解读", "了解你的性格底色"], "传统文化视角 · 24小时出解读"),
    ("09_商品主图_居住美学.png",
     "中式庭院一角，木格窗、茶壶、绿竹，阳光洒落，禅意茶室氛围，暖色调，纯图案装饰，禁止出现任何汉字文字，无水印",
     ["居住美学咨询", "空间布局优化建议"], "环境美学+传统文化 · 24小时内出方案"),
    ("10_商品主图_姓名文化研究.png",
     "中国书法意象，一支毛笔悬于宣纸之上，墨迹飞白，淡雅背景，笔走龙蛇的气韵，纯图案装饰，禁止出现任何汉字文字，无水印",
     ["姓名文化研究", "你的名字藏着什么信息"], "传统文化视角 · 24小时出分析"),
    ("11_商品主图_好日子策划.png",
     "中国传统黄历老历书风格，米黄色旧纸张纹理，红绳挂坠装饰，毛笔与墨砚，灯笼点缀，喜庆雅致的中式氛围，画面中央留白，纯图案装饰，禁止出现任何汉字文字、禁止印章文字、禁止手写文字，无水印",
     ["好日子策划", "重要日子挑个良辰参考"], "节气+传统历法参考 · 24小时内出方案"),
    ("12_商品主图_人生专项分析.png",
     "中国古代书房，卷轴书案、茶杯、烛光，暖黄灯光，书卷气，禅意静谧，纯图案装饰，禁止出现任何汉字文字，无水印",
     ["人生专项分析", "事业方向感情走向深度解读"], "一对一 · 专项分析 · 24小时内出方案"),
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


def card(out_name, bg, title_lines, subtitle):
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
    # 无价格行
    out = os.path.join(DIR, out_name)
    img.save(out, "PNG")
    print(f"  [card] {out_name}", flush=True)


if __name__ == "__main__":
    print("== 去价格重做 5 张 ==", flush=True)
    for out_name, prompt, title, sub in JOBS:
        bg = agnes_bg(out_name, prompt)
        card(out_name, bg, title, sub)
    for f in os.listdir(RAW):
        os.remove(os.path.join(RAW, f))
    os.rmdir(RAW)
    print("== 完成 ==", flush=True)
