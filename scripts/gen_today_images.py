#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""单独生成今日文章配图"""
import os
import sys
import json
import requests
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(r"E:/输出文章/图片")
DESKTOP_DIR = Path(r"C:/Users/P15/Desktop/浩说心语")

API_KEY = os.environ.get("AGNES_API_KEY", "")
if not API_KEY:
    env_file = os.path.expanduser("~/.hermes/agnes.env")
    if os.path.exists(env_file):
        with open(env_file) as f:
            for line in f:
                if "AGNES_API_KEY" in line and "=" in line:
                    parts = line.split("=", 1)
                    if len(parts) > 1:
                        API_KEY = parts[1].strip().strip('"').strip("'")

API_URL = "https://apihub.agnes-ai.cn/v1/images/generations"

# 今日主题
TOPIC = "职场边界感"
DATE = datetime.now().strftime("%Y%m%d")

def generate_image(prompt, filename, size="1080x1080"):
    """生成单张配图"""
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": "stable-diffusion-xl-1024-v1-0",
        "prompt": f"{prompt}, photography style, natural lighting, shallow depth of field f/2.8, realistic, high quality, STRICT_BAN text watermarks logos",
        "size": size,
        "n": 1
    }
    
    try:
        resp = requests.post(API_URL, headers=headers, json=payload, timeout=120)
        if resp.status_code == 200:
            data = resp.json()
            img_url = data["data"][0]["url"]
            
            # 下载图片
            img_resp = requests.get(img_url, timeout=60)
            if img_resp.status_code == 200:
                img_dir = BASE_DIR / f"{TOPIC}_v4热点版_插图"
                img_dir.mkdir(parents=True, exist_ok=True)
                img_path = img_dir / filename
                img_path.write_bytes(img_resp.content)
                print(f"  ✓ {filename}")
                return True
        else:
            print(f"  ✗ API error: {resp.status_code}")
            return False
    except Exception as e:
        print(f"  ✗ Error: {e}")
        return False
    
    return False

print("=" * 60)
print("📋 生成今日配图")
print("=" * 60)
print(f"  主题：{TOPIC}")
print(f"  日期：{DATE}")
print("=" * 60)

# 三张配图
prompts = [
    ("插图1_开头.jpg", "职场办公室场景，一个疲惫的上班族坐在电脑前，窗外是夜晚的城市灯光，压抑的职场氛围，电影感构图"),
    ("插图2_中间.jpg", "办公室场景，同事围着主角让帮忙，主角面露难色但嘴上答应，体现职场边界感困境"),
    ("插图3_结尾.jpg", "周五傍晚，主角合上电脑走出公司，走在街头，风吹在脸上，表情轻松释然，希望感"),
]

for filename, prompt in prompts:
    generate_image(prompt, filename)

print("\n✅ 配图生成完成")
print(f"  路径：{BASE_DIR / f'{TOPIC}_v4热点版_插图'}")
