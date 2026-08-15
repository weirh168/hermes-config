#!/usr/bin/env python3
"""
MD→DOCX 转换器：Markdown文章 + 嵌入图片 → WPS直接打开

用法:
  python md2docx.py 文章.md                          # 转换并输出同名.docx
  python md2docx.py 文章.md --open                    # 转换后用WPS打开
  python md2docx.py 文章.md -o 输出.docx --open       # 指定输出+打开
  python md2docx.py 文章.md --img-dir F:/风水图片      # 指定图片根目录
"""
import zipfile, re, os, sys, argparse, base64, hashlib
from pathlib import Path
from datetime import datetime
import subprocess

# ========== WSL→Windows 路径映射 ==========
WSL_TO_WIN = {
    "C:/": "C:/",
    "D:/": "D:/",
    "E:/": "E:/",
    "F:/": "F:/",
}

def wsl_to_win(path_str):
    """将WSL路径转为Windows绝对路径"""
    for wsl_prefix, win_prefix in WSL_TO_WIN.items():
        if path_str.startswith(wsl_prefix):
            return win_prefix + path_str[len(wsl_prefix):]
    # 相对路径保持不变
    return path_str

def find_image(wsl_path, fallback_dirs=None):
    """查找图片文件，支持WSL路径和fallback目录"""
    # 直接路径
    if os.path.exists(wsl_path):
        return wsl_path

    # 尝试Windows路径映射
    for wsl_p, win_p in WSL_TO_WIN.items():
        if wsl_path.startswith(win_p):
            mapped = wsl_p + wsl_path[len(win_p):]
            if os.path.exists(mapped):
                return mapped

    # fallback目录中搜索文件名
    if fallback_dirs:
        fname = Path(wsl_path).name
        for d in fallback_dirs:
            for ext in ('', '.png', '.jpg', '.jpeg', '.webp', '.gif'):
                candidate = os.path.join(d, fname + ext)
                if os.path.exists(candidate):
                    return candidate
                # 递归搜索1层
                try:
                    for sub in Path(d).iterdir():
                        if sub.is_dir():
                            c2 = sub / (fname + ext)
                            if c2.exists():
                                return str(c2)
                except:
                    pass

    return None

# ========== OOXML 构建 ==========

def escape_xml(text):
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")

def px_to_emu(px, dpi=96):
    """像素→EMU (English Metric Units)"""
    return int(px * 914400 / dpi)

