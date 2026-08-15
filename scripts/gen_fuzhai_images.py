#!/usr/bin/env python3
"""生成负债逆袭主题配图（完整版）"""
import sys
import os
import base64
import json
import urllib.request
from pathlib import Path
from PIL import Image

# 配置
KEY = base64.b64decode(Path.home().joinpath('.hermes/.agnes_key_b64').read_text().strip()).decode()
BASE = "https://apihub.agnes-ai.cn/v1"
IMG_MODEL = "agnes-image-2.1-flash"

IMG_BASE = Path(r"E:/输出文章/图片")
DATE_TAG = "负债逆袭"
IMG_SIZE = "1024x1024"
OUTPUT_SIZE = (1080, 1080)
QUALITY = 95

BAN = " 纯实景摄影，禁止出现任何文字、字母、数字、水印、logo、图标、符号"

# 主题提示词
PROMPTS = [
    # 插图1：开头 - 绝望场景
    (
        f"专业新闻摄影风格实景照片：与'负债困境'主题相关的真实场景，"
        f"城市深夜桥洞或城中村单间，人物背影或细节特写，"
        f"孤独感，冷色调光线，电影感景深，真实抓拍瞬间，专业相机拍摄，高清摄影照片，无任何文字",
        "插图1_开头.jpg"
    ),
    # 插图2：中间 - 转折场景
    (
        f"专业纪实摄影风格实景照片：与'债务挣扎'主题相关的人物场景，"
        f"电动车/外卖箱/旧手机等真实物品特写，"
        f"生活化环境，自然光线，景深层次，真实抓拍，专业相机拍摄，高清摄影照片，无任何文字",
        "插图2_中间.jpg"
    ),
    # 插图3：结尾 - 希望场景
    (
        f"专业风景摄影风格实景照片：与'翻身希望'主题相呼应的治愈场景，"
        f"日出/城市天际线/明亮窗户等开阔画面，"
        f"逆光剪影或壮阔风光，自然色彩，专业风光摄影，高清实景照片，无任何文字",
        "插图3_结尾.jpg"
    ),
]

def gen_image(prompt, out_path):
    """生成单张图片"""
    full_prompt = prompt + BAN
    payload = {"model": IMG_MODEL, "prompt": full_prompt, "n": 1, "size": IMG_SIZE}
    
    req = urllib.request.Request(
        f"{BASE}/images/generations",
        data=json.dumps(payload).encode('utf-8'),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {KEY}"},
        method="POST",
    )
    
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = json.loads(resp.read().decode('utf-8'))
    
    url = data['data'][0]['url']
    urllib.request.urlretrieve(url, out_path)
    return out_path

def main():
    img_dir = IMG_BASE / f"{DATE_TAG}_插图"
    img_dir.mkdir(parents=True, exist_ok=True)
    
    img_paths = []
    for i, (prompt, fname) in enumerate(PROMPTS, 1):
        p = img_dir / fname
        if p.exists() and p.stat().st_size > 10000:
            print(f"📷 第{i}张已存在，复用: {p.name}")
            img_paths.append(p)
            continue
        
        print(f"📷 生成第{i}张...")
        try:
            gen_image(prompt, str(p))
            
            # 缩放并压缩
            img = Image.open(p).convert('RGB').resize(OUTPUT_SIZE, Image.LANCZOS)
            img.save(p, 'JPEG', quality=QUALITY)
            
            print(f"  ✅ {p.name} ({p.stat().st_size} bytes)")
            img_paths.append(p)
        except Exception as e:
            print(f"  ❌ 生成失败: {e}")
            return None
    
    return img_paths

if __name__ == "__main__":
    print("=" * 50)
    print("生成负债逆袭主题配图")
    print("=" * 50)
    
    paths = main()
    if paths:
        print("\n✅ 全部生成完成!")
        for p in paths:
            print(f"  - {p.name}")
    else:
        print("\n❌ 生成失败")
        sys.exit(1)
