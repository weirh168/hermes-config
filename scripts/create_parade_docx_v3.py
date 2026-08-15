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
    content = f.read()

# 分割成段落
paragraphs = [p.strip() for p in content.split('\n') if p.strip()]

print(f"总段落数：{len(paragraphs)}")
for i, p in enumerate(paragraphs):
    print(f"  {i}: {p[:50]}...")

# 插入图片的位置（段落索引）
img_positions = {0: 0, 8: 1, 20: 2}  # 标题后、父亲醒来后、反思后
img_idx = 0

for i, para in enumerate(paragraphs):
    # 添加段落
    p = doc.add_paragraph(para)
    
    # 检查是否需要插入图片
    if i in img_positions and img_idx < len(images):
        img_path = images[img_idx]
        if Path(img_path).exists():
            # 添加空段落后插入图片
            img_p = doc.add_paragraph()
            img_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            doc.add_picture(img_path, width=Inches(5.0))
            print(f"✅ 插入图片：{Path(img_path).name} 在段落{i}后")
            img_idx += 1

# 保存
doc.save(output_path)
size = output_path.stat().st_size
print(f"\n✅ DOCX已保存：{output_path} ({size // 1024}KB)")
print(f"已插入 {img_idx} 张图片")
