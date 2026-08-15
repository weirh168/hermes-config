#!/usr/bin/env python3
"""补充转换v4热点版文章为docx（跳过已存在的）"""
import sys
from pathlib import Path
from docx import Document
from docx.shared import Inches

OUTPUT_DIR = Path(r"C:/Users/P15/Desktop/浩说心语")
IMG_BASE = Path(r"E:/输出文章/图片")

ARTICLES = [
    ("中年失业", "中年失业_v4热点版"),
    ("负债逆袭", "负债逆袭_v4热点版"),
    ("婚姻危机", "婚姻危机_v4热点版"),
    ("子女焦虑", "子女焦虑_v4热点版"),
    ("父母养老", "父母养老_v4热点版"),
    ("职场内耗", "职场内耗_v4热点版"),
    ("原生家庭", "原生家庭_v4热点版"),
    ("健康危机", "健康危机_v4热点版"),
    ("漂泊孤独", "漂泊孤独_v4热点版"),
    ("转型失败", "转型失败_v4热点版"),
]

def main():
    print("=" * 60)
    print("补充转换v4热点版文章为docx")
    print("=" * 60)
    
    for article_name, folder_name in ARTICLES:
        md_file = OUTPUT_DIR / f"头条_{article_name}_v4热点版.md"
        docx_file = OUTPUT_DIR / f"头条_{article_name}_v4热点版_最终版.docx"
        
        # 如果已存在大文件，跳过
        if docx_file.exists() and docx_file.stat().st_size > 10000:
            print(f"\n⏭️  {article_name}: 已存在")
            continue
        
        if not md_file.exists():
            print(f"\n❌ {article_name}: md文件不存在")
            continue
        
        text = md_file.read_text(encoding="utf-8")
        lines = [l for l in text.split('\n') if l.strip()]
        total = len(lines)
        
        img_folder = IMG_BASE / f"{folder_name}_插图"
        imgs = []
        for i in range(1, 4):
            fname = f"插图{i}_{'开头' if i==1 else '中间' if i==2 else '结尾'}.jpg"
            img_path = img_folder / fname
            if img_path.exists():
                imgs.append(str(img_path))
        
        if len(imgs) < 3:
            print(f"\n⚠️  {article_name}: 图片不足 ({len(imgs)}张)")
        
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
        print(f"\n✅ {article_name}: {size/1024:.1f}KB, 插入{inserted}张图")

if __name__ == "__main__":
    main()
