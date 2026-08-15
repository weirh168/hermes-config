#!/usr/bin/env python3
"""Insert images at specified paragraph positions into a .docx."""
import sys, os, re
from docx import Document
from docx.shared import Pt, Inches, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn, nsdecls
from docx.oxml import parse_xml

def insert_images(md_path, output_path, img_positions):
    """Create docx from markdown and insert images at specified paragraph indices."""
    doc = Document()
    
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
    
    for level in [1, 2]:
        hs = doc.styles[f'Heading {level}']
        hf = hs.font
        hf.name = 'SimSun'
        hf.bold = True
        hf.color.rgb = RGBColor(0x33, 0x33, 0x33)
        hs.element.rPr.rFonts.set(qn('w:eastAsia'), 'SimSun')
    
    with open(md_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    # First pass: collect paragraph elements
    paragraphs = []
    
    for line in lines:
        line = line.rstrip()
        stripped = line.strip()
        
        if not stripped:
            continue
        
        # IMG marker - will be handled in second pass
        if stripped.startswith('<!--IMG') and stripped.endswith('-->'):
            # Extract image index
            m = re.search(r'<!--IMG(\d+)-->', stripped)
            if m:
                paragraphs.append(('img', int(m.group(1))))
            continue
        
        if stripped.startswith('# ') and not stripped.startswith('## '):
            text = stripped[2:]
            paragraphs.append(('h1', text))
        elif stripped.startswith('## '):
            text = stripped[3:]
            paragraphs.append(('h2', text))
        elif stripped.startswith('> '):
            text = stripped[2:]
            paragraphs.append(('quote', text))
        elif stripped.startswith('---') or stripped.startswith('***'):
            paragraphs.append(('hr', ''))
        elif '|' in stripped and stripped.count('|') >= 3:
            paragraphs.append(('skip', ''))  # skip raw table rows
        else:
            paragraphs.append(('p', stripped))
    
    # Second pass: build doc with images
    img_inserted = [False, False, False]
    
    for ptype, content in paragraphs:
        if ptype == 'img':
            idx = content
            if 0 <= idx-1 < len(img_positions):
                img_path = img_positions[idx-1]
                if os.path.exists(img_path):
                    doc.add_picture(img_path, width=Inches(4.2))
                    p = doc.paragraphs[-1]
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    img_inserted[idx-1] = True
            continue
        
        if ptype == 'h1':
            p = doc.add_heading(content, level=1)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif ptype == 'h2':
            doc.add_heading(content, level=2)
        elif ptype == 'quote':
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.4)
            p.paragraph_format.right_indent = Inches(0.4)
            run = p.add_run(content)
            run.italic = True
            run.font.color.rgb = RGBColor(0x66, 0x66, 0x66)
            run.font.size = Pt(10)
        elif ptype == 'hr':
            doc.add_paragraph('─' * 40)
        elif ptype == 'p':
            p = doc.add_paragraph()
            # Handle bold markers
            parts = re.split(r'(\*\*[^*]+\*\*)', content)
            for part in parts:
                if part.startswith('**') and part.endswith('**'):
                    run = p.add_run(part[2:-2])
                    run.bold = True
                elif part.strip():
                    run = p.add_run(part)
    
    doc.save(output_path)
    print(f'OK ({os.path.getsize(output_path)} bytes) - images: {img_inserted}')

if __name__ == '__main__':
    md_file = sys.argv[1]
    out_file = sys.argv[2]
    images = sys.argv[3:]
    insert_images(md_file, out_file, images)
