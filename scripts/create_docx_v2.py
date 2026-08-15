#!/usr/bin/env python3
"""Convert markdown to .docx using python-docx with table support."""
import sys, os, re
from docx import Document
from docx.shared import Pt, Inches, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn, nsdecls
from docx.oxml import parse_xml

def md_to_docx(md_path, output_path, image_path=None):
    doc = Document()
    
    # Page margins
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
    
    # Heading styles
    for level in [1, 2]:
        hs = doc.styles[f'Heading {level}']
        hf = hs.font
        hf.name = 'SimSun'
        hf.bold = True
        hf.color.rgb = RGBColor(0x33, 0x33, 0x33)
        hs.element.rPr.rFonts.set(qn('w:eastAsia'), 'SimSun')
    
    with open(md_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    i = 0
    img_added = False
    in_table = False
    table_buffer = []
    
    while i < len(lines):
        line = lines[i].rstrip()
        stripped = line.strip()
        
        # Detect table start
        if '|' in stripped and stripped.count('|') >= 3:
            cells = [c.strip() for c in stripped.split('|') if c.strip()]
            if len(cells) >= 2:
                # Check if next line is a separator
                is_header = False
                if i + 1 < len(lines):
                    next_line = lines[i + 1].strip()
                    if '---' in next_line and '|' in next_line:
                        is_header = True
                
                if is_header:
                    # It's a proper table with header
                    in_table = True
                    table_buffer = [stripped]
                    i += 1  # skip |:---:| line
                    if i < len(lines):
                        lines[i]  # separator line
                    i += 1
                    # Collect all table rows
                    while i < len(lines):
                        row_line = lines[i].strip()
                        if '|' in row_line and row_line.count('|') >= 3:
                            table_buffer.append(row_line)
                            i += 1
                        else:
                            break
                    
                    # Render table
                    if len(table_buffer) >= 2:
                        # Parse table
                        header_cells = [c.strip() for c in table_buffer[0].split('|') if c.strip()]
                        data_rows = []
                        for row_line in table_buffer[1:]:
                            row_cells = [c.strip() for c in row_line.split('|') if c.strip()]
                            if row_cells:
                                data_rows.append(row_cells)
                        
                        if data_rows:
                            num_cols = len(header_cells)
                            table = doc.add_table(rows=len(data_rows) + 1, cols=num_cols)
                            table.style = 'Table Grid'
                            
                            # Header row
                            for j, cell_text in enumerate(header_cells):
                                cell = table.rows[0].cells[j]
                                cell.text = cell_text
                                for paragraph in cell.paragraphs:
                                    for run in paragraph.runs:
                                        run.bold = True
                                        run.font.size = Pt(10)
                                    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                                # Gray background
                                shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="D9D9D9"/>')
                                cell._tc.get_or_add_tcPr().append(shading)
                            
                            # Data rows
                            for r_idx, row_cells in enumerate(data_rows):
                                for c_idx, cell_text in enumerate(row_cells):
                                    if c_idx < num_cols:
                                        cell = table.rows[r_idx + 1].cells[c_idx]
                                        cell.text = cell_text
                                        for paragraph in cell.paragraphs:
                                            for run in paragraph.runs:
                                                run.font.size = Pt(10)
                                            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    
                    in_table = False
                    table_buffer = []
                    continue
                else:
                    # Single-row table (like the 2-col key-info tables)
                    pass
        
        # Skip separator lines
        if stripped.startswith('---') and len(stripped) >= 3:
            # Check it's not a heading underline or table separator
            if i > 0 and not lines[i-1].strip().startswith('|'):
                doc.add_paragraph('─' * 40)
            i += 1
            continue
        
        # Empty line
        if not stripped:
            i += 1
            continue
        
        # Heading 1
        if stripped.startswith('# ') and not stripped.startswith('## '):
            text = stripped[2:]
            p = doc.add_heading(text, level=1)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            # Add image after first heading
            if image_path and os.path.exists(image_path) and not img_added:
                doc.add_picture(image_path, width=Inches(4.0))
                last_p = doc.paragraphs[-1]
                last_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                img_added = True
            i += 1
            continue
        
        # Heading 2
        if stripped.startswith('## '):
            text = stripped[3:]
            doc.add_heading(text, level=2)
            i += 1
            continue
        
        # Blockquote
        if stripped.startswith('> '):
            text = stripped[2:]
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.4)
            p.paragraph_format.right_indent = Inches(0.4)
            run = p.add_run(text)
            run.italic = True
            run.font.color.rgb = RGBColor(0x66, 0x66, 0x66)
            run.font.size = Pt(10)
            i += 1
            continue
        
        # Small table (2-col info tables like 信息|古人怎么看|对应人生)
        if '|' in stripped and stripped.count('|') >= 2:
            cells = [c.strip() for c in stripped.split('|') if c.strip()]
            if len(cells) >= 2 and len(cells) <= 6:
                # Check next lines for continuation
                table_rows_data = [cells]
                ni = i + 1
                while ni < len(lines):
                    nl = lines[ni].strip()
                    if '|' in nl and nl.count('|') >= 2:
                        nc = [c.strip() for c in nl.split('|') if c.strip()]
                        if len(nc) == len(cells):
                            table_rows_data.append(nc)
                            ni += 1
                        else:
                            break
                    else:
                        break
                
                if len(table_rows_data) >= 2:
                    num_cols = len(cells)
                    table = doc.add_table(rows=len(table_rows_data), cols=num_cols)
                    table.style = 'Table Grid'
                    
                    # Header row styling
                    for j in range(num_cols):
                        cell = table.rows[0].cells[j]
                        cell.text = table_rows_data[0][j]
                        for paragraph in cell.paragraphs:
                            for run in paragraph.runs:
                                run.bold = True
                                run.font.size = Pt(9)
                            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                        shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="D9D9D9"/>')
                        cell._tc.get_or_add_tcPr().append(shading)
                    
                    for r_idx in range(1, len(table_rows_data)):
                        for c_idx in range(num_cols):
                            if c_idx < num_cols:
                                cell = table.rows[r_idx].cells[c_idx]
                                cell.text = table_rows_data[r_idx][c_idx]
                                for paragraph in cell.paragraphs:
                                    for run in paragraph.runs:
                                        run.font.size = Pt(9)
                    
                    i = ni
                    continue
        
        # Regular paragraph with bold markers
        text = stripped
        p = doc.add_paragraph()
        parts = re.split(r'(\*\*[^*]+\*\*)', text)
        for part in parts:
            if part.startswith('**') and part.endswith('**'):
                run = p.add_run(part[2:-2])
                run.bold = True
            elif part.strip():
                run = p.add_run(part)
        
        i += 1
    
    doc.save(output_path)
    print(f'OK ({os.path.getsize(output_path)} bytes)')

if __name__ == '__main__':
    md_file = sys.argv[1]
    out_file = sys.argv[2]
    img_file = sys.argv[3] if len(sys.argv) > 3 else None
    md_to_docx(md_file, out_file, img_file)
