#!/usr/bin/env python3
"""重新生成损坏的图片"""
import urllib.request
import base64
import json
from pathlib import Path
from PIL import Image
import time

KEY = base64.b64decode(Path.home().joinpath('.hermes/.agnes_key_b64').read_text().strip()).decode()
BASE = "https://apihub.agnes-ai.cn/v1"
IMG_MODEL = "agnes-image-2.1-flash"

IMG_BASE = Path(r"E:/输出文章/图片")
IMG_SIZE = "1024x1024"
OUTPUT_SIZE = (1080, 1080)
QUALITY = 95

STRICT_BAN = """ 纯实景摄影，绝对禁止出现任何文字、字母、数字、水印、logo、图标、符号、汉字、英文、任何可读字符。画面中不能有任何招牌、标识、标签、文字图案。场景必须完全纯净，无任何人为标记。"""

ARTICLES = [
    ("原生家庭", "原生家庭_v4热点版"),
    ("健康危机", "健康危机_v4热点版"),
    ("漂泊孤独", "漂泊孤独_v4热点版"),
    ("转型失败", "转型失败_v4热点版"),
]

PROMPTS = {
    "原生家庭": [
        "A young adult packing boxes in a childhood bedroom, leaving home, bittersweet transition, soft daylight, no text",
        "Family photo on a wall with one face crossed out, complex relationships, muted tones, no text",
        "A person standing at a crossroads, choosing their own path, metaphorical and hopeful, no text",
    ],
    "健康危机": [
        "Medical scan images on a light box, uncertainty and fear, clinical atmosphere, no text",
        "A person holding their chest in pain, emergency room lighting, tense and urgent, no text",
        "Sunrise through hospital window, hope after diagnosis, inspirational and healing, no text",
    ],
    "漂泊孤独": [
        "A small rented room with bare walls and a single bed, urban loneliness, minimalist composition, no text",
        "Moving boxes stacked in a corner, always relocating, transience and instability, no text",
        "City skyline from a rooftop at night, thousands of lights but none yours, lonely but beautiful, no text",
    ],
    "转型失败": [
        "Closed storefront with 'For Lease' sign, business failure, grey overcast day, no text",
        "Stacks of unsold inventory in a garage, regret and lost investment, cluttered composition, no text",
        "A person riding a bicycle at dawn, starting over, resilient and determined, hopeful ending, no text",
    ],
}

def gen_image(prompt, out_path):
    full_prompt = prompt + STRICT_BAN
    payload = {"model": IMG_MODEL, "prompt": full_prompt, "n": 1, "size": IMG_SIZE}
    
    req = urllib.request.Request(
        f"{BASE}/images/generations",
        data=json.dumps(payload).encode('utf-8'),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {KEY}"},
        method="POST",
    )
    
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            data = json.loads(resp.read().decode('utf-8'))
        url = data['data'][0]['url']
        urllib.request.urlretrieve(url, out_path)
        return True
    except Exception as e:
        print(f"    ❌ 生成失败: {e}")
        return False

def main():
    print("=" * 60)
    print("重新生成损坏的图片")
    print("=" * 60)
    
    for article_name, folder_name in ARTICLES:
        img_dir = IMG_BASE / f"{folder_name}_插图"
        img_dir.mkdir(parents=True, exist_ok=True)
        
        print(f"\n📷 {article_name}...")
        
        prompts = PROMPTS.get(article_name, PROMPTS["原生家庭"])
        for i, prompt in enumerate(prompts, 1):
            fname = f"插图{i}_{'开头' if i==1 else '中间' if i==2 else '结尾'}.jpg"
            fpath = img_dir / fname
            
            print(f"    📷 生成第{i}张...")
            if gen_image(prompt, str(fpath)):
                try:
                    img = Image.open(fpath).convert('RGB').resize(OUTPUT_SIZE, Image.LANCZOS)
                    img.save(fpath, 'JPEG', quality=QUALITY)
                    print(f"      ✅ {fname}")
                except Exception as e:
                    print(f"      ❌ 处理失败: {e}")
            time.sleep(0.5)
    
    print(f"\n{'=' * 60}")
    print("✅ 图片重新生成完成")
    print(f"{'=' * 60}")

if __name__ == "__main__":
    main()
