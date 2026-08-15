#!/usr/bin/env python3
"""Refined Fuyuntang logos using Doubao Seedream 5.0 Pro - 2nd iteration."""
import json, requests, os, time, base64

with open('C:/Users/P15/AppData/Local/hermes/doubao.env') as f:
    for line in f:
        line = line.strip()
        if line.startswith('DOUBAO_API_KEY='):
            KEY = line.split('=', 1)[1].strip('"').strip("'")

API_URL = "https://ark.cn-beijing.volces.com/api/v3/images/generations"
MODEL = "doubao-seedream-5-0-pro-260628"
outdir = "C:/Users/P15/AppData/Local/hermes/profiles/mingli/cache/images"
os.makedirs(outdir, exist_ok=True)
headers = {"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"}

# 第二轮优化：在方案A基础上精修，尝试不同风格变体
prompts = [
    # A2 - 方案A精修版：更精致的金色线条，更丰富的边框细节
    """Premium brand logo for "福运堂". Ultra-detailed gold line art on pure black background, vector illustration.
Central: a serene meditating sage seated in full lotus position, hands forming dhyana mudra, intricate gold线条勾勒.
Border: elaborate traditional Chinese meander pattern (回纹), double concentric circles, with small auspicious cloud motifs at four cardinal points.
Typography: "福运堂" in classical gold Chinese calligraphy, elegantly positioned at bottom center of the circular emblem.
The gold lines are thin, precise, and luminous. Symmetrical composition. Zen atmosphere. High-end luxury consulting brand identity. No background other than black. 8K quality vector style.""",

    # A3 - 更接近参考图的版本：金色轮廓光效
    """Luxury brand emblem for "福运堂". Gold foil texture on deep obsidian black background.
Central icon: A meditating figure in lotus pose, rendered with luminous gold contour lines, hands in meditation mudra.
Surrounding frame: Exquisite traditional Chinese fretwork border (回纹) in gold, outer ring with small auspicious bird motifs.
Typography: "福运堂" in elegant gold Chinese characters, harmonious seal-script style, centered below.
The gold has a subtle metallic sheen. The composition is perfectly circular and symmetrical. Mystical, premium, timeless. Vector precision.""",

    # B2 - 方案B精修：福字化人形 + 更精致
    """Sophisticated logo for "福运堂". Fine gold on black, premium vector art.
Central: The Chinese character "福" artistically transformed into a meditating human silhouette, seamless integration.
Circular frame: Traditional Chinese thunder pattern (雷纹) border in delicate gold lines.
Typography: "福运堂" in refined kaishu calligraphy, gold, at bottom. Two small square seal stamps "福" and "运" flanking the text.
Clean, modern yet traditional. High-end Chinese metaphysics consulting brand. No background other than black.""",

    # C2 - 方案C精修：传统学者坐像
    """Classical elegant logo for "福运堂". Gold relief effect on dark background.
Main: A Chinese sage in flowing hanfu robe seated in meditation on a lotus throne, holding a ruyi scepter, detailed gold line work.
Border: Double circle with auspicious cloud and dragon meander patterns inspired by Warring States bronze mirrors.
Typography: "福运堂" in authoritative gold kaishu calligraphy, centered below with traditional seal mark.
Rich cultural heritage, authoritative, spiritually profound. Premium gold foil aesthetic."""
]

for i, prompt in enumerate(prompts):
    suffix = ["A2", "A3", "B2", "C2"][i]
    outpath = f"{outdir}/logo_doubao_{suffix}.png"
    print(f"\n=== 方案{suffix} ===", flush=True)
    
    for attempt in range(3):
        try:
            r = requests.post(API_URL, headers=headers, json={
                "model": MODEL,
                "prompt": prompt,
                "n": 1,
                "size": "1024x1024"
            }, timeout=180)
            data = r.json()
            
            if "data" in data and len(data["data"]) > 0:
                img_url = data["data"][0].get("url") or ""
                b64_data = data["data"][0].get("b64_json") or ""
                
                if img_url:
                    img_r = requests.get(img_url, timeout=60)
                    with open(outpath, "wb") as f:
                        f.write(img_r.content)
                    kb = len(img_r.content) // 1024
                    print(f"  ✅ {kb}KB -> {outpath}")
                    break
                elif b64_data:
                    img_bin = base64.b64decode(b64_data)
                    with open(outpath, "wb") as f:
                        f.write(img_bin)
                    kb = len(img_bin) // 1024
                    print(f"  ✅ {kb}KB -> {outpath} (b64)")
                    break
                else:
                    print(f"  ⚠️ No image data, retry {attempt+1}: {data}")
            else:
                print(f"  ⚠️ API error (retry {attempt+1}): {json.dumps(data, ensure_ascii=False)[:300]}")
        except Exception as e:
            print(f"  ⚠️ Exception (retry {attempt+1}): {e}")
        time.sleep(5)
    else:
        print(f"  ❌ All retries failed for方案{suffix}")
    
    time.sleep(3)

print("\n✅ 全部完成")
