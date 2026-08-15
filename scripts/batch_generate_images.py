#!/usr/bin/env python3
"""批量生成11篇文章的配图"""
import sys
import os
import base64
import json
import urllib.request
from pathlib import Path
from PIL import Image
import time

# 配置
KEY = base64.b64decode(Path.home().joinpath('.hermes/.agnes_key_b64').read_text().strip()).decode()
BASE = "https://apihub.agnes-ai.cn/v1"
IMG_MODEL = "agnes-image-2.1-flash"

IMG_BASE = Path(r"E:/输出文章/图片")
OUTPUT_DIR = Path(r"C:/Users/P15/Desktop/浩说心语")
IMG_SIZE = "1024x1024"
OUTPUT_SIZE = (1080, 1080)
QUALITY = 95

# 禁文字提示
STRICT_BAN = """ 纯实景摄影，绝对禁止出现任何文字、字母、数字、水印、logo、图标、符号、汉字、英文、任何可读字符。画面中不能有任何招牌、标识、标签、文字图案。场景必须完全纯净，无任何人为标记。"""

# 主题映射
ARTICLES = [
    ("中年失业", "中年失业_插图"),
    ("负债逆袭", "负债逆袭_插图"),
    ("婚姻危机", "婚姻危机_插图"),
    ("子女焦虑", "子女焦虑_插图"),
    ("父母养老", "父母养老_插图"),
    ("职场内耗", "职场内耗_插图"),
    ("原生家庭", "原生家庭_插图"),
    ("健康危机", "健康危机_插图"),
    ("漂泊孤独", "漂泊孤独_插图"),
    ("转型失败", "转型失败_插图"),
    ("中年失业", "中年失业_插图_0822"),
]

# 每个主题的配图提示词
PROMPTS = {
    "中年失业": [
        "A middle-aged man standing alone on a city street at dusk, looking at his phone with a worried expression, urban loneliness, cinematic lighting, professional photography, no text",
        "An empty office chair in a dimly lit workspace, symbolizing unemployment and transition, dramatic shadows, documentary style, no text",
        "Sunrise over a city skyline, hopeful and inspiring, golden hour lighting, inspirational mood, no text",
    ],
    "负债逆袭": [
        "A person sitting on a bridge at night, city lights reflected in water below, contemplative mood, cinematic composition, no text",
        "Delivery scooter loaded with packages on a rainy street, determination and struggle, urban documentary style, no text",
        "Breaking through clouds with sunlight, metaphor for overcoming debt, inspirational landscape photography, no text",
    ],
    "婚姻危机": [
        "Two people sitting at opposite ends of a long dining table, distance and silence, muted colors, emotional photography, no text",
        "A couple's wedding photo on a wall, faded and dusty, memories vs reality, melancholic atmosphere, no text",
        "Two hands almost touching but not quite, hope and hesitation, intimate portrait photography, no text",
    ],
    "子女焦虑": [
        "A mother watching her child do homework late at night, exhaustion and worry, warm but tense lighting, documentary style, no text",
        "Empty school playground at dusk, memories of childhood, nostalgic and bittersweet, no text",
        "A child's drawing on the fridge, simple and heartfelt, hope for the future, warm domestic scene, no text",
    ],
    "父母养老": [
        "An elderly person sitting alone by a window, looking out, quiet contemplation, soft natural light, no text",
        "A train ticket and suitcase by the door, leaving home for work, bittersweet departure, no text",
        "Phone screen showing a video call with parents, connection across distance, warm glow, no text",
    ],
    "职场内耗": [
        "A person at their desk surrounded by empty chairs, isolation in workplace, fluorescent lighting, candid photography, no text",
        "Multiple phones on a desk all ringing, overwhelmed and stressed, chaotic composition, no text",
        "A person walking out of an office building into sunlight, relief and liberation, hopeful ending, no text",
    ],
    "原生家庭": [
        "A young adult packing boxes in a childhood bedroom, leaving home, bittersweet transition, soft daylight, no text",
        "Family photo on a wall with one face crossed out, complex relationships, muted tones, no text",
        "A person standing at a crossroads, choosing their own path, metaphorical and hopeful, no text",
    ],
    "健康危机": [
        "Medical scan images on a light box, uncertainty and fear, clinical atmosphere, documentary style, no text",
        "A person holding their chest in pain, emergency room lighting, tense and urgent, no text",
        "Sunrise through hospital window, hope after diagnosis, inspirational and healing, no text",
    ],
    "漂泊孤独": [
        "A small rented room with bare walls and a single bed, urban loneliness, minimalist composition, no text",
        "Moving boxes stacked in a corner, always relocating, transience and instability, no text",
        "City skyline from a rooftop at night, thousands of lights but none yours, lonely but beautiful, no text",
    ],
    "转型失败": [
        "Closed storefront with 'For Lease' sign, business failure, grey overcast day, documentary photography, no text",
        "Stacks of unsold inventory in a garage, regret and lost investment, cluttered composition, no text",
        "A person riding a bicycle at dawn, starting over, resilient and determined, hopeful ending, no text",
    ],
}

def gen_image(prompt, out_path):
    """生成单张图片"""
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
    print("批量生成配图（11篇文章 × 3张 = 33张）")
    print("=" * 60)
    
    total = 0
    success = 0
    
    for article_name, img_folder in ARTICLES:
        img_dir = IMG_BASE / img_folder
        img_dir.mkdir(parents=True, exist_ok=True)
        
        print(f"\n📷 {article_name}...")
        
        prompts = PROMPTS.get(article_name, PROMPTS["中年失业"])
        for i, prompt in enumerate(prompts, 1):
            fname = f"插图{i}_{['开头','中间','结尾'][i-1]}.jpg"
            fpath = img_dir / fname
            
            if fpath.exists() and fpath.stat().st_size > 10000:
                print(f"    ✅ 第{i}张已存在: {fname}")
                success += 1
            else:
                print(f"    📷 生成第{i}张...")
                if gen_image(prompt, str(fpath)):
                    # 缩放并压缩
                    try:
                        img = Image.open(fpath).convert('RGB').resize(OUTPUT_SIZE, Image.LANCZOS)
                        img.save(fpath, 'JPEG', quality=QUALITY)
                        print(f"      ✅ {fname} ({fpath.stat().st_size} bytes)")
                        success += 1
                    except Exception as e:
                        print(f"      ❌ 处理失败: {e}")
                else:
                    # 重试一次
                    print(f"    🔄 重试...")
                    time.sleep(1)
                    if gen_image(prompt, str(fpath)):
                        try:
                            img = Image.open(fpath).convert('RGB').resize(OUTPUT_SIZE, Image.LANCZOS)
                            img.save(fpath, 'JPEG', quality=QUALITY)
                            print(f"      ✅ {fname} (重试成功)")
                            success += 1
                        except:
                            pass
            total += 1
            time.sleep(0.5)  # 避免请求过快
    
    print(f"\n{'=' * 60}")
    print(f"✅ 配图生成完成: {success}/{total}")
    print(f"{'=' * 60}")
    
    return success == total

if __name__ == "__main__":
    main()
