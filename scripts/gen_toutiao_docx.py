#!/usr/bin/env python3
"""
Convert 头条 md articles to docx with 3 images inserted.
Manual reconstruction to avoid article_to_docx.py bug (only inserts 2 images).
"""
import os
import re
import sys
from pathlib import Path
from docx import Document
from docx.shared import Pt, Inches, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

BASE_DIR = Path(r"E:/输出文章/图片")
DESKTOP_DIR = Path(r"C:/Users/P15/Desktop/浩说心语")

ARTICLES = [
    ("头条_中年失业_0812_v3.md", "中年失业", "0812"),
    ("头条_负债逆袭_0813_v3.md", "负债逆袭", "0813"),
    ("头条_婚姻危机_0814_v3.md", "婚姻危机", "0814"),
    ("头条_子女焦虑_0815_v3.md", "子女焦虑", "0815"),
    ("头条_父母养老_0816_v3.md", "父母养老", "0816"),
    ("头条_职场内耗_0817_v3.md", "职场内耗", "0817"),
    ("头条_原生家庭_0818_v3.md", "原生家庭", "0818"),
    ("头条_健康危机_0819_v3.md", "健康危机", "0819"),
    ("头条_漂泊孤独_0820_v3.md", "漂泊孤独", "0820"),
    ("头条_转型失败_0821_v3.md", "转型失败", "0821"),
    ("头条_中年失业_0822_v3.md", "中年失业", "0822"),
]

def create_docx(md_path, output_path, img_paths):
    """Create docx from md and insert images at appropriate positions."""
    doc = Document()
    
    # Set margins
    for section in doc.sections:
        section.top_margin = Cm(2.5)
        section.bottom_margin = Cm(2.5)
        section.left_margin = Cm(2.5)
        section.right_margin = Cm(2.5)
    
    # Default font
    style = doc.styles['Normal']
    font = style.font
    font.name = 'SimSun'
    font.size = Pt(11)
    style.element.rPr.rFonts.set(qn('w:eastAsia'), 'SimSun')
    style.paragraph_format.line_spacing = 1.5
    
    # Read md content
    with open(md_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    lines = content.split('\n')
    
    # Parse paragraphs and determine where to insert images
    # Image 1: after title (before first paragraph)
    # Image 2: after middle section (around paragraph 30-40)
    # Image 3: before ending (last few paragraphs)
    
    img_inserted = [False, False, False]
    para_count = 0
    
    for i, line in enumerate(lines):
        line = line.strip()
        
        if not line:
            continue
        
        # Title (first non-empty line)
        if i == 0 and line:
            p = doc.add_paragraph()
            run = p.add_run(line)
            run.bold = True
            run.font.size = Pt(14)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            para_count += 1
            # Insert image 1 after title
            if img_paths[0] and os.path.exists(str(img_paths[0])):
                doc.add_picture(str(img_paths[0]), width=Inches(4.5))
                p_img = doc.paragraphs[-1]
                p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
                img_inserted[0] = True
            continue
        
        # Separator line (---)
        if line == '---':
            # Insert image 3 before separator (ending section)
            if img_paths[2] and os.path.exists(str(img_paths[2])) and not img_inserted[2]:
                doc.add_picture(str(img_paths[2]), width=Inches(4.5))
                p_img = doc.paragraphs[-1]
                p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
                img_inserted[2] = True
            doc.add_paragraph()  # Add spacing
            continue
        
        # Italic ending (starts with *)
        if line.startswith('*') and line.endswith('*'):
            p = doc.add_paragraph()
            run = p.add_run(line)
            run.italic = True
            run.font.size = Pt(10)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            continue
        
        # Regular paragraph
        p = doc.add_paragraph()
        run = p.add_run(line)
        para_count += 1
        
        # Insert image 2 at around 1/3 through content
        if para_count == 25 and not img_inserted[1] and img_paths[1] and os.path.exists(str(img_paths[1])):
            doc.add_picture(str(img_paths[1]), width=Inches(4.5))
            p_img = doc.paragraphs[-1]
            p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
            img_inserted[1] = True
    
    # Final check - if image 3 not inserted yet
    if not img_inserted[2] and img_paths[2] and os.path.exists(str(img_paths[2])):
        doc.add_paragraph()
        doc.add_picture(str(img_paths[2]), width=Inches(4.5))
        p_img = doc.paragraphs[-1]
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        img_inserted[2] = True
    
    doc.save(str(output_path))
    print(f"  Created: {output_path.name} ({os.path.getsize(str(output_path))} bytes)")
    print(f"  Images: {img_inserted}")
    return img_inserted

def main():
    results = []
    for md_file, theme, date in ARTICLES:
        md_path = DESKTOP_DIR / md_file
        if not md_path.exists():
            print(f"  SKIP: {md_file} not found")
            continue
        
        img_dir = BASE_DIR / f"{theme}_插图"
        img_paths = [
            img_dir / "插图1_开头.jpg",
            img_dir / "插图2_中间.jpg",
            img_dir / "插图3_结尾.jpg",
        ]
        
        output_name = f"头条_{theme}_{date}_v3_最终版.docx"
        output_path = DESKTOP_DIR / output_name
        
        print(f"Processing: {md_file}")
        inserted = create_docx(md_path, output_path, img_paths)
        results.append({
            "md": md_file,
            "output": output_name,
            "images": inserted
        })
    
    print("\n=== Summary ===")
    for r in results:
        status = "OK" if all(r["images"]) else f"MISSING: {[i+1 for i,v in enumerate(r['images']) if not v]}"
        print(f"  {r['output']}: {status}")
    
    return results

if __name__ == "__main__":
    main()
