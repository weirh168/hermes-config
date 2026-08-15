#!/usr/bin/env python3
"""生成头条文章docx，插图已存在则直接使用"""
import sys
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

md_path = Path(r"E:/输出文章/内容发布/头条_职场边界感_20260815_v4热点版.md")
docx_path = Path(r"C:/Users/P15/Desktop/浩说心语/头条_职场边界感_20260815_v4热点版_最终版.docx")

# 插图路径（已存在）
img_dir = Path(r"E:/输出文章/图片/职场边界感_插图")
img_paths = [
    img_dir / "插图1_开头.jpg",
    img_dir / "插图2_中间.jpg",
    img_dir / "插图3_结尾.jpg",
]

doc = Document()
# 设置默认字体
style = doc.styles['Normal']
style.font.name = '微软雅黑'
style.font.size = Pt(11)

# 读取markdown
text = md_path.read_text(encoding='utf-8')
lines = text.split('\n')

inserted_imgs = set()
for i, line in enumerate(lines):
    line = line.rstrip()
    if not line:
        doc.add_paragraph('')
        continue
    
    # 标题
    if line.startswith('# '):
        p = doc.add_heading(line[2:], level=1)
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    elif line.startswith('## '):
        doc.add_heading(line[3:], level=2)
    elif line.startswith('### '):
        doc.add_heading(line[4:], level=3)
    # 分隔线
    elif line.startswith('---'):
        doc.add_paragraph('')
    # 图片标记（跳过，手动插入）
    elif line.startswith('__IMG__:'):
        continue
    # 粗体
    elif line.startswith('**') and line.endswith('**'):
        p = doc.add_paragraph()
        run = p.add_run(line[2:-2])
        run.bold = True
    # 列表
    elif line.startswith('- ') or line.startswith('* '):
        p = doc.add_paragraph(line[2:], style='List Bullet')
    # 普通段落
    else:
        doc.add_paragraph(line)
    
    # 在特定位置插入图片（标题后、约40%处、约80%处）
    if line.startswith('# ') and len(inserted_imgs) == 0 and img_paths[0].exists():
        doc.add_picture(str(img_paths[0]), width=Inches(5.5))
        doc.add_paragraph('')
        inserted_imgs.add(img_paths[0])
    elif i > len(lines) * 0.35 and i < len(lines) * 0.45 and len(inserted_imgs) == 1 and img_paths[1].exists():
        doc.add_picture(str(img_paths[1]), width=Inches(5.5))
        doc.add_paragraph('')
        inserted_imgs.add(img_paths[1])
    elif i > len(lines) * 0.75 and img_paths[2].exists():
        doc.add_picture(str(img_paths[2]), width=Inches(5.5))
        doc.add_paragraph('')
        inserted_imgs.add(img_paths[2])

doc.save(str(docx_path))
print(f"✅ DOCX已生成: {docx_path}")
print(f"   插图数量: {len(inserted_imgs)}/3")
