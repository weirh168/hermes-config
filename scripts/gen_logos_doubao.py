#!/usr/bin/env python3
"""Generate Fuyuntang v2 logos using Doubao Seedream 5.0 Pro."""
import json, requests, os, sys, time

with open('C:/Users/P15/AppData/Local/hermes/doubao.env') as f:
    for line in f:
        line = line.strip()
        if line.startswith('DOUBAO_API_KEY='):
            KEY = line.split('=', 1)[1].strip('"').strip("'")

API_URL = "https://ark.cn-beijing.volces.com/api/v3/images/generations"
MODEL = "doubao-seedream-5-0-pro-260628"

prompts = [
    # A - 参考图风格：金色线稿+暗底+打坐+回纹边框
    """Luxury brand logo for "福运堂". Gold line art on deep black background, vector illustration style. 
Central: meditating sage in lotus pose with mudra hand gesture, fine gold delicate lines.
Border: intricate traditional Chinese meander pattern (回纹) double circular frame with decorative bird motifs at cardinal points.
Typography: "福运堂" in elegant gold Chinese calligraphy at bottom center.
Symmetrical, zen atmosphere, clean premium lines. High-end consulting brand identity. No background other than black.""",

    # B - 打坐+福字融合
    """Minimalist logo for "福运堂". Gold on black, vector style.
Central motif: stylized Chinese character "福" blending into a meditating human silhouette.
Frame: clean circle with subtle traditional key pattern (回纹).
Typography: "福运堂" in gold serif Chinese font at bottom. Two small gold seal dots flanking text.
Sophisticated, understated luxury. Chinese metaphysics brand.""",

    # C - 传统中式+祥云纹
    """Classical Chinese logo for "福运堂". Gold embossed effect on dark background.
Main: Chinese scholar in traditional hanfu seated in meditation, holding ruyi scepter.
Border: double circle with cloud meander pattern (祥云纹) inspired by Tang dynasty bronze mirrors.
Typography: "福运堂" in gold kaishu calligraphy below. Auspicious motifs subtly woven into border.
Authoritative, culturally authentic, premium.""",

    # D - 罗盘+打坐融合
    """Fusion brand logo for "福运堂". Gold metallic tones on charcoal background.
Center: meditating figure at the center of a luopan compass, compass rings forming a halo.
Compass shows simplified directional markers in gold.
Border: thunder pattern (雷纹) outer ring.
Typography: "福运堂" in bold gold below circle. Two small gold seal stamps "福" "运" on sides.
Mystical, professional, unique."""
]

outdir = "C:/Users/P15/AppData/Local/hermes/profiles/mingli/cache/images"
os.makedirs(outdir, exist_ok=True)
headers = {"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"}

for i, prompt in enumerate(prompts):
    letter = chr(65 + i)
    outpath = f"{outdir}/logo_doubao_{letter}.png"
    print(f"\n=== 方案{letter} ===")
    
    try:
        r = requests.post(API_URL, headers=headers, json={
            "model": MODEL,
            "prompt": prompt,
            "n": 1,
            "size": "1024x1024"
        }, timeout=120)
        data = r.json()
        
        if "data" in data and len(data["data"]) > 0:
            # Try url first, then b64_json
            img_url = data["data"][0].get("url") or ""
            b64 = data["data"][0].get("b64_json") or ""
            
            if img_url:
                img_r = requests.get(img_url, timeout=60)
                with open(outpath, "wb") as f:
                    f.write(img_r.content)
                kb = len(img_r.content) // 1024
                print(f"  ✅ {kb}KB -> {outpath}  (URL)")
            elif b64:
                import base64
                img_data = base64.b64decode(b64)
                with open(outpath, "wb") as f:
                    f.write(img_data)
                kb = len(img_data) // 1024
                print(f"  ✅ {kb}KB -> {outpath}  (b64)")
            else:
                print(f"  ❌ No image data: {data}")
        else:
            print(f"  ❌ API error: {json.dumps(data, ensure_ascii=False)[:500]}")
    except Exception as e:
        print(f"  ❌ Exception: {e}")
    
    time.sleep(2)

print("\n✅ 全部完成")
