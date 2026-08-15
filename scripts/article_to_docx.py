#!/usr/bin/env python3
"""头条文章一键成稿：md → 3张摄影级插图(无印章) → 插入(无说明) → 转docx
用法: python article_to_docx.py <文章md路径> [输出docx路径]
"""
import base64
import json
import re
import sys
import urllib.request
from pathlib import Path
from PIL import Image

KEY = base64.b64decode(Path.home().joinpath('.hermes/.agnes_key_b64').read_text().strip()).decode()
BASE = "https://apihub.agnes-ai.cn/v1"
IMG_MODEL = "agnes-image-2.1-flash"

IMG_BASE = Path(r"E:/输出文章/图片")

# 三段通用意境（按文章内容自动匹配，无文字）
def build_prompts(title):
    """根据标题生成三段摄影级提示词"""
    t = title if title else "职场成长"
    return [
        (f"专业新闻摄影风格实景照片：与'{t}'主题相关的真实场景，"
         "城市深夜办公室或生活现场，人物背影或细节特写，"
         "自然光影，电影感景深，真实抓拍瞬间，专业相机拍摄，高清摄影照片，无任何文字",
         "插图1_开头.jpg"),
        (f"专业纪实摄影风格实景照片：与'{t}'主题相关的人物互动场景，"
         "会议室/街头/家庭等真实环境，多人或单人动态瞬间，"
         "自然光线，景深层次，真实抓拍，专业相机拍摄，高清摄影照片，无任何文字",
         "插图2_中间.jpg"),
        (f"专业风景摄影风格实景照片：与'{t}'主题相呼应的治愈场景，"
         "日出/山川/城市天际线等开阔画面，逆光剪影或壮阔风光，"
         "自然色彩，专业风光摄影，高清实景照片，无任何文字",
         "插图3_结尾.jpg"),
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

def find_title(text):
    m = re.search(r'^#\s+(.+)$', text, re.M)
    return m.group(1).strip() if m else ""

def find_insert_points(text):
    """找3个插图插入点：开头(标题后)、中间(约45%)、结尾(约85%)"""
    lines = text.split('\n')
    total = len(lines)
    pts = [None, None, None]
    # 开头：标题行后的空行
    for i, line in enumerate(lines):
        if line.startswith('# ') and not pts[0]:
            pts[0] = i + 1
            break
    # 中间/结尾：按行数比例找段落边界
    mid_target = int(total * 0.45)
    end_target = int(total * 0.85)
    for i in range(mid_target, min(mid_target + 15, total)):
        if lines[i].strip() == '' and i not in pts:
            pts[1] = i
            break
    for i in range(end_target, min(end_target + 15, total)):
        if lines[i].strip() == '' and i not in pts:
            pts[2] = i
            break
    if not pts[1]:
        pts[1] = max(1, total // 2)
    if not pts[2]:
        pts[2] = max(1, total - 3)
    return pts

def main():
    md_path = Path(sys.argv[1])
    docx_path = Path(sys.argv[2]) if len(sys.argv) > 2 else md_path.with_suffix('.docx')
    text = md_path.read_text(encoding='utf-8')
    title = find_title(text)
    print(f"📄 文章: {md_path.name}")
    print(f"   标题: {title}")

    # 图片目录
    date_tag = md_path.stem.split('_')[1] if len(md_path.stem.split('_')) > 1 else 'today'
    img_dir = IMG_BASE / f"{date_tag}_插图"
    img_dir.mkdir(parents=True, exist_ok=True)

    # 生成3张图
    img_paths = []
    prompts = build_prompts(title)
    for i, (prompt, fname) in enumerate(prompts):
        print(f"📷 生成第{i+1}张...")
        p = img_dir / fname
        gen_image(prompt, str(p))
        img = Image.open(p).convert('RGB').resize((1080, 1080), Image.LANCZOS)
        img.save(p, 'JPEG', quality=95)
        img_paths.append(p)
        print(f"  ✅ {p}")

    # 插入位置
    pts = find_insert_points(text)
    lines = text.split('\n')
    result = []
    for i, line in enumerate(lines):
        if i == pts[0] and pts[0] is not None:
            result.append('')  # 图片前空行
        result.append(line)
        if i == pts[0] or i == pts[1] or i == pts[2]:
            result.append('')  # 图片标记（仅内部用，docx转义时跳过）
            idx = 0 if i == pts[0] else (1 if i == pts[1] else 2)
            result.append(f'__IMG__:{img_paths[idx].as_posix()}')
            result.append('')
    # 防止越界
    clean_md = '\n'.join(result)

    # 转docx（图片正常插入，__IMG__行只插图不写字）
    from docx import Document
    from docx.shared import Inches
    doc = Document()
    img_map = {}
    for line in clean_md.split('\n'):
        s = line.strip()
        if not s:
            continue
        if s.startswith('__IMG__:'):
            p = s.split(':', 1)[1]
            if p not in img_map:
                doc.add_picture(p, width=Inches(5.5))
                doc.add_paragraph('')
                img_map[p] = True
            continue
        if s.startswith('### '):
            doc.add_heading(s[4:], level=3)
        elif s.startswith('## '):
            doc.add_heading(s[3:], level=2)
        elif s.startswith('# '):
            doc.add_heading(s[2:], level=1)
        elif s.startswith('---'):
            doc.add_paragraph('')
        else:
            doc.add_paragraph(s)
    doc.save(docx_path)
    print(f"✅ DOCX: {docx_path} (插图{len(img_map)}张, 无说明标记)")

if __name__ == '__main__':
    main()
