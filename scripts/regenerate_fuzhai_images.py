#!/usr/bin/env python3
"""重新生成有问题的配图（插图2和3）"""
import sys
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

# 更强的禁文字提示
STRICT_BAN = """ 纯实景摄影，绝对禁止出现任何文字、字母、数字、水印、logo、图标、符号、汉字、英文、任何可读字符。画面中不能有任何招牌、标识、标签、文字图案。场景必须完全纯净，无任何人为标记。"""

# 重新生成的提示词
PROMPTS = [
    # 插图2：中间 - 转折场景（严格无文字版）
    (
        f"专业纪实摄影风格实景照片：与'债务挣扎'主题相关的人物场景，"
        f"电动车后座堆满纸箱、旧手机散落在潮湿地面、两名中年男子在街角交谈，"
        f"生活化环境，自然光线，景深层次，真实抓拍，专业相机拍摄，高清摄影照片，"
        f"画面中绝对不能出现任何文字或可读字符",
        "插图2_中间.jpg",
        STRICT_BAN
    ),
    # 插图3：结尾 - 希望场景（严格无文字版）
    (
        f"专业风景摄影风格实景照片：与'翻身希望'主题相呼应的治愈场景，"
        f"从室内透过大窗户看到城市日出景象，剪影人物站在窗边凝望，"
        f"壮丽晨光，温暖色调，专业风光摄影，高清实景照片，"
        f"画面中绝对不能出现任何文字、水印或可读字符",
        "插图3_结尾.jpg",
        STRICT_BAN
    ),
]

def gen_image(prompt, out_path, extra_ban=""):
    """生成单张图片"""
    full_prompt = prompt + extra_ban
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
    
    results = []
    for i, (prompt, fname, extra_ban) in enumerate(PROMPTS, 2):  # 从第2张开始
        p = img_dir / fname
        print(f"📷 重新生成第{i}张: {fname}")
        try:
            gen_image(prompt, str(p), extra_ban)
            
            # 缩放并压缩
            img = Image.open(p).convert('RGB').resize(OUTPUT_SIZE, Image.LANCZOS)
            img.save(p, 'JPEG', quality=QUALITY)
            
            print(f"  ✅ {fname} ({p.stat().st_size} bytes)")
            results.append(p)
        except Exception as e:
            print(f"  ❌ 生成失败: {e}")
            return None
    
    return results

if __name__ == "__main__":
    print("=" * 50)
    print("重新生成有问题的配图")
    print("=" * 50)
    
    paths = main()
    if paths:
        print(f"\n✅ 重新生成完成! 共 {len(paths)} 张")
        for p in paths:
            print(f"  - {p.name}")
    else:
        print("\n❌ 重新生成失败")
        sys.exit(1)
