#!/usr/bin/env python3
"""Generate Fuyuntang v2 logos based on reference image style."""
import json, requests, os, sys, time

# Read Agnes key
with open('C:/Users/P15/AppData/Local/hermes/agnes.env') as f:
    KEY = f.read().strip()

API_URL = "https://api.agnesai.com/v1/images/generations"

prompts = [
    # A - 最接近参考图：金色线稿+暗底+打坐+回纹边框
    """Luxury brand logo design for "福运堂", gold art line on black background, vector style.
Central element: a meditating sage in lotus pose with mudra gesture, fine gold lines.
Border: intricate traditional Chinese meander pattern double circular frame.
Typography: "福运堂" in elegant gold Chinese calligraphy at bottom.
Symmetrical, zen atmosphere, clean, premium, high-end consulting brand identity.""",

    # B - 八卦+打坐融合
    """Professional logo for "福运堂", gold foil on dark navy background.
Center: Bagua octagram overlapping with meditating figure silhouette.
Frame: traditional Chinese cloud pattern circular border.
Text: "福运堂" in gold seal script below emblem.
Refined, elegant, Chinese metaphysical consulting brand.""",

    # C - 福字化人形
    """Modern minimalist logo for "福运堂", gold lines on black background.
Central motif: Chinese character "福" transformed into meditating human figure.
Frame: clean circle with subtle Greek key pattern.
Text: "福运堂" in gold serif Chinese font at bottom.
Two small gold seal dots flanking text.
Sophisticated, understated luxury.""",

    # D - 传统文人打坐
    """Classical Chinese logo for "福运堂", gold embossed on dark background.
Main: Chinese scholar in hanfu robe seated in meditation holding ruyi scepter.
Border: double circle with cloud-meander pattern.
Text: "福运堂" in kaishu calligraphy gold.
Subtle bat and endless knot motifs in border.
Authoritative, culturally authentic.""",

    # E - 罗盘+打坐融合
    """Fusion brand logo for "福运堂", gold tones on charcoal background.
Center: meditating figure inside luopan compass ring halo.
Compass shows simplified directional markers.
Border: traditional thunder pattern outer ring.
Text: "福运堂" in bold gold below circle.
Two gold seal stamps: "福" "运" on sides.
Mystical, professional, unique."""
]

headers = {
    "Authorization": f"Bearer {KEY}",
    "Content-Type": "application/json"
}

outdir = "C:/Users/P15/AppData/Local/hermes/profiles/mingli/cache/images"
os.makedirs(outdir, exist_ok=True)

for i, prompt in enumerate(prompts):
    letter = chr(65 + i)
    outpath = f"{outdir}/fuyuntang_v2_{letter}.png"
    
    print(f"\n=== 方案{letter} ===")
    
    payload = {
        "model": "agnes-v1",
        "prompt": prompt,
        "n": 1,
        "size": "1024x1024",
        "response_format": "url"
    }
    
    try:
        r = requests.post(API_URL, headers=headers, json=payload, timeout=60)
        data = r.json()
        
        if "data" in data and len(data["data"]) > 0:
            img_url = data["data"][0]["url"]
            img_r = requests.get(img_url, timeout=60)
            with open(outpath, "wb") as f:
                f.write(img_r.content)
            kb = len(img_r.content) // 1024
            print(f"  ✅ {kb}KB -> {outpath}")
        else:
            print(f"  ❌ API error: {data}")
    except Exception as e:
        print(f"  ❌ Exception: {e}")
    
    time.sleep(2)  # rate limiting

print("\n✅ 全部生成完成")
