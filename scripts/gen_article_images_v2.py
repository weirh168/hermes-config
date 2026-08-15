#!/usr/bin/env python3
"""根据文章内容生成3张摄影级实景插图（无印章），插入md并转docx"""
import base64
import json
import urllib.request
from pathlib import Path
from PIL import Image

KEY = base64.b64decode(Path.home().joinpath('.hermes/.agnes_key_b64').read_text().strip()).decode()
BASE = "https://apihub.agnes-ai.cn/v1"
IMG_MODEL = "agnes-image-2.1-flash"

ARTICLE = Path(r"E:/输出文章/内容发布/头条_30岁职业迷茫心理学_20260809.md")
IMG_DIR = Path(r"E:/输出文章/图片/2026-08-09_甩锅背锅_插图")
IMG_DIR.mkdir(parents=True, exist_ok=True)

# 摄影级实景提示词
PROMPTS = [
    ("专业新闻摄影风格，实景照片：深夜的现代办公室，一个疲惫的中年男性背影坐在工位上，"
     "电脑屏幕发出冷光，窗外城市夜景霓虹，画面有电影感颗粒和景深，真实光线，"
     "佳能5D拍摄效果，高清摄影照片，无任何文字",
     "插图1_开头_深夜加班.jpg"),
    ("专业纪实摄影风格，实景照片：现代办公室玻璃会议室，透过磨砂玻璃看到一个人被几个同事围住，"
     "画面有电影感景深和自然光线，真实职场抓拍瞬间，"
     "专业相机拍摄效果，高清摄影照片，无任何文字",
     "插图2_中间_边界模糊.jpg"),
    ("专业风景摄影风格，实景照片：清晨山顶，一个人迎着朝阳站在山脊上，"
     "脚下云海翻涌，金色阳光穿过云层，逆光剪影，壮阔治愈，"
     "专业风光摄影，高清实景照片，无任何文字",
     "插图3_结尾_破局重生.jpg"),
]
BAN = " 纯实景摄影，禁止出现任何文字、字母、数字、水印、logo、图标、符号"

def gen_image(prompt, out_path):
    payload = {"model": IMG_MODEL, "prompt": prompt + BAN, "n": 1, "size": "1024x1024"}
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

def insert_images_md(md_path, img_paths):
    text = md_path.read_text(encoding='utf-8')
    lines = text.split('\n')
    result = []
    inserted = [False, False, False]
    for i, line in enumerate(lines):
        if not inserted[1] and '心理学上有个概念' in line:
            result.append(f"\n![插图2]({img_paths[1].as_posix()})\n")
            inserted[1] = True
        if not inserted[2] and '改变这个状态' in line:
            result.append(f"\n![插图3]({img_paths[2].as_posix()})\n")
            inserted[2] = True
        result.append(line)
    if not inserted[0]:
        for i, line in enumerate(result):
            if line.strip().startswith('# ') and i + 1 < len(result) and result[i+1].strip() == '':
                result.insert(i + 2, f"![插图1]({img_paths[0].as_posix()})\n")
                inserted[0] = True
                break
    md_path.write_text('\n'.join(result), encoding='utf-8')
    print("✅ md已插入3张图片")

def main():
    paths = []
    for i, (prompt, fname) in enumerate(PROMPTS):
        print(f"📷 生成第{i+1}张摄影图: {fname}")
        p = IMG_DIR / fname
        gen_image(prompt, str(p))
        # 1080x1080 JPEG，无印章
        img = Image.open(p).convert('RGB').resize((1080, 1080), Image.LANCZOS)
        img.save(p, 'JPEG', quality=95)
        print(f"  ✅ {p}")
        paths.append(p)
    insert_images_md(ARTICLE, paths)
    print("完成！")

if __name__ == '__main__':
    main()
