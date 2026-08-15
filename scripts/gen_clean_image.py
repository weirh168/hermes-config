#!/usr/bin/env python3
"""AI生图：优先Agnes → 不通自动切豆包lite（¥0.08/张）
生图 → 专业去水印 → 品牌标签，1920×1920原尺寸输出
"""
import json, requests, os, base64, sys, time

# ─── Config ───
DOUBAO_MODEL = "doubao-seedream-5-0-lite-260128"
SIZE = "1920x1920"

def get_key(filepath, var_name=None):
    with open(filepath) as f:
        for line in f:
            line = line.strip()
            if var_name:
                if line.startswith(f'{var_name}='):
                    return line.split('=', 1)[1].strip('"').strip("'")
            else:
                # raw key file
                k = line.strip('"').strip("'")
                if len(k) > 20:
                    return k
    return None

def try_agnes(prompt):
    """尝试Agnes文生图（OpenAI兼容格式）"""
    key = get_key('C:/Users/P15/AppData/Local/hermes/agnes.env')
    if not key:
        return None
    
    # Agnes支持的文生图模型
    models_to_try = [
        "stabilityai/sdxl-turbo",  # 最快
        "stabilityai/stable-diffusion-xl-base-1.0",
        "playgroundai/playground-v2.5-1024px-aesthetic",
    ]
    
    for model in models_to_try:
        try:
            resp = requests.post(
                "https://apihub.agnes-ai.cn/v1/images/generations",
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                json={
                    "model": model,
                    "prompt": prompt,
                    "n": 1,
                    "size": SIZE,
                    "response_format": "url"
                },
                timeout=30
            )
            if resp.status_code == 200:
                data = resp.json()
                if data.get("data"):
                    url = data["data"][0].get("url")
                    if url:
                        img = requests.get(url, timeout=30).content
                        print(f"✅ Agnes {model} 生图成功")
                        return img
            elif resp.status_code in [401, 403]:
                return None  # key无效，直接切豆包
            print(f"  Agnes {model}: HTTP {resp.status_code}")
        except Exception as e:
            print(f"  Agnes {model}: {type(e).__name__}")
            continue
    return None

def try_doubao_lite(prompt):
    """豆包lite保底"""
    key = get_key('C:/Users/P15/AppData/Local/hermes/doubao.env', 'DOUBAO_API_KEY')
    if not key:
        print("❌ 豆包key不存在")
        return None
    
    try:
        resp = requests.post(
            "https://ark.cn-beijing.volces.com/api/v3/images/generations",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json={
                "model": DOUBAO_MODEL,
                "prompt": prompt + ", NO watermark, NO text, NO logo, NO label",
                "n": 1,
                "size": SIZE,
                "response_format": "url"
            },
            timeout=120
        )
        data = resp.json()
        if data.get("data") and len(data["data"]) > 0:
            url = data["data"][0].get("url")
            if url:
                img = requests.get(url, timeout=30).content
                print(f"✅ 豆包lite生图成功 (¥0.08)")
                return img
        print(f"❌ 豆包lite失败: {json.dumps(data, indent=2, ensure_ascii=False)[:200]}")
    except Exception as e:
        print(f"❌ 豆包lite异常: {e}")
    return None

def process_image(img_bytes, output_path):
    """保存→直接盖品牌印章"""
    with open(output_path, "wb") as f:
        f.write(img_bytes)
    print(f"✅ 原始图: {output_path} ({len(img_bytes)} bytes)")
    
    import subprocess
    result = subprocess.run(
        ["python3", "C:/Users/P15/AppData/Local/hermes/scripts/apply_brand_stamp.py", output_path],
        capture_output=True, text=True, timeout=30
    )
    for line in result.stdout.strip().split('\n'):
        if '✅' in line or '❌' in line:
            print(f"  {line}")
    
    branded_path = output_path.replace('.png','_branded.png').replace('.jpg','_branded.png')
    if os.path.exists(branded_path):
        print(f"✅ 成品: {branded_path}")
        return branded_path
    return output_path

def generate(prompt, output_path=None):
    if output_path is None:
        output_path = f"C:/Users/P15/AppData/Local/hermes/profiles/mingli/cache/images/img_{os.urandom(4).hex()}.png"
    
    # 第1选择：Agnes
    print("🔄 尝试Agnes生图...")
    img_bytes = try_agnes(prompt)
    
    # 第2选择：豆包lite（保底）
    if not img_bytes:
        print("🔄 Agnes不通，切豆包lite...")
        img_bytes = try_doubao_lite(prompt)
    
    if not img_bytes:
        print("❌ 所有生图服务都不可用")
        return None
    
    return process_image(img_bytes, output_path)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python gen_clean_image.py '图片描述' [输出路径]")
        sys.exit(1)
    result = generate(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    if result:
        print(f"\n🎯 最终成品: {result}")
