#!/usr/bin/env python3
"""手动重建docx - 父母养老主题 (3张图片正确插入)"""
import sys
from pathlib import Path
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

md_path = Path(r"C:/Users/P15/Desktop/浩说心语/头条_父母养老_v3.md")
output_path = Path(r"C:/Users/P15/Desktop/浩说心语/头条_父母养老_v3_最终版.docx")
images = [
    r"E:/输出文章/图片/父母养老_插图/插图1_开头.jpg",
    r"E:/输出文章/图片/父母养老_插图/插图2_中间.jpg",
    r"E:/输出文章/图片/父母养老_插图/插图3_结尾.jpg",
]

doc = Document()

# 设置字体
style = doc.styles['Normal']
font = style.font
font.name = 'SimSun'
font.size = Pt(11)
style.element.rPr.rFonts.set(qn('w:eastAsia'), 'SimSun')
style.paragraph_format.line_spacing = 1.5

# 读取markdown
with open(md_path, 'r', encoding='utf-8') as f:
    lines = f.readlines()

# 插入图片的段落索引（基于实际段落计数）
# 文章结构：标题 + 开头场景 + 医院 + 父亲醒来 + 陪护记录 + 出院 + 反思
img_positions = {1: 0, 10: 1, 25: 2}  # 标题后、父亲醒来后、反思段落后
img_idx = 0

for i, line in enumerate(lines):
    line = line.rstrip('\n')
    if not line.strip():
        continue
    
    # 标题
    if line.startswith('# '):
        p = doc.add_paragraph(line[2:].strip())
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in p.runs:
            run.bold = True
            run.font.size = Pt(14)
            run.font.name = 'SimHei'
            run.element.rPr.rFonts.set(qn('w:eastAsia'), 'SimHei')
        # 标题后插入第1张图
        if img_idx < len(images) and Path(images[img_idx]).exists():
            img_p = doc.add_paragraph()
            img_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            doc.add_picture(images[img_idx], width=Inches(5.0))
            print(f"✅ 插入图片：{Path(images[img_idx]).name}")
            img_idx += 1
        continue
    
    # 跳过分隔线
    if line.strip() == '---':
        continue
    
    # 添加段落
    p = doc.add_paragraph(line.strip())
    
    # 检查是否需要插入图片
    if i in img_positions and img_idx < len(images):
        img_path = images[img_idx]
        if Path(img_path).exists():
            img_p = doc.add_paragraph()
            img_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            doc.add_picture(img_path, width=Inches(5.0))
            print(f"✅ 插入图片：{Path(img_path).name}")
            img_idx += 1

# 保存
doc.save(output_path)
size = output_path.stat().st_size
print(f"\n✅ DOCX已保存：{output_path} ({size // 1024}KB)")
print(f"已插入 {img_idx} 张图片")
