#!/usr/bin/env python3
"""重新生成所有v3/v4热点版文章的docx（标题已优化）"""
from pathlib import Path
from docx import Document
from docx.shared import Inches

OUTPUT_DIR = Path(r"C:/Users/P15/Desktop/浩说心语")
IMG_BASE = Path(r"E:/输出文章/图片")

def convert_md_to_docx(md_file):
    """转换md到docx"""
    name = md_file.stem  # 如: 头条_中年失业_0812_v3
    folder_name = name.replace("头条_", "").replace("_v3", "").replace("_v4热点版", "")
    
    text = md_file.read_text(encoding="utf-8")
    lines = [l for l in text.split('\n') if l.strip()]
    total = len(lines)
    
    # 找配图
    img_folder = IMG_BASE / f"{folder_name}_插图"
    if not img_folder.exists():
        img_folder = IMG_BASE / f"{folder_name}_v4热点版_插图"
    if not img_folder.exists():
        img_folder = IMG_BASE / f"{folder_name}_v3_插图"
    
    imgs = []
    for i in range(1, 4):
        for fname in [f"插图{i}_开头.jpg", f"插图{i}_中间.jpg", f"插图{i}_结尾.jpg"]:
            img_path = img_folder / fname
            if img_path.exists():
                imgs.append(str(img_path))
                break
    
    if len(imgs) < 3:
        print(f"    ⚠️ {name}: 图片不足 ({len(imgs)}张)")
        return None
    
    # 创建docx
    docx_file = md_file.parent / f"{name}_最终版.docx"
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
    return docx_file.stat().st_size

def main():
    print("=" * 60)
    print("重新生成所有优化后文章的docx")
    print("=" * 60)
    
    count = 0
    for f in sorted(OUTPUT_DIR.glob("头条_*_v*.md")):
        if "修改记录" in f.name:
            continue
        
        print(f"\n处理 {f.name}...")
        size = convert_md_to_docx(f)
        if size:
            print(f"    ✅ {size/1024:.1f}KB")
            count += 1
        else:
            print(f"    ❌ 跳过")
    
    print(f"\n{'=' * 60}")
    print(f"共生成 {count} 个docx文件")
    print(f"{'=' * 60}")

if __name__ == "__main__":
    main()
