#!/usr/bin/env python3
"""生成头条配图 - 父母养老主题 (3张无文字版)"""
import base64
import json
import urllib.request
from pathlib import Path

# 配置
KEY = base64.b64decode(Path.home().joinpath('.hermes/.agnes_key_b64').read_text().strip()).decode()
BASE = "https://apihub.agnes-ai.cn/v1"
MODEL = "agnes-2.5-flash"
IMG_DIR = Path(r"E:/输出文章/图片/父母养老_插图")
IMG_DIR.mkdir(parents=True, exist_ok=True)

IMAGES = [
    ("插图1.jpg", "深夜医院走廊，手机亮着，远处急诊室灯光，孤独背影，冷色调，电影感"),
    ("插图2.jpg", "父子病房陪护，儿子握父亲手，晨光微透，温暖治愈，纪实摄影"),
    ("插图3.jpg", "火车站月台挥手告别，父母送行，行囊沉重，不舍离别，自然光"),
]

def generate_image(prompt, filename):
    """调用Agnes生图API"""
    payload = {
        "model": MODEL,
        "prompt": f"摄影级纪实风格，{prompt}，真实场景，无文字，无水印，无印章",
        "negative_prompt": "文字，水印，印章，logo，乱码，变形，模糊",
        "width": 1024,
        "height": 768,
        "num_images": 1,
    }
    
    req = urllib.request.Request(
        f"{BASE}/images/generations",
        data=json.dumps(payload).encode('utf-8'),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {KEY}"},
        method="POST"
    )
    
    with urllib.request.urlopen(req, timeout=300) as resp:
        data = json.loads(resp.read().decode('utf-8'))
    
    if 'data' in data and len(data['data']) > 0:
        img_data = data['data'][0]['image_b64']
        img_path = IMG_DIR / filename
        img_path.write_bytes(base64.b64decode(img_data))
        print(f"✅ {filename} 生成成功 ({img_path.stat().st_size} bytes)")
        return str(img_path)
    else:
        raise Exception(f"生图失败：{data}")

if __name__ == "__main__":
    paths = []
    for filename, prompt in IMAGES:
        print(f"🎨 生成 {filename}...")
        try:
            path = generate_image(prompt, filename)
            paths.append(path)
            time.sleep(2)  # 避免限流
        except Exception as e:
            print(f"❌ {filename} 失败：{e}")
    
    print(f"\n📁 配图已保存：{IMG_DIR}")
    print(f"文件：{[Path(p).name for p in paths]}")
