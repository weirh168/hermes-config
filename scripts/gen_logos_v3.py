#!/usr/bin/env python3
"""Fuyuntang logos v3 - matching new reference: Greek key border, bird motifs, minimalist zen."""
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

prompts = [
    # V3-A : 完全复刻参考图风格 + 福运堂文字
    """Elegant minimalist brand logo. Gold line art on solid black background.
Central: A serene meditating figure in lotus pose, bald head, eyes closed, hands in dhyana mudra on lap, simplified clean facial features, rendered in fine gold lines.
Border: Double concentric circles. Inner circle has intricate Greek key meander pattern (continuous line repeating motif). Outer circle has same Greek key pattern with small decorative bird motifs at cardinal points (north, south, east, west) and stylized leaf patterns at intervals.
Typography: "福运堂" in refined minimalist gold Chinese characters, small and elegant, positioned at bottom center below the circular emblem.
No other text or elements. Symmetrical, perfectly balanced. Modern zen aesthetic. Premium spiritual brand identity. Gold and black only.""",

    # V3-B : 同上风格但更简化—去掉鸟纹，加祥云
    """Minimalist logo, gold on black.
Center: Meditating figure in lotus pose, simplified facial features, closed eyes, mudra hands.
Border: Single concentric circle with Greek key meander pattern. Small auspicious cloud motifs at four cardinal points instead of birds.
Typography: "福运堂" in minimalist gold Chinese font, bottom center.
Clean, zen, modern. Gold lines only on black background. No extra elements.""",

    # V3-C : 人物更大、边框更细
    """Modern zen logo, gold on black.
Center: Large meditating figure in lotus pose, taking up most of the circular space, very fine gold line work, detailed mudra hand gesture.
Border: Very thin double circle, inner circle plain, outer circle with subtle Greek key pattern. Small diamond motifs at cardinal points.
Typography: "福运堂" in thin gold Chinese characters, bottom.
Minimalist, premium, less is more. Meditative atmosphere.""",

    # V3-D : 纯中式替代版—用中式回纹替换Greek key
    """Traditional Chinese zen logo, gold on black.
Center: Meditating monk in lotus pose, bald, serene expression, fine gold lines.
Border: Double concentric circles. Inner circle: traditional Chinese 回纹 (meander) pattern. Outer circle: cloud meander pattern with small flying crane motifs at cardinal points.
Typography: "福运堂" in elegant gold Chinese calligraphy, bottom center.
Classic Chinese aesthetic. Symmetrical. Spiritual. Premium.""",

    # V3-E : 最简版—只有人物+细圈+文字
    """Ultra-minimalist logo, thin gold lines on black.
Center: Simple meditating figure silhouette, lotus pose, minimal detail.
Border: Single thin gold circle, no pattern inside.
Typography: "福运堂" in thin gold minimal Chinese font, bottom.
The most minimal version. Understated luxury. Modern zen brand."""
]

for i, prompt in enumerate(prompts):
    suffix = ["V3A", "V3B", "V3C", "V3D", "V3E"][i]
    outpath = f"{outdir}/logo_doubao_{suffix}.png"
    print(f"\n=== {suffix} ===", flush=True)
    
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
                    print(f"  ✅ {len(img_bin)//1024}KB -> {outpath}")
                    break
                else:
                    print(f"  ⚠️ No data, retry {attempt+1}")
            else:
                print(f"  ⚠️ Error (retry {attempt+1}): {json.dumps(data, ensure_ascii=False)[:200]}")
        except Exception as e:
            print(f"  ⚠️ {e} (retry {attempt+1})")
        time.sleep(5)
    
    time.sleep(3)

print("\n✅ 全部完成")
