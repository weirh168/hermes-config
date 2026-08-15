#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""闲鱼账号包装素材生成器 — 通义万相 wanx-v1 底图 + PIL 中文文字叠加"""
import base64
import io
import json
import os
import re
import sys
import time
import urllib.request

OUT = r"C:\Users\P15\Desktop\闲鱼账号包装"
RAW = os.path.join(OUT, "_raw")
os.makedirs(RAW, exist_ok=True)

# ── Agnes 文生图 (agnes-image-2.1-flash @ apihub.agnes-ai.cn) ──
import base64

API_IMG = "https://apihub.agnes-ai.cn/v1/images/generations"
KEY = ""
env = open(r"C:\Users\P15\AppData\Local\hermes\.env", encoding="utf-8").read()
m = re.search(r"^AGNES_API_KEY=(\S+)", env, re.M)
if not m:
    import base64 as _b64
    m2 = re.search(r"^AGNES_API_KEY=(\S+)", open(r"C:\Users\P15\AppData\Local\hermes\agnes.env", encoding="utf-8").read(), re.M)
    if m2:
        KEY = m2.group(1)
    else:
        KEY = _b64.b64decode(open(r"C:\Users\P15\AppData\Local\hermes\.agnes_key_b64").read().strip()).decode()
else:
    KEY = m.group(1)

import requests


def wanx(prompt, size="1024*1024", retries=2):
    """Agnes 文生图 (原 wanx 入口保留函数名, 内部改走 Agnes)"""
    resp = requests.post(
        API_IMG,
        headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"},
        json={"model": "agnes-image-2.1-flash", "prompt": prompt, "n": 1, "size": size.replace("*", "x")},
        timeout=90,
    )
    if resp.status_code != 200:
        raise RuntimeError(f"Agnes image API {resp.status_code}: {resp.text[:200]}")
    imgs = resp.json().get("data", [])
    if not imgs or not imgs[0].get("url"):
        raise RuntimeError("Agnes image: no url in response")
    return imgs[0]["url"]


def fetch(url):
    return requests.get(url, timeout=90).content


def gen_bg(name, prompt, size="1024*1024"):
    path = os.path.join(RAW, name + ".png")
    if os.path.exists(path) and os.path.getsize(path) > 1000:
        print(f"  [skip] {name} (已存在)")
        return path
    print(f"  [gen]  {name} ...", flush=True)
    url = wanx(prompt, size)
    data = fetch(url)
    with open(path, "wb") as f:
        f.write(data)
    print(f"  [ok]   {name} ({len(data)//1024}KB)", flush=True)
    return path


# ── PIL 叠加 ──
from PIL import Image, ImageDraw, ImageFont

FONT_B = "C:/Windows/Fonts/msyhbd.ttc"   # 微软雅黑粗体
FONT_R = "C:/Windows/Fonts/msyh.ttc"     # 微软雅黑
FONT_K = "C:/Windows/Fonts/simkai.ttf"   # 楷体(回退)
FONT_S = "C:/Windows/Fonts/simhei.ttf"   # 黑体(回退)


def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.truetype(FONT_R, size)


def draw_center_text(img, text, y, size, fill=(255, 255, 255), shadow=True, stroke=(0, 0, 0)):
    d = ImageDraw.Draw(img)
    f = font(FONT_B, size)
    bbox = d.textbbox((0, 0), text, font=f)
    w = bbox[2] - bbox[0]
    x = (img.width - w) / 2 - bbox[0]
    if shadow:
        d.text((x + 2, y + 2), text, font=f, fill=(0, 0, 0, 180), stroke_width=4, stroke_fill=(0, 0, 0))
    d.text((x, y), text, font=f, fill=fill, stroke_width=4, stroke_fill=(0, 0, 0))
    return img


def draw_left_text(img, text, x, y, size, fill=(255, 255, 255)):
    d = ImageDraw.Draw(img)
    f = font(FONT_B, size)
    if fill == (255, 255, 255):
        d.text((x + 2, y + 2), text, font=f, fill=(0, 0, 0, 180), stroke_width=4, stroke_fill=(0, 0, 0))
    d.text((x, y), text, font=f, fill=fill, stroke_width=4, stroke_fill=(0, 0, 0))
    return img


def product_card(name, bg, title, subtitle, price, extra=""):
    img = Image.open(bg).convert("RGB").resize((1024, 1024), Image.LANCZOS)
    # 品牌章(左上)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([40, 40, 210, 100], 12, fill=(178, 34, 34, 235))
    f = font(FONT_B, 30)
    d.text((58, 50), "福运堂", font=f, fill=(255, 255, 255))
    d.text((150, 56), "· 荣浩说易", font=font(FONT_R, 22), fill=(255, 245, 220))
    # 标题(中上,最多两行)
    lines = title.split("\n") if "\n" in title else [title]
    y = 380
    for ln in lines:
        draw_center_text(img, ln, y, 54, (255, 255, 255))
        y += 78
    # 副标题
    draw_center_text(img, subtitle, y + 10, 30, (255, 235, 180))
    # 价格(底部)
    if price:
        if "免费" in price:
            draw_center_text(img, price, 860, 52, (255, 215, 90))
        else:
            draw_center_text(img, price, 860, 56, (255, 60, 60), stroke=(80, 0, 0))
    if extra:
        draw_center_text(img, extra, 940, 24, (255, 255, 255))
    out = os.path.join(OUT, name + ".png")
    img.save(out, "PNG")
    print(f"  [card] {name}.png", flush=True)
    return out


