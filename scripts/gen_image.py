#!/usr/bin/env python3
"""
统一文生图工具
主线：Agnes image-2.1-flash（国内节点）
备线：豆包 seedream
"""
import json, requests, os, sys

# Agnes 配置
KEY = "sk-Y9kJw5eigH9Uz5Jh3WpqhfiecUBJJ8kxdI3f7ZeHVl3m2okz"
AGNES_API = "https://apihub.agnes-ai.cn/v1/images/generations"
AGNES_MODEL = "agnes-image-2.1-flash"

# 豆包备线
DOUBAO_API = "https://ark.cn-beijing.volces.com/api/v3/images/generations"
DOUBAO_MODEL = "doubao-seedream-5-0-lite-260128"
try:
    with open('C:/Users/P15/AppData/Local/hermes/doubao.env') as f:
        for line in f:
            line = line.strip()
            if line.startswith('DOUBAO_API_KEY='):
                DOUBAO_KEY = line.split('=', 1)[1].strip('"').strip("'")
except:
    DOUBAO_KEY = ""

OUTDIR = "C:/Users/P15/AppData/Local/hermes/profiles/mingli/cache/images"
os.makedirs(OUTDIR, exist_ok=True)

def gen_image(prompt, size="1920x1920"):
    """生图：先用Agnes，失败用豆包"""
    print(f"🎨 生图: {prompt[:50]}...")
    
    # 主线：Agnes
    print("  → Agnes image-2.1-flash...")
    try:
        r = requests.post(AGNES_API, 
            json={"model": AGNES_MODEL, "prompt": prompt, "n": 1, "size": size},
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {KEY}"},
            timeout=120)
        if r.status_code == 200:
            url = r.json().get("data", [{}])[0].get("url", "")
            if url:
                img_r = requests.get(url, timeout=30)
                path = f"{OUTDIR}/agnes_gen_{len(os.listdir(OUTDIR))}.png"
                with open(path, 'wb') as f:
                    f.write(img_r.content)
                print(f"  ✅ Agnes: {path}")
                return path
    except Exception as e:
        print(f"  ❌ Agnes失败: {e}")
    
    # 备线：豆包
    if DOUBAO_KEY:
        print("  → 豆包 seedream...")
        try:
            r = requests.post(DOUBAO_API,
                json={"model": DOUBAO_MODEL, "prompt": prompt, "n": 1, "size": size},
                headers={"Content-Type": "application/json", "Authorization": f"Bearer {DOUBAO_KEY}"},
                timeout=120)
            if r.status_code == 200:
                url = r.json().get("data", [{}])[0].get("url", "")
                if url:
                    img_r = requests.get(url, timeout=30)
                    path = f"{OUTDIR}/doubao_gen_{len(os.listdir(OUTDIR))}.png"
                    with open(path, 'wb') as f:
                        f.write(img_r.content)
                    print(f"  ✅ 豆包: {path}")
                    return path
        except Exception as e:
            print(f"  ❌ 豆包失败: {e}")
    
    print("  ❌ 生图失败")
    return ""

if __name__ == "__main__":
    prompt = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "a red apple"
    path = gen_image(prompt)
    if path:
        print(f"MEDIA:{path}")
