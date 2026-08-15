#!/usr/bin/env python3
"""Create a minimal .docx from a markdown text file + optional image, using zipfile."""
import zipfile
import os
import sys
from xml.sax.saxutils import escape

def markdown_to_docx_xml(text):
    """Convert simple markdown to Word XML paragraphs."""
    paragraphs = []
    for line in text.strip().split('\n'):
        line = line.rstrip()
        if not line:
            paragraphs.append(('<w:p><w:r><w:rPr><w:sz w:val="24"/></w:rPr><w:t xml:space="preserve"> </w:t></w:r></w:p>', False))
            continue
        stripped = line.lstrip()
        indent_level = len(line) - len(stripped)
        
        # Heading detection
        if stripped.startswith('## '):
            text = stripped[3:]
            xml = f'<w:p><w:pPr><w:pStyle w:val="Heading2"/></w:pPr><w:r><w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>'
            paragraphs.append((xml, False))
        elif stripped.startswith('# '):
            text = stripped[2:]
            xml = f'<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>'
            paragraphs.append((xml, False))
        elif stripped.startswith('**') and stripped.endswith('**'):
            text = stripped.strip('*')
            xml = f'<w:p><w:r><w:rPr><w:b/><w:sz w:val="24"/></w:rPr><w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>'
            paragraphs.append((xml, False))
        elif stripped.startswith('> '):
            text = stripped[2:]
            xml = f'<w:p><w:pPr><w:ind w:left="720"/><w:rPr><w:i/><w:color w:val="808080"/></w:rPr></w:pPr><w:r><w:rPr><w:i/><w:color w:val="808080"/><w:sz w:val="22"/></w:rPr><w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>'
            paragraphs.append((xml, False))
        else:
            xml = f'<w:p><w:r><w:rPr><w:sz w:val="24"/></w:rPr><w:t xml:space="preserve">{escape(line)}</w:t></w:r></w:p>'
            paragraphs.append((xml, False))
    
    return '\n'.join(xml for xml, _ in paragraphs)

def create_docx(md_path, output_path, image_path=None):
    """Create a .docx from a markdown file."""
    with open(md_path, 'r', encoding='utf-8') as f:
        md_text = f.read()
    
    body_xml = markdown_to_docx_xml(md_text)
    
    # If image is provided, add it after the first heading
    has_image = False
    if image_path and os.path.exists(image_path):
        has_image = True
        import base64
        with open(image_path, 'rb') as f:
            img_data = f.read()
        img_b64 = base64.b64encode(img_data).decode('ascii')
        img_ext = os.path.splitext(image_path)[1].lower()
        content_type = 'image/jpeg' if img_ext in ('.jpg', '.jpeg') else 'image/png'
        img_rid = 'rId1'
        
        # Add image after first paragraph
        first_para_end = body_xml.find('</w:p>')
        if first_para_end > 0:
            insert_pos = first_para_end + 6  # after </w:p>
            img_xml = f'<w:p><w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="4572000" cy="6096000"/><wp:effectExtent l="0" t="0" r="0" b="0"/><wp:docPr id="1" name="Picture 1"/><wp:cNvGraphicFramePr><a:graphicFrameLocks xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" noChangeAspect="1"/></wp:cNvGraphicFramePr><a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:nvPicPr><pic:cNvPr id="0" name="Picture 1"/><pic:cNvPicPr/></pic:nvPicPr><pic:blipFill><a:blip r:embed="{img_rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill><pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="4572000" cy="6096000"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic></w:r></w:p>'
            body_xml = body_xml[:insert_pos] + img_xml + body_xml[insert_pos:]

    # Build document XML
    doc_xml = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
            xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
            xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
            xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"
            xmlns:wp15="http://schemas.microsoft.com/office/drawing/2012/wordprocessingDrawing">
  <w:body>
    {body_xml}
    <w:sectPr><w:pgSz w:w="11906" w:h="16838"/></w:sectPr>
  </w:body>
</w:document>'''

    styles_xml = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:style w:type="paragraph" w:styleId="Normal">
    <w:name w:val="Normal"/>
    <w:rPr><w:sz w:val="24"/><w:rFonts w:ascii="SimSun" w:eastAsia="SimSun"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading1">
    <w:name w:val="heading 1"/>
    <w:pPr><w:spacing w:before="360" w:after="200"/></w:pPr>
    <w:rPr><w:b/><w:sz w:val="36"/><w:color w:val="333333"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading2">
    <w:name w:val="heading 2"/>
    <w:pPr><w:spacing w:before="240" w:after="120"/></w:pPr>
    <w:rPr><w:b/><w:sz w:val="28"/><w:color w:val="555555"/></w:rPr>
  </w:style>
</w:styles>'''

    rels_xml = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/image1.jpg"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>'''

    content_types_xml = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Default Extension="jpg" ContentType="image/jpeg"/>
  <Default Extension="png" ContentType="image/png"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
</Types>'''

    # Build the zip
    with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', content_types_xml)
        z.writestr('word/document.xml', doc_xml.encode('utf-8'))
        z.writestr('word/styles.xml', styles_xml.encode('utf-8'))
        z.writestr('word/_rels/document.xml.rels', rels_xml.encode('utf-8'))
        if has_image:
            z.writestr('word/media/image1.jpg', img_data)
    
    return output_path

if __name__ == '__main__':
    md_file = sys.argv[1]
    out_file = sys.argv[2]
    img_file = sys.argv[3] if len(sys.argv) > 3 else None
    result = create_docx(md_file, out_file, img_file)
    print(f'OK ({os.path.getsize(result)} bytes)')
