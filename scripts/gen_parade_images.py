#!/usr/bin/env python3
"""生成父母养老主题配图"""
import os
import requests
from pathlib import Path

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
IMG_DIR = Path(r"E:/输出文章/图片/父母养老_插图")
IMG_DIR.mkdir(parents=True, exist_ok=True)

PROMPTS = [
    ("插图1_开头.jpg", "Chinese man in hospital corridor looking at phone with worried expression, fluorescent lighting, realistic photography style, 1080x1080"),
    ("插图2_中间.jpg", "Son holding father's hand in hospital room, caring moment, warm lighting, realistic photography style, 1080x1080"),
    ("插图3_结尾.jpg", "Chinese man on train looking out window, thinking about family, realistic photography style, 1080x1080"),
]

def gen_one(prompt, filename):
    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    payload = {"model": "stable-diffusion-xl-1024-v1-0", "prompt": prompt + ", STRICT_BAN text watermarks logos", "size": "1080x1080", "n": 1}
    try:
        resp = requests.post(API_URL, headers=headers, json=payload, timeout=120)
        if resp.status_code == 200:
            data = resp.json()
            img_url = data["data"][0]["url"]
            img_data = requests.get(img_url, timeout=60).content
            path = IMG_DIR / filename
            path.write_bytes(img_data)
            print(f"  ✓ {filename} ({len(img_data)} bytes)")
            return str(path)
        else:
            print(f"  ✗ {filename}: HTTP {resp.status_code}")
            return None
    except Exception as e:
        print(f"  ✗ {filename}: {e}")
        return None

print("🎨 生成配图...")
paths = []
for filename, prompt in PROMPTS:
    p = gen_one(prompt, filename)
    if p:
        paths.append(p)

print(f"\n✅ 完成：{len(paths)}/3 张")
print(f"目录：{IMG_DIR}")
for p in paths:
    print(f"  - {Path(p).name}")