def md_to_docx_paragraphs(md_text, img_dirs=None):
    """
    解析Markdown，返回 (paragraphs_xml, images_data)
    images_data: [(image_id, filename, ext, bytes)]
    """
    lines = md_text.split("\n")
    paragraphs = []
    images = []
    img_counter = 0

    i = 0
    while i < len(lines):
        line = lines[i].rstrip()

        # 空行
        if not line.strip():
            paragraphs.append('<w:p><w:pPr><w:spacing w:after="120"/></w:pPr></w:p>')
            i += 1
            continue

        # 标题
        heading_match = re.match(r'^(#{1,6})\s+(.+)$', line)
        if heading_match:
            level = len(heading_match.group(1))
            text = escape_xml(heading_match.group(2))
            paragraphs.append(
                f'<w:p><w:pPr><w:pStyle w:val="Heading{level}"/></w:pPr>'
                f'<w:r><w:t>{text}</w:t></w:r></w:p>'
            )
            i += 1
            continue

        # 图片 ![alt](path)
        img_match = re.match(r'^!\[(.*?)\]\((.*?)\)$', line)
        if img_match:
            alt = img_match.group(1)
            img_path_raw = img_match.group(2)
            # 去掉路径中的尖括号
            img_path_raw = img_path_raw.strip('<>')

            # 查找图片
            actual_path = find_image(img_path_raw, img_dirs)

            if actual_path and os.path.getsize(actual_path) < 15 * 1024 * 1024:
                img_id = f"rId{img_counter + 100}"
                ext = Path(actual_path).suffix.lower().lstrip('.')
                if ext == 'jpg':
                    ext = 'jpeg'

                with open(actual_path, 'rb') as f:
                    img_data = f.read()

                # 获取图片尺寸（用python快速读头）
                try:
                    if ext in ('png',):
                        import struct
                        w = int.from_bytes(img_data[16:20], 'big')
                        h = int.from_bytes(img_data[20:24], 'big')
                    elif ext in ('jpeg',):
                        # JPEG尺寸解析
                        pos = 2
                        while pos < len(img_data):
                            if img_data[pos] != 0xFF:
                                break
                            marker = img_data[pos + 1]
                            if marker in (0xC0, 0xC2):
                                h = int.from_bytes(img_data[pos+5:pos+7], 'big')
                                w = int.from_bytes(img_data[pos+7:pos+9], 'big')
                                break
                            pos += 2 + int.from_bytes(img_data[pos+2:pos+4], 'big')
                        else:
                            w, h = 400, 300
                    else:
                        w, h = 400, 300
                except:
                    w, h = 400, 300

                # 限制最大尺寸
                max_px = 600
                if w > max_px:
                    scale = max_px / w
                    w = max_px
                    h = int(h * scale)

                emu_w = px_to_emu(w)
                emu_h = px_to_emu(h)

                images.append((img_id, f"image{img_counter + 1}.{ext}", f"image/{ext}", img_data))
                img_counter += 1

                paragraphs.append(
                    f'<w:p><w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0">'
                    f'<wp:extent cx="{emu_w}" cy="{emu_h}"/>'
                    f'<wp:docPr id="{img_counter}" name="{escape_xml(alt or "图片")}"/>'
                    f'<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
                    f'<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
                    f'<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
                    f'<pic:nvPicPr><pic:cNvPr id="0" name="{escape_xml(alt or "图片")}"/>'
                    f'<pic:cNvPicPr/></pic:nvPicPr>'
                    f'<pic:blipFill><a:blip r:embed="{img_id}"/>'
                    f'<a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
                    f'<pic:spPr><a:xfrm><a:off x="0" y="0"/>'
                    f'<a:ext cx="{emu_w}" cy="{emu_h}"/></a:xfrm>'
                    f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>'
                    f'</pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>'
                )
            else:
                # 图片不存在，显示占位文本
                paragraphs.append(
                    f'<w:p><w:r><w:rPr><w:color w:val="999999"/></w:rPr>'
                    f'<w:t>[图片未找到: {escape_xml(img_path_raw)}]</w:t></w:r></w:p>'
                )
            i += 1
            continue

        # 分隔线
        if re.match(r'^[-*_]{3,}\s*$', line):
            paragraphs.append(
                '<w:p><w:pPr><w:pBdr><w:bottom w:val="single" w:sz="6" w:space="1" w:color="auto"/></w:pBdr></w:pPr></w:p>'
            )
            i += 1
            continue

        # 表格 |
        if line.startswith('|') and line.endswith('|'):
            # 跳过表头分隔行
            if re.match(r'^\|[\s\-:|]+\|$', line):
                i += 1
                continue
            cells = [c.strip() for c in line.split('|')[1:-1]]
            row_xml = '<w:p><w:r>'
            for cell in cells:
                row_xml += f'<w:t xml:space="preserve">{escape_xml(cell)}  </w:t>'
            row_xml += '</w:r></w:p>'
            paragraphs.append(row_xml)
            i += 1
            continue

        # 列表
        list_match = re.match(r'^(\s*)[-*+]\s+(.+)$', line)
        if list_match:
            text = escape_xml(list_match.group(2))
            paragraphs.append(
                f'<w:p><w:pPr><w:ind w:left="420"/></w:pPr>'
                f'<w:r><w:t>• {text}</w:t></w:r></w:p>'
            )
            i += 1
            continue

        # 有序列表
        ol_match = re.match(r'^(\s*)\d+\.\s+(.+)$', line)
        if ol_match:
            text = escape_xml(ol_match.group(2))
            paragraphs.append(
                f'<w:p><w:pPr><w:ind w:left="420"/></w:pPr>'
                f'<w:r><w:t>{escape_xml(line.strip())}</w:t></w:r></w:p>'
            )
            i += 1
            continue

        # 普通段落（支持行内加粗和图片）
        para_runs = []
        # 处理行内图片
        inline_imgs = re.findall(r'!\[(.*?)\]\(([^)]+)\)', line)
        if inline_imgs:
            for alt, ipath in inline_imgs:
                line = line.replace(f'![{alt}]({ipath})', f'[图:{alt}]')

        # 处理 **加粗**
        parts = re.split(r'(\*\*.*?\*\*)', line)
        for part in parts:
            if part.startswith('**') and part.endswith('**'):
                para_runs.append(f'<w:r><w:rPr><w:b/></w:rPr><w:t xml:space="preserve">{escape_xml(part[2:-2])}</w:t></w:r>')
            else:
                if part.strip():
                    para_runs.append(f'<w:r><w:t xml:space="preserve">{escape_xml(part)}</w:t></w:r>')

        if para_runs:
            paragraphs.append(f'<w:p><w:pPr><w:spacing w:after="80"/></w:pPr>{"".join(para_runs)}</w:p>')

        i += 1

    return paragraphs, images

def build_docx(md_path, output_path, img_dirs=None):
    """构建完整DOCX文件"""
    md_text = Path(md_path).read_text(encoding='utf-8')
    title = Path(md_path).stem

    paragraphs, images = md_to_docx_paragraphs(md_text, img_dirs)

    # 构建Content_Types.xml
    content_types = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
                     '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
                     '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
                     '<Default Extension="xml" ContentType="application/xml"/>',
                     '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>']

    doc_rels = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">',
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>']

    rel_id = 1
    for img_id, img_name, img_type, _ in images:
        rel_id += 1
        content_types.append(f'<Default Extension="{img_name.split(".")[-1]}" ContentType="{img_type}"/>')
        doc_rels.append(f'<Relationship Id="{img_id}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{img_name}"/>')

    content_types.append('</Types>')
    doc_rels.append('</Relationships>')

    # Document XML
    doc_xml = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"',
        '  xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"',
        '  xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"',
        '  xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"',
        '  xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">',
        '<w:body>'
    ]
    doc_xml.extend(paragraphs)
    doc_xml.append('<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440"/></w:sectPr>')
    doc_xml.append('</w:body></w:document>')

    # 基本Styles
    styles_xml = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
