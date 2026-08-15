#!/usr/bin/env python3
"""重新生成所有v4热点版配图 - 摄影级风格"""
import sys
import json
from pathlib import Path
import urllib.request
import base64
from PIL import Image
import time

# 配置
KEY = base64.b64decode(Path.home().joinpath('.hermes/.agnes_key_b64').read_text().strip()).decode()
BASE = "https://apihub.agnes-ai.cn/v1"
IMG_MODEL = "agnes-image-2.1-flash"
IMG_SIZE = "1024x1024"
OUTPUT_SIZE = (1080, 1080)
QUALITY = 95

IMG_BASE = Path(r"E:/输出文章/图片")

# 摄影级风格前缀
PHOTO_STYLE = " 纪实摄影风格，自然光户外人像，浅景深虚化背景，大光圈f/2.8，真实质感，生活照抓拍，温暖色调，自然肤色，无棚拍感，无AI塑料感，电影级调色"
STRICT_BAN = " 纯实景摄影，绝对禁止出现任何文字、字母、数字、水印、logo、图标、符号、汉字、英文、任何可读字符。画面中不能有任何招牌、标识、标签、文字图案。场景必须完全纯净，无任何人为标记。"

ARTICLES = [
    ("中年失业", "中年失业_v4热点版"),
    ("负债逆袭", "负债逆袭_v4热点版"),
    ("婚姻危机", "婚姻危机_v4热点版"),
    ("子女焦虑", "子女焦虑_v4热点版"),
    ("父母养老", "父母养老_v4热点版"),
    ("职场内耗", "职场内耗_v4热点版"),
    ("原生家庭", "原生家庭_v4热点版"),
    ("健康危机", "健康危机_v4热点版"),
    ("漂泊孤独", "漂泊孤独_v4热点版"),
    ("转型失败", "转型失败_v4热点版"),
]

