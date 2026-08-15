#!/usr/bin/env python3
"""修复PNG图片格式并转换docx"""
from pathlib import Path
from PIL import Image
from docx import Document
from docx.shared import Inches

OUTPUT_DIR = Path(r"C:/Users/P15/Desktop/浩说心语")
IMG_BASE = Path(r"E:/输出文章/图片")

ARTICLES = [
    ("原生家庭", "原生家庭_v4热点版"),
    ("健康危机", "健康危机_v4热点版"),
    ("漂泊孤独", "漂泊孤独_v4热点版"),
    ("转型失败", "转型失败_v4热点版"),
]

def convert_png_to_jpg(img_path):
    """将PNG转为JPG"""
    try:
        img = Image.open(img_path).convert('RGB')
        jpg_path = img_path.with_suffix('.jpg')
        img.save(jpg_path, 'JPEG', quality=95)
        # 删除原PNG
        if img_path != jpg_path:
            img_path.unlink()
        return str(jpg_path)
    except Exception as e:
        print(f"    ❌ 转换失败: {e}")
        return None

def main():
    for article_name, folder_name in ARTICLES:
        print(f"\n处理 {article_name}...")
        
        # 检查并修复图片格式
        img_folder = IMG_BASE / f"{folder_name}_插图"
        for i in range(1, 4):
            for ext in ['.jpg', '.png']:
                img_path = img_folder / f"插图{i}_{'开头' if i==1 else '中间' if i==2 else '结尾'}{ext}"
                if img_path.exists():
                    if img_path.suffix.lower() == '.png':
                        print(f"    转换 {img_path.name} -> JPG")
                        convert_png_to_jpg(img_path)
        
        # 读取md
        md_file = OUTPUT_DIR / f"头条_{article_name}_v4热点版.md"
        text = md_file.read_text(encoding="utf-8")
        lines = [l for l in text.split('\n') if l.strip()]
        total = len(lines)
        
        # 获取图片
        imgs = []
        for i in range(1, 4):
            fname = f"插图{i}_{'开头' if i==1 else '中间' if i==2 else '结尾'}.jpg"
            img_path = img_folder / fname
            if img_path.exists():
                imgs.append(str(img_path))
        
        if len(imgs) < 3:
            print(f"    ⚠️ 图片不足 ({len(imgs)}张)")
            continue
        
        # 创建docx
        docx_file = OUTPUT_DIR / f"头条_{article_name}_v4热点版_最终版.docx"
        pt_mid = int(total * 0.45)
        pt_end = int(total * 0.85)
        
        doc = Document()
        inserted = 0
        
        for i, line in enumerate(lines):
            if i == 1 and inserted == 0 and len(imgs) > 0:
                doc.add_picture(imgs[0], width=Inches(5.5))
                doc.add_paragraph('')
                inserted += 1
            if i == pt_mid and inserted == 1 and len(imgs) > 1:
                doc.add_picture(imgs[1], width=Inches(5.5))
                doc.add_paragraph('')
                inserted += 1
            if i == pt_end and inserted == 2 and len(imgs) > 2:
                doc.add_picture(imgs[2], width=Inches(5.5))
                doc.add_paragraph('')
                inserted += 1
            doc.add_paragraph(line)
        
        doc.save(str(docx_file))
        size = docx_file.stat().st_size
        print(f"    ✅ {article_name}: {size/1024:.1f}KB, 插入{inserted}张图")

if __name__ == "__main__":
    main()
