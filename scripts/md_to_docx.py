#!/usr/bin/env python3
"""Markdown + images → .docx（纯 zipfile，无 python-docx）"""
import zipfile, os, re, shutil
from xml.sax.saxutils import escape

def md_to_docx(md_path, output_path, img_dir):
    md_text = open(md_path, encoding='utf-8').read()
    
    # 收集图片
    img_tags = re.findall(r'!\[.*?\]\((.*?)\)', md_text)
    img_map = {}
    for idx, img_path in enumerate(img_tags, 1):
        full_path = os.path.join(img_dir, img_path)
        if os.path.exists(full_path):
            ext = os.path.splitext(full_path)[1].lower()
            img_map[f'image{idx}'] = {'path': full_path, 'ext': ext}
    
    # 构建 word/document.xml
    lines = md_text.split('\n')
    doc_parts = []
    img_counter = 0
    
    for line in lines:
        # 图片
        img_match = re.match(r'!\[.*?\]\((.*?)\)', line)
        if img_match:
            img_counter += 1
            rId = f'rId{img_counter}'
            doc_parts.append(f'<w:p><w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="4572000" cy="3048000"/><wp:effectExtent l="0" t="0" r="0" b="0"/><wp:docPr id="{img_counter}" name="Image{img_counter}"/><a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic><pic:nvPicPr><pic:cNvPr id="{img_counter}" name="Image{img_counter}"/><pic:cNvPicPr/></pic:nvPicPr><pic:blipFill><a:blip r:embed="{rId}"/></pic:blipFill><pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="4572000" cy="3048000"/></a:xfrm><a:prstGeom prst="rect"/></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>')
            continue
        
        # 标题
        h_match = re.match(r'^#{1,3}\s+(.+)$', line)
        if h_match:
            text = h_match.group(1)
            level = len(re.match(r'^#+', line).group())
            sizes = {1: '56', 2: '40', 3: '32'}
            doc_parts.append(f'<w:p><w:pPr><w:pStyle w:val="Heading{level}"/></w:pPr><w:r><w:rPr><w:sz w:val="{sizes[level]}"/><w:b/></w:rPr><w:t>{escape(text)}</w:t></w:r></w:p>')
            continue
        
        # 引用
        if line.startswith('> '):
            text = line[2:]
            doc_parts.append(f'<w:p><w:pPr><w:ind w:left="720"/><w:shd w:fill="F5F5F5"/></w:pPr><w:r><w:rPr><w:i/></w:rPr><w:t>{escape(text)}</w:t></w:r></w:p>')
            continue
        
        # 空行
        if not line.strip():
            doc_parts.append('<w:p/>')
            continue
        
        # 加粗
        text = re.sub(r'\*\*(.+?)\*\*', r'<w:r><w:rPr><w:b/></w:rPr><w:t>\1</w:t></w:r>', escape(line))
        # 普通段落
        if '<w:r' in text:
            doc_parts.append(f'<w:p>{text}</w:p>')
        else:
            doc_parts.append(f'<w:p><w:r><w:t>{escape(line)}</w:t></w:r></w:p>')
    
    doc_xml = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
            xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
            xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"
            xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">
<w:body>
{"".join(doc_parts)}
</w:body></w:document>'''
    
    # 构建 _rels/.rels
    rels_xml = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>'''
    
    # 构建 word/_rels/document.xml.rels
    doc_rels = []
    for idx in range(1, img_counter + 1):
        ext_map = {'.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.gif': 'image/gif'}
        content_type = ext_map.get(img_map[f'image{idx}']['ext'], 'image/png')
        doc_rels.append(f'<Relationship Id="rId{idx}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/image{idx}{img_map[f"image{idx}"]["ext"]}"/>')
    
    doc_rels_xml = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
{"".join(doc_rels)}
</Relationships>'''
    
    # styles.xml
    styles_xml = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:pPr><w:spacing w:before="360" w:after="120"/></w:pPr><w:rPr><w:sz w:val="56"/><w:b/><w:color w:val="222222"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:pPr><w:spacing w:before="240" w:after="80"/></w:pPr><w:rPr><w:sz w:val="40"/><w:b/><w:color w:val="333333"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading3"><w:name w:val="heading 3"/><w:pPr><w:spacing w:before="200" w:after="60"/></w:pPr><w:rPr><w:sz w:val="32"/><w:b/><w:color w:val="333333"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Normal"><w:name w:val="Normal"/><w:pPr><w:spacing w:line="360" w:after="120"/></w:pPr><w:rPr><w:sz w:val="24"/><w:color w:val="333333"/></w:rPr></w:style>
</w:styles>'''
    
    # [Content_Types].xml
    types_xml = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Default Extension="png" ContentType="image/png"/>
<Default Extension="jpg" ContentType="image/jpeg"/>
<Default Extension="jpeg" ContentType="image/jpeg"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
</Types>'''
    
    # 打包 docx
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', types_xml)
        z.writestr('_rels/.rels', rels_xml)
        z.writestr('word/document.xml', doc_xml)
        z.writestr('word/_rels/document.xml.rels', doc_rels_xml)
        z.writestr('word/styles.xml', styles_xml)
        for img_key, img_info in img_map.items():
            z.write(img_info['path'], f'word/media/{img_key}{img_info["ext"]}')
    
    print(f'  docx: {output_path}')
    return True

if __name__ == '__main__':
    import sys
    if len(sys.argv) >= 3:
        md_path = sys.argv[1]
        out_path = sys.argv[2]
        img_dir = sys.argv[3] if len(sys.argv) >= 4 else os.path.dirname(md_path)
        md_to_docx(md_path, out_path, img_dir)
    else:
        print('Usage: python3 md_to_docx.py <input.md> <output.docx> [image_base_dir]')
        sys.exit(1)
