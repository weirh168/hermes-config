#!/usr/bin/env python3
"""根据文章内容生成3张插图：开头/中间/结尾，插入md并转docx"""
import base64
import json
import urllib.request
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

KEY = base64.b64decode(Path.home().joinpath('.hermes/.agnes_key_b64').read_text().strip()).decode()
BASE = "https://apihub.agnes-ai.cn/v1"
IMG_MODEL = "agnes-image-2.1-flash"
SEAL = r"C:/Users/P15/AppData/Local/hermes/cache/images/img_e2906cb50246.jpg"

ARTICLE = Path(r"E:/输出文章/内容发布/头条_30岁职业迷茫心理学_20260809.md")
IMG_DIR = Path(r"E:/输出文章/图片/2026-08-09_甩锅背锅_插图")
IMG_DIR.mkdir(parents=True, exist_ok=True)

# 三段意境提示词（无文字底图）
PROMPTS = [
    # 开头：深夜加班背锅场景
    ("中国职场水墨插画风：深夜办公室，一个人独自加班对着电脑，屏幕上红叉和指责消息，窗外城市灯火，压抑疲惫氛围，深蓝冷色调，写实插画风，无文字",
     "插图1_开头_深夜加班.jpg"),
    # 中间：心理学/边界概念
    ("中国职场水墨插画风：一个人被很多手拉扯不同方向，他站在中间手足无措，象征边界模糊和取悦他人，灰蓝与橙金对比，抽象概念插画风，无文字",
     "插图2_中间_边界模糊.jpg"),
    # 结尾：破局希望
    ("中国职场水墨插画风：清晨阳光下，一个人挺直腰板站在山顶，周围是开阔云海，象征建立边界后重生，暖金与青色，充满希望，写实插画风，无文字",
     "插图3_结尾_破局重生.jpg"),
]
NO_TEXT = " 纯图案装饰，禁止出现任何汉字文字，禁止印章文字，禁止手写文字，无水印，禁止八卦，禁止罗盘，禁止符咒，禁止鬼神形象"

def gen_image(prompt, out_path):
    payload = {"model": IMG_MODEL, "prompt": prompt + NO_TEXT, "n": 1, "size": "1024x1024"}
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

def add_seal(img_path):
    """右下角加品牌印章"""
    img = Image.open(img_path).convert('RGBA')
    w, h = img.size
    if Path(SEAL).exists():
        seal = Image.open(SEAL).convert('RGBA')
        seal_w = int(w * 0.09)
        seal_h = int(seal.height * seal_w / seal.width)
        seal = seal.resize((seal_w, seal_h), Image.LANCZOS)
        margin = int(w * 0.02)
        img.paste(seal, (w - seal_w - margin, h - seal_h - margin), seal)
    final = img.convert('RGB').resize((1080, 1080), Image.LANCZOS)
    final.save(img_path, 'JPEG', quality=92)

def insert_images_md(md_path, img_paths):
    """在md中插入图片引用：开头/中间段前/结尾前"""
    text = md_path.read_text(encoding='utf-8')
    lines = text.split('\n')
    # 找插入点：第1段后（开头）、心理学原理段前（中间）、三步解决前（结尾）
    result = []
    inserted = [False, False, False]
    for i, line in enumerate(lines):
        # 中间：在"心理学上有个概念"前插入
        if not inserted[1] and '心理学上有个概念' in line:
            result.append(f"\n![插图2]({img_paths[1].as_posix()})\n")
            inserted[1] = True
        # 结尾：在"改变这个状态"前插入
        if not inserted[2] and '改变这个状态' in line:
            result.append(f"\n![插图3]({img_paths[2].as_posix()})\n")
            inserted[2] = True
        result.append(line)
    # 开头：在第一个空行后插入（标题后）
    if not inserted[0]:
        # 找标题行后的空行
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
        print(f"🎨 生成第{i+1}张图: {fname}")
        p = IMG_DIR / fname
        gen_image(prompt, str(p))
        add_seal(str(p))
        print(f"  ✅ {p}")
        paths.append(p)
    insert_images_md(ARTICLE, paths)
    print("完成！")

if __name__ == '__main__':
    main()