<w:style w:type="paragraph" w:styleId="Normal"><w:name w:val="Normal"/>
<w:rPr><w:rFonts w:ascii="微软雅黑" w:hAnsi="微软雅黑" w:eastAsia="微软雅黑"/>
<w:sz w:val="24"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/>
<w:rPr><w:rFonts w:ascii="微软雅黑" w:hAnsi="微软雅黑" w:eastAsia="微软雅黑"/>
<w:b/><w:sz w:val="36"/><w:color w:val="1F4E79"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/>
<w:rPr><w:rFonts w:ascii="微软雅黑" w:hAnsi="微软雅黑" w:eastAsia="微软雅黑"/>
<w:b/><w:sz w:val="30"/><w:color w:val="2E75B6"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading3"><w:name w:val="heading 3"/>
<w:rPr><w:rFonts w:ascii="微软雅黑" w:hAnsi="微软雅黑" w:eastAsia="微软雅黑"/>
<w:b/><w:sz w:val="26"/><w:color w:val="2E75B6"/></w:rPr></w:style>
</w:styles>'''

    # 打包ZIP（先写临时文件再移动，避免Windows挂载盘权限问题）
    import tempfile, shutil
    tmp_fd, tmp_path = tempfile.mkstemp(suffix='.docx')
    os.close(tmp_fd)
    try:
        with zipfile.ZipFile(tmp_path, 'w', zipfile.ZIP_DEFLATED) as z:
            z.writestr('[Content_Types].xml', '\n'.join(content_types))
            z.writestr('_rels/.rels', '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>''')
            z.writestr('word/_rels/document.xml.rels', '\n'.join(doc_rels))
            z.writestr('word/document.xml', '\n'.join(doc_xml))
            z.writestr('word/styles.xml', styles_xml)

            for img_id, img_name, _, img_data in images:
                z.writestr(f'word/media/{img_name}', img_data)

        # 移动临时文件到目标位置
        try:
            if os.path.exists(output_path):
                os.remove(output_path)
            shutil.move(tmp_path, output_path)
        except PermissionError:
            # Windows挂载盘文件被WPS锁定 → 输出到~/Desktop
            fallback = os.path.expanduser(f"~/Desktop/{Path(output_path).name}")
            shutil.move(tmp_path, fallback)
            print(f"   ⚠️  原文件被锁定，已输出到桌面: {fallback}")
            # 标记实际输出路径
            global _actual_output
            _actual_output = fallback
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

    return len(images)

def open_in_wps(docx_path):
    """用WPS打开docx文件 — 自动找最新版本路径"""
    base = "C:/Program Files (x86)/Kingsoft/WPS Office"
    candidates = []

    # 顶层快捷
    top = os.path.join(base, "ksolaunch.exe")
    if os.path.exists(top):
        candidates.append(top)

    # 扫描版本号目录（取最新的）
    version_dirs = []
    try:
        for d in os.listdir(base):
            p = os.path.join(base, d, "office6", "ksolaunch.exe")
            if os.path.exists(p):
                candidates.append(p)
                version_dirs.append(d)
    except:
        pass

    if not candidates:
        print("   ⚠️  WPS未找到，无法自动打开")
        return False

    # 用第一个有效的（顶层优先，其次最新版号）
    wps_exe = candidates[0]
    print(f"   ℹ️  WPS路径: {wps_exe}")

    try:
        subprocess.Popen([wps_exe, docx_path])
        return True
    except Exception as e:
        print(f"   ⚠️  WPS打开失败: {e}")
        return False

def main():
    parser = argparse.ArgumentParser(description="MD→DOCX 图片嵌入转换")
    parser.add_argument("input", help="Markdown文件路径")
    parser.add_argument("-o", "--output", help="输出docx路径")
    parser.add_argument("--open", action="store_true", help="转换后用WPS打开")
    parser.add_argument("--img-dir", nargs="+", default=[
        "F:/风水/风水图片及视频",
        "E:/课程/国学风水知识库/图片及视频",
    ], help="图片搜索目录")
    args = parser.parse_args()

    in_path = Path(args.input)
    if not in_path.exists():
        print(f"❌ 文件不存在: {args.input}")
        sys.exit(1)

    if not args.output:
        args.output = str(in_path.with_suffix('.docx'))

    print(f"📝 转换: {args.input}")
    print(f"   图片目录: {len(args.img_dir)} 个")

    img_count = build_docx(args.input, args.output, args.img_dir)

    size_kb = os.path.getsize(args.output) / 1024
    print(f"💾 输出: {args.output} ({size_kb:.0f}KB, {img_count}张图)")

    if args.open:
        print("📂 正在用WPS打开...")
        if open_in_wps(args.output):
            print("   ✅ 已发送到WPS")
        else:
            win_path = wsl_to_win(args.output)
            print(f"   ⚠️  自动打开失败，手动路径: {win_path}")

if __name__ == "__main__":
    main()
