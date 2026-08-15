#!/usr/bin/env python3
"""Generate 3 images per article for 头条 articles using Agnes API."""
import os
import sys
import json
import requests
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

# Config
BASE_DIR = Path(r"E:/输出文章/图片")
DESKTOP_DIR = Path(r"C:/Users/P15/Desktop/浩说心语")

# Load API key
def get_api_key():
    key = os.environ.get("AGNES_API_KEY", "")
    if not key:
        env_file = os.path.expanduser("~/.hermes/agnes.env")
        if os.path.exists(env_file):
            with open(env_file) as f:
                for line in f:
                    if "AGNES_API_KEY" in line and "=" in line:
                        parts = line.split("=", 1)
                        if len(parts) > 1:
                            key = parts[1].strip().strip('"').strip("'")
    return key

API_KEY = get_api_key()
API_URL = "https://apihub.agnes-ai.cn/v1/images/generations"

# Article configurations: (md_file, theme_name, date, title)
ARTICLES = [
    ("头条_中年失业_0812_v3.md", "中年失业", "0812", "35岁失业外卖"),
    ("头条_负债逆袭_0813_v3.md", "负债逆袭", "0813", "负债456万写作"),
    ("头条_婚姻危机_0814_v3.md", "婚姻危机", "0814", "结婚33年冷战"),
    ("头条_子女焦虑_0815_v3.md", "子女焦虑", "0815", "陪读20年成绩差"),
    ("头条_父母养老_0816_v3.md", "父母养老", "0816", "父亲住院异地"),
    ("头条_职场内耗_0817_v3.md", "职场内耗", "0817", "29岁老好人"),
    ("头条_原生家庭_0818_v3.md", "原生家庭", "0818", "27岁提款机"),
    ("头条_健康危机_0819_v3.md", "健康危机", "0819", "体检结节不敢手术"),
    ("头条_漂泊孤独_0820_v3.md", "漂泊孤独", "0820", "北漂28年搬家"),
    ("头条_转型失败_0821_v3.md", "转型失败", "0821", "创业亏170万"),
    ("头条_中年失业_0822_v3.md", "中年失业", "0822", "35岁失业再版"),
]

# Image prompts for each article (3 images: opening, middle, ending)
IMAGE_PROMPTS = {
    "中年失业": {
        "opening": "A lonely middle-aged Chinese man sitting on bed in small rented room at night, looking at phone with anxious expression, dim lighting, urban poverty atmosphere, realistic photography style, 1080x1080",
        "middle": "Middle-aged man delivering food on bike in rainy night, tired expression, urban alleyway background, realistic photography style, 1080x1080",
        "ending": "Middle-aged Chinese man writing on laptop at desk, hopeful expression, warm lamp light, small apartment room, realistic photography style, 1080x1080"
    },
    "负债逆袭": {
        "opening": "Middle-aged Chinese man standing on bridge railing at night, city lights below, desperate atmosphere, realistic photography style, 1080x1080",
        "middle": "Chinese man working at small desk with bills and papers everywhere, stressed expression, messy apartment, realistic photography style, 1080x1080",
        "ending": "Middle-aged Chinese man typing on laptop with hopeful smile, morning light through window, small but tidy room, realistic photography style, 1080x1080"
    },
    "婚姻危机": {
        "opening": "Chinese couple sleeping in separate beds in same room, emotional distance, cold lighting, realistic photography style, 1080x1080",
        "middle": "Middle-aged Chinese woman sitting alone on sofa, looking at phone, lonely expression, dim living room, realistic photography style, 1080x1080",
        "ending": "Chinese couple sitting together on sofa talking, warm lighting, hopeful atmosphere, small apartment, realistic photography style, 1080x1080"
    },
    "子女焦虑": {
        "opening": "Chinese mother sitting at kitchen table late at night, worry on face, housework around her, tired expression, realistic photography style, 1080x1080",
        "middle": "Mother and teenage son studying at desk, tension visible, homework papers scattered, realistic photography style, 1080x1080",
        "ending": "Chinese mother and child walking in park together, relaxed atmosphere, sunset lighting, realistic photography style, 1080x1080"
    },
    "父母养老": {
        "opening": "Chinese man in hospital corridor looking at phone, worried expression, fluorescent lighting, realistic photography style, 1080x1080",
        "middle": "Delivery driver taking break on stoop, looking at family photo on phone, tired but determined, realistic photography style, 1080x1080",
        "ending": "Chinese man visiting elderly father in hospital room, holding father's hand, caring moment, realistic photography style, 1080x1080"
    },
    "职场内耗": {
        "opening": "Young Chinese woman at office desk, surrounded by papers, overwhelmed expression, fluorescent office lighting, realistic photography style, 1080x1080",
        "middle": "Chinese office worker sitting alone in meeting room after colleagues left, tired expression, realistic photography style, 1080x1080",
        "ending": "Chinese woman standing at office window looking out, confident smile, sunset view, realistic photography style, 1080x1080"
    },
    "原生家庭": {
        "opening": "Young Chinese man packing bags in small room, torn expression, suitcase open, realistic photography style, 1080x1080",
        "middle": "Father and son sitting at dinner table, silence between them, tense atmosphere, realistic photography style, 1080x1080",
        "ending": "Young Chinese man sitting alone on balcony at sunset, peaceful expression, city skyline, realistic photography style, 1080x1080"
    },
    "健康危机": {
        "opening": "Middle-aged Chinese man holding medical report, worried expression, hospital waiting room background, realistic photography style, 1080x1080",
        "middle": "Man looking at microscope slides and medical equipment, serious expression, hospital corridor, realistic photography style, 1080x1080",
        "ending": "Chinese man jogging in park at sunrise, healthy and energetic, trees and path, realistic photography style, 1080x1080"
    },
    "漂泊孤独": {
        "opening": "Young Chinese man with suitcase walking through rain in city street, lonely atmosphere, realistic photography style, 1080x1080",
        "middle": "Man unpacking boxes in empty rental room, tired expression, cardboard boxes everywhere, realistic photography style, 1080x1080",
        "ending": "Chinese man making tea in small kitchen of rented apartment, warm lighting, cozy atmosphere, realistic photography style, 1080x1080"
    },
    "转型失败": {
        "opening": "Chinese entrepreneur looking at empty office space, disappointed expression, realistic photography style, 1080x1080",
        "middle": "Man counting money on kitchen table, piles of bills, stressed expression, realistic photography style, 1080x1080",
        "ending": "Chinese man teaching or mentoring others in small studio, confident and purposeful, realistic photography style, 1080x1080"
    },
}