def make_avatar(bg):
    img = Image.open(bg).convert("RGB").resize((1024, 1024), Image.LANCZOS)
    # 红印章方块
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([312, 300, 712, 700], 24, fill=(178, 34, 34, 240))
    f = font(FONT_B, 260)
    d.text((408, 380), "福", font=f, fill=(255, 255, 255))
    f2 = font(FONT_R, 44)
    d.text((362, 730), "荣浩说易", font=f2, fill=(255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0))
    out = os.path.join(OUT, "01_头像_荣浩说易.png")
    img.save(out, "PNG")
    print(f"  [card] 01_头像_荣浩说易.png", flush=True)


def make_banner(bg):
    img = Image.open(bg).convert("RGB")
    img = img.resize((1280, 720), Image.LANCZOS) if img.width < 1280 else img
    # 顶部暗带方便文字
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, img.width, 130], fill=(20, 16, 12, 170))
    d.rectangle([0, img.height - 110, img.width, img.height], fill=(20, 16, 12, 170))
    draw_center_text(img, "福 运 堂", 28, 66, (255, 255, 255))
    draw_center_text(img, "传统文化研究者 · 荣浩说易", img.height - 92, 34, (255, 235, 180))
    out = os.path.join(OUT, "02_主页背景_福运堂.png")
    img.save(out, "PNG")
    print(f"  [card] 02_主页背景_福运堂.png", flush=True)


def main():
    print("== 1/3 生成底图(wanx) ==", flush=True)
    bgs = {
        "bg_avatar": "中国传统红印章风格，米白宣纸底，印章为篆书『福』字，右上角有淡淡梅花枝，极简雅致，无水印无文字，国风水墨",
        "bg_banner": "中国传统山水画横幅，远山云雾，松树，留白意境，水墨丹青风格，雅致高级，无水印无文字",
        "bg_chusheng": "中国传统月相星空，深蓝夜色，一轮明月与星轨，山水剪影，东方美学，氛围静谧，无水印无文字",
        "bg_renshang": "中国山水画风格岔路口，一条古道分向远山与河流，晨雾，寓意人生选择，水墨风，无水印无文字",
        "bg_shendu": "中国古代竹简卷轴展开，宣纸质感，旁边一支毛笔和砚台，暖黄灯光，书卷气，无水印无文字",
        "bg_xingming": "中国书法意象，一支毛笔悬于宣纸之上，墨迹飞白，淡雅背景，笔走龙蛇的气韵，无水印无文字",
        "bg_jiaju": "中式庭院一角，木格窗、茶壶、绿竹，阳光洒落，禅意茶室氛围，暖色调，无水印无文字",
        "bg_free": "中国古籍线装书叠放，泛黄书页，烛光氛围，书香气，柔和暖色，无水印无文字",
    }
    for name, prompt in bgs.items():
        gen_bg(name, prompt)

    print("== 2/3 头像与主页背景 ==", flush=True)
    make_avatar(os.path.join(RAW, "bg_avatar.png"))
    make_banner(os.path.join(RAW, "bg_banner.png"))

    print("== 3/3 商品主图 ==", flush=True)
    product_card("03_商品主图_出生时间解读9.9",
                 os.path.join(RAW, "bg_chusheng.png"),
                 "出生时间解读\n了解你的性格底色", "传统文化视角 · 24小时出解读", "¥9.9",
                 "引流体验款")
    product_card("04_商品主图_人生方向9.9",
                 os.path.join(RAW, "bg_renshang.png"),
                 "人生方向咨询\n选工作还是选行业", "给你一个全新视角 · 24小时出解读", "¥9.9",
                 "引流体验款")
    product_card("05_商品主图_深度分析198",
                 os.path.join(RAW, "bg_shendu.png"),
                 "深度自我分析\n事业×感情×性格完整报告", "6大维度 · 48小时出报告", "¥198",
                 "主推 · 送报告+答疑")
    product_card("06_商品主图_姓名分析68",
                 os.path.join(RAW, "bg_xingming.png"),
                 "姓名分析\n你的名字藏着什么信息", "传统文化视角 · 24小时出分析", "¥68",
                 "轻量深度款")
    product_card("07_商品主图_家居布局68",
                 os.path.join(RAW, "bg_jiaju.png"),
                 "家居布局咨询\n居住空间环境优化建议", "空间美学+传统文化 · 48小时出建议", "¥68",
                 "空间优化款")
    product_card("08_商品主图_免费知识包0",
                 os.path.join(RAW, "bg_free.png"),
                 "传统文化入门知识包\n关注即可领取", "拍下后私信领取 · 限时免费", "免费领取",
                 "引流款 · 加微信发资料")
    print("== 完成 ==", flush=True)
    print("输出目录:", OUT, flush=True)


if __name__ == "__main__":
    main()