PROMPTS = {
    "中年失业": [
        f"Middle-aged man in delivery uniform sitting on motorcycle at dusk, tired expression, urban street background, city lights bokeh{PHOTO_STYLE}{STRICT_BAN}",
        f"Resumes scattered on kitchen table, coffee cup, morning light through window, empty chair, sense of loss{PHOTO_STYLE}{STRICT_BAN}",
        f"Man looking at phone screen with blank expression, dim room lighting, late night, urban apartment interior{PHOTO_STYLE}{STRICT_BAN}",
    ],
    "负债逆袭": [
        f"Piles of debt collection letters on table, hands holding pen, determination in posture, morning light{PHOTO_STYLE}{STRICT_BAN}",
        f"Woman typing on laptop at night, multiple screens with code, coffee cups, focused expression{PHOTO_STYLE}{STRICT_BAN}",
        f"Person standing on balcony at sunrise, arms slightly open, hopeful silhouette against golden sky{PHOTO_STYLE}{STRICT_BAN}",
    ],
    "婚姻危机": [
        f"Two pillows on separate sides of large bed, empty space in middle, soft morning light, cold atmosphere{PHOTO_STYLE}{STRICT_BAN}",
        f"Couple sitting at opposite ends of dining table, dinner between them untouched, muted colors{PHOTO_STYLE}{STRICT_BAN}",
        f"Woman looking at wedding photo album alone, soft lamp light, bittersweet expression, blurred background{PHOTO_STYLE}{STRICT_BAN}",
    ],
    "子女焦虑": [
        f"Child's empty desk with scattered textbooks, parent's hand touching report card, warm but tense atmosphere{PHOTO_STYLE}{STRICT_BAN}",
        f"Parent and child sitting apart on sofa, each looking at phone, physical distance emphasized{PHOTO_STYLE}{STRICT_BAN}",
        f"Mother looking at sleeping child's face, soft moonlight, gentle smile mixed with worry{PHOTO_STYLE}{STRICT_BAN}",
    ],
    "父母养老": [
        f"Person at hospital bedside, holding parent's hand, fluorescent lighting, tired but caring expression{PHOTO_STYLE}{STRICT_BAN}",
        f"Train ticket and suitcase by door, calendar with marked dates, sense of urgency and guilt{PHOTO_STYLE}{STRICT_BAN}",
        f"Adult child calling parent on phone while working, split screen composition, dual responsibility{PHOTO_STYLE}{STRICT_BAN}",
    ],
    "职场内耗": [
        f"Person at office desk with head in hands, multiple monitors showing unread emails, harsh fluorescent light{PHOTO_STYLE}{STRICT_BAN}",
        f"Calendar covered in red marks, coffee cups piling up, person staring at ceiling at 3am{PHOTO_STYLE}{STRICT_BAN}",
        f"Smiling face in mirror while eyes show exhaustion, dual reality of workplace mask{PHOTO_STYLE}{STRICT_BAN}",
    ],
    "原生家庭": [
        f"Phone screen showing family group chat, hand hovering over keyboard, conflicted expression in reflection{PHOTO_STYLE}{STRICT_BAN}",
        f"Two chairs at table, one occupied by adult child, empty chair for parent, tension in posture{PHOTO_STYLE}{STRICT_BAN}",
        f"Person walking away from family home, suitcase in hand, sunset behind, bittersweet departure{PHOTO_STYLE}{STRICT_BAN}",
    ],
    "健康危机": [
        f"Medical report on desk with highlighted abnormal results, glasses beside it, evening lamp light{PHOTO_STYLE}{STRICT_BAN}",
        f"Person looking at medical scan images on light box, concerned expression, clinical blue lighting{PHOTO_STYLE}{STRICT_BAN}",
        f"Hospital window view at dawn, IV drip stand in foreground, hope emerging after fear{PHOTO_STYLE}{STRICT_BAN}",
    ],
    "漂泊孤独": [
        f"Small rented room with bare walls, single bed, moving boxes in corner, city view through window{PHOTO_STYLE}{STRICT_BAN}",
        f"Person eating instant noodles alone at small desk, city lights visible through foggy window{PHOTO_STYLE}{STRICT_BAN}",
        f"Suitcase by door, key on table, final packing before another move, twilight through window{PHOTO_STYLE}{STRICT_BAN}",
    ],
    "转型失败": [
        f"Closed storefront with 'For Lease' sign, rainy day, puddles reflecting neon signs{PHOTO_STYLE}{STRICT_BAN}",
        f"Entrepreneur looking at empty shop, shelves bare, final sweep of broom, grey overcast light{PHOTO_STYLE}{STRICT_BAN}",
        f"Person on bicycle at dawn, starting fresh, determined expression, golden hour backlighting{PHOTO_STYLE}{STRICT_BAN}",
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
    print("重新生成v4热点版配图（摄影级风格）")
    print("=" * 60)
    
    total = 0
    for article_name, folder_name in ARTICLES:
        img_dir = IMG_BASE / f"{folder_name}_插图"
        img_dir.mkdir(parents=True, exist_ok=True)
        
        print(f"\n📷 {article_name}...")
        
        prompts = PROMPTS.get(article_name, PROMPTS["中年失业"])
        for i, prompt in enumerate(prompts, 1):
            fname = f"插图{i}_{'开头' if i==1 else '中间' if i==2 else '结尾'}.jpg"
            fpath = img_dir / fname
            
            print(f"    📷 生成第{i}张...")
            if gen_image(prompt, str(fpath)):
                try:
                    img = Image.open(fpath).convert('RGB').resize(OUTPUT_SIZE, Image.LANCZOS)
                    img.save(fpath, 'JPEG', quality=QUALITY)
                    print(f"      ✅ {fname}")
                    total += 1
                except Exception as e:
                    print(f"      ❌ 处理失败: {e}")
            time.sleep(0.5)
    
    print(f"\n{'=' * 60}")
    print(f"✅ 配图重新生成完成: {total}/30")
    print(f"{'=' * 60}")

if __name__ == "__main__":
    main()