def generate_image(prompt, output_path):
    """Generate single image via Agnes API with retries."""
    for attempt in range(3):
        try:
            resp = requests.post(
                API_URL,
                headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
                json={"model": "agnes-image-2.1-flash", "prompt": prompt, "n": 1, "size": "1024x1024"},
                timeout=120,
            )
            if resp.status_code != 200:
                return {"success": False, "error": f"API error {resp.status_code}: {resp.text[:200]}"}
            
            imgs = resp.json().get("data", [])
            if not imgs or not imgs[0].get("url"):
                return {"success": False, "error": "No image in response"}
            
            img_url = imgs[0]["url"]
            img_data = requests.get(img_url, timeout=120).content
            with open(output_path, "wb") as f:
                f.write(img_data)
            return {"success": True, "path": str(output_path), "size": len(img_data)}
        except Exception as e:
            if attempt < 2:
                print(f"    Retry {attempt+1}/3 for {output_path.name}: {e}")
                import time
                time.sleep(3)
    return {"success": False, "error": f"Failed after 3 retries"}

def process_article(md_file, theme, date, title):
    """Process one article: generate 3 images and save to theme folder."""
    theme_dir = BASE_DIR / f"{theme}_插图"
    theme_dir.mkdir(parents=True, exist_ok=True)
    
    results = {}
    for img_type, prompt in IMAGE_PROMPTS[theme].items():
        if img_type == "opening":
            filename = "插图1_开头.jpg"
        elif img_type == "middle":
            filename = "插图2_中间.jpg"
        else:
            filename = "插图3_结尾.jpg"
        
        output_path = theme_dir / filename
        result = generate_image(prompt, output_path)
        results[img_type] = result
        status = "OK" if result["success"] else f"FAIL: {result.get('error', '')}"
        print(f"  [{theme}] {filename}: {status}")
    
    return {
        "theme": theme,
        "date": date,
        "md_file": md_file,
        "images": {k: v["path"] for k, v in results.items() if v["success"]},
        "failed": [k for k, v in results.items() if not v["success"]]
    }

def main():
    print(f"API Key loaded: {bool(API_KEY)}")
    print(f"Base dir: {BASE_DIR}")
    print(f"Desktop dir: {DESKTOP_DIR}")
    print(f"Articles to process: {len(ARTICLES)}")
    print()
    
    all_results = []
    for md_file, theme, date, title in ARTICLES:
        print(f"Processing: {md_file}")
        result = process_article(md_file, theme, date, title)
        all_results.append(result)
    
    print()
    print("=== Summary ===")
    success_count = sum(1 for r in all_results if not r["failed"])
    print(f"Articles completed: {success_count}/{len(all_results)}")
    
    # List generated images
    print("\nGenerated images:")
    for theme_dir in sorted(BASE_DIR.glob("*_插图")):
        imgs = list(theme_dir.glob("*.jpg"))
        print(f"  {theme_dir.name}: {len(imgs)} images")
    
    return all_results

if __name__ == "__main__":
    results = main()
    system.exit(0 if all(not r["failed"] for r in results) else 1)
