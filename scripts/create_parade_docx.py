#!/usr/bin/env python3
"""手动重建docx，正确插入3张图片（修复article_to_docx.py只插2图的bug）"""
import sys
from pathlib import Path
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import parse_xml

def create_docx_with_images(md_path, output_path, images):
    """创建带3张图的docx"""
    doc = Document()
    
    # 设置页面边距
    for section in doc.sections:
        section.top_margin = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin = Inches(1.2)
        section.right_margin = Inches(1.2)
    
    # 设置默认字体
    style = doc.styles['Normal']
    font = style.font
    font.name = 'SimSun'
    font.size = Pt(11)
    style.element.rPr.rFonts.set(qn('w:eastAsia'), 'SimSun')
    style.paragraph_format.line_spacing = 1.5
    
    # 读取markdown内容
    with open(md_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    img_idx = 0
    in_title = False
    inserted_imgs = set()
    
    for i, line in enumerate(lines):
        line = line.rstrip('\n')
        if not line.strip():
            continue
        
        # 标题行
        if line.startswith('# '):
            p = doc.add_paragraph()
            run = p.add_run(line[2:].strip())
            run.bold = True
            run.font.size = Pt(14)
            run.font.name = 'SimHei'
            run.element.rPr.rFonts.set(qn('w:eastAsia'), 'SimHei')
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            in_title = True
            continue
        
        # 分隔线
        if line.strip() == '---':
            doc.add_paragraph('─' * 40)
            continue
        
        # 粗体行
        if line.startswith('**') and line.endswith('**'):
            p = doc.add_paragraph()
            run = p.add_run(line.strip('*'))
            run.bold = True
            continue
        
        # 段落文字
        p = doc.add_paragraph(line.strip())
        
        # 在特定位置插入图片（第3段、第10段、倒数第3段附近）
        if img_idx < len(images) and i not in inserted_imgs:
            img_path = images[img_idx]
            if Path(img_path).exists():
                # 先加一个空段落作为图片容器
                img_p = doc.add_paragraph()
                img_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                doc.add_picture(img_path, width=Inches(5.0))
                print(f"✅ 插入图片：{Path(img_path).name}")
                img_idx += 1
                inserted_imgs.add(i)
        
        # 空段落处理
        if not line.strip():
            doc.add_paragraph()
    
    # 如果图片未全部插入，追加到末尾
    while img_idx < len(images):
        img_path = images[img_idx]
        if Path(img_path).exists():
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            doc.add_picture(img_path, width=Inches(5.0))
            print(f"✅ 追加图片：{Path(img_path).name}")
            img_idx += 1
    
    # 保存
    doc.save(output_path)
    size = output_path.stat().st_size
    print(f"\n✅ DOCX已保存：{output_path} ({size // 1024}KB)")
    return output_path

if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("用法: python create_parade_docx.py <md_path> <output_path> <img1> <img2> <img3>")
        sys.exit(1)
    
    md_path = Path(sys.argv[1])
    output_path = Path(sys.argv[2])
    images = sys.argv[3:6]
    
    create_docx_with_images(md_path, output_path, images)
