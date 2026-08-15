#!/usr/bin/env python3
"""Convert markdown to .docx with multiple images at specific positions."""
import sys, os, re
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn, nsdecls
from docx.oxml import parse_xml

def md_to_docx(md_path, output_path, images=None):
    doc = Document()
    
    for section in doc.sections:
        section.top_margin = Cm(2.5)
        section.bottom_margin = Cm(2.5)
        section.left_margin = Cm(2.5)
        section.right_margin = Cm(2.5)
    
    style = doc.styles['Normal']
    font = style.font
    font.name = 'SimSun'
    font.size = Pt(11)
    style.element.rPr.rFonts.set(qn('w:eastAsia'), 'SimSun')
    style.paragraph_format.line_spacing = 1.5
    
    for level in [1, 2]:
        hs = doc.styles[f'Heading {level}']
        hf = hs.font
        hf.name = 'SimSun'
        hf.bold = True
        hf.color.rgb = RGBColor(0x33, 0x33, 0x33)
        hs.element.rPr.rFonts.set(qn('w:eastAsia'), 'SimSun')
    
    with open(md_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Split by section markers
    sections = re.split(r'(^|\n)## ', content, flags=re.MULTILINE)
    
    img_idx = 0
    first_section = True
    
    for i, sec in enumerate(sections):
        sec = sec.strip()
        if not sec:
            continue
        
        if first_section:
            # Process title + intro
            lines = sec.split('\n')
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                if line.startswith('# ') and not line.startswith('## '):
                    p = doc.add_heading(line[2:], level=1)
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    # Add first image
                    if images and img_idx < len(images) and os.path.exists(images[img_idx]):
                        doc.add_picture(images[img_idx], width=Inches(4.0))
                        doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
                        img_idx += 1
                elif line.startswith('---'):
                    doc.add_paragraph('─' * 40)
                elif line.startswith('**') and line.endswith('**'):
                    p = doc.add_paragraph()
                    run = p.add_run(line.strip('*'))
                    run.bold = True
                else:
                    doc.add_paragraph(line)
            first_section = False
            continue
        
        # Process each section (## heading)
        lines = sec.split('\n')
        section_title = lines[0].strip()
        if not section_title.startswith('#'):
            doc.add_paragraph('─' * 40)
        
        doc.add_heading(section_title.lstrip('#').strip(), level=2)
        
        # Add image after each section title
        if images and img_idx < len(images) and os.path.exists(images[img_idx]):
            doc.add_picture(images[img_idx], width=Inches(4.0))
            doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
            img_idx += 1
        
        for line in lines[1:]:
            line = line.strip()
            if not line:
                continue
            if line == '---':
                doc.add_paragraph('─' * 40)
            elif line.startswith('**') and line.endswith('**'):
                p = doc.add_paragraph()
                run = p.add_run(line.strip('*'))
                run.bold = True
            elif line.startswith('#') and not line.startswith('#'):
                continue
            else:
                doc.add_paragraph(line)
    
    doc.save(output_path)
    print(f'OK ({os.path.getsize(output_path)} bytes)')

from docx.shared import Cm

if __name__ == '__main__':
    md_file = sys.argv[1]
    out_file = sys.argv[2]
    images = sys.argv[3:] if len(sys.argv) > 3 else None
    md_to_docx(md_file, out_file, images)
