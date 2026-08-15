#!/usr/bin/env python3
"""根据文章JSON生成docx，配图嵌入正文对应位置"""
import json, os, re, sys
from docx import Document
from docx.shared import Pt, RGBColor, Inches, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

# ─── 配置 ───
OUTPUT_DIR = "C:/Users/P15/AppData/Local/hermes/profiles/mingli/cache/daily_articles"
IMG_DIR = "C:/Users/P15/AppData/Local/hermes/profiles/mingli/cache/images"

def add_image_paragraph(doc, img_path, width_inches=6.0):
    """插入居中图片段落"""
    if not os.path.exists(img_path):
        # 图片不存在，插提示文字
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(f"📷 {os.path.basename(img_path)}")
        r.font.size = Pt(9)
        r.font.italic = True
        r.font.color.rgb = RGBColor(0x99, 0x99, 0x99)
        return

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    # 段前段后留间距
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(6)

    run = p.add_run()
    run.add_picture(img_path, width=Inches(width_inches))


def set_cell_shading(cell, color):
    """给表格单元格设置底色"""
    shading = OxmlElement('w:shd')
    shading.set(qn('w:val'), 'clear')
    shading.set(qn('w:color'), 'auto')
    shading.set(qn('w:fill'), color)
    cell._tc.get_or_add_tcPr().append(shading)


def gen_docx(json_path, output_path=None):
    """从JSON生成带嵌入图片的docx"""

    # 读取文章数据
    with open(json_path, encoding="utf-8") as f:
        data = json.load(f)

    article_text = data["article"]
    images = data.get("images", [])
    today_str = data.get("date", "").replace("-", "")

    # 如果没有给输出路径，自动生成
    if output_path is None:
        output_path = os.path.join(OUTPUT_DIR, f"{today_str}.docx")

    doc = Document()

    # ─── 页面设置 ───
    section = doc.sections[0]
    section.page_width = Emu(11906000)   # A4
    section.page_height = Emu(16838000)

    # ─── 默认样式 ───
    style = doc.styles["Normal"]
    style.font.name = "微软雅黑"
    style.font.size = Pt(11)
    style.paragraph_format.line_spacing = 1.5
    style.paragraph_format.space_after = Pt(0)
    try:
        style.element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")
    except:
        pass

    # ─── 标题行 ───
    lines = article_text.strip().split("\n")
    title_text = ""
    body_lines = []

    # 优先找【】格式的标题
    found_title = False
    for i, line in enumerate(lines):
        ls = line.strip()
        if not ls:
            continue
        if "【" in ls and "】" in ls and "图" not in ls and "位置" not in ls:
            title_text = ls.replace("【", "").replace("】", "").strip()
            found_title = True
            # 跳过这个line，继续加剩余
            body_lines = lines[i+1:]
            break

    if not found_title:
        # 没有【】标题，第一行非空当标题
        for i, line in enumerate(lines):
            ls = line.strip()
            if not ls:
                body_lines.append("")
                continue
            title_text = ls
            body_lines = lines[i+1:]
            break

    # ─── 标题段落 ───
    if title_text:
        # 去掉【】但保留文字
        title_display = title_text.replace("【", "").replace("】", "")
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(6)
        r = p.add_run(title_display)
        r.font.size = Pt(18)
        r.font.bold = True
        r.font.color.rgb = RGBColor(0x1E, 0x3A, 0x5F)

    # ─── 将正文按【图N位置】拆分，或自动找断点 ───
    sections = []
    current_text = []
    img_index = 0

    # 先检查是否有图片标记
    full_body = "\n".join(body_lines)
    has_markers = bool(re.search(r'【图[123]位置】', full_body))

    if has_markers:
        # 按标记拆分
        for line in body_lines:
            match = re.search(r'【图([123])位置】', line)
            if match:
                if current_text:
                    sections.append(("text", "\n".join(current_text)))
                    current_text = []
                img_num = int(match.group(1)) - 1
                if img_num < len(images):
                    sections.append(("image", images[img_num]))
                rest = re.sub(r'【图[123]位置】', '', line).strip()
                if rest:
                    current_text.append(rest)
            else:
                current_text.append(line)
    else:
        # 没有标记 → 自动计算段落断点位置
        # 找自然段落（对话/空行/短行作为分段依据）
        paragraphs = []
        current_para = []
        for line in body_lines:
            line_s = line.strip()
            if not line_s:
                if current_para:
                    paragraphs.append("\n".join(current_para))
                    current_para = []
            else:
                current_para.append(line)
        if current_para:
            paragraphs.append("\n".join(current_para))

        if len(paragraphs) >= 3 and len(images) >= 3:
            # 前20%、50-70%、末20%各插一张
            idx1 = max(1, len(paragraphs) // 5)           # ~20%
            idx2 = max(idx1 + 1, len(paragraphs) * 2 // 3)  # ~66%
            idx3 = max(idx2 + 1, len(paragraphs) - 1)       # 倒数第二段

            insert_points = {0: idx1, 1: idx2, 2: idx3}
            for i, (sec_type, sec_content) in enumerate([("text", "\n".join(paragraphs[:idx1])),
                                                         ("image", images[0]),
                                                         ("text", "\n".join(paragraphs[idx1:idx2])),
                                                         ("image", images[1]),
                                                         ("text", "\n".join(paragraphs[idx2:idx3])),
                                                         ("image", images[2]),
                                                         ("text", "\n".join(paragraphs[idx3:]))]):
                if sec_type == "text" and sec_content.strip():
                    sections.append((sec_type, sec_content))
                elif sec_type == "image":
                    sections.append((sec_type, sec_content))
        elif len(images) > 0:
            # 段落太少或图片太少 → 图片全放末尾
            sections.append(("text", full_body))
            for img in images:
                sections.append(("image", img))
        else:
            sections.append(("text", full_body))

    if current_text:
        sections.append(("text", "\n".join(current_text)))

    # ─── 按顺序输出 ───
    for sec_type, sec_content in sections:
        if sec_type == "text":
            text_lines = sec_content.split("\n")
            for line in text_lines:
                line = line.strip()
                if not line:
                    # 空行段落
                    p = doc.add_paragraph("")
                    p.paragraph_format.font_size = Pt(8)
                    continue

                p = doc.add_paragraph(line)
                p.paragraph_format.first_line_indent = Pt(22)
                p.paragraph_format.line_spacing = 1.5

        elif sec_type == "image":
            add_image_paragraph(doc, sec_content, width_inches=5.5)

    # ─── 末尾落款 ───
    doc.add_paragraph("")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.paragraph_format.space_before = Pt(18)
    r = p.add_run("—— 荣浩说易 · 福运堂")
    r.font.size = Pt(10)
    r.font.color.rgb = RGBColor(0x66, 0x66, 0x66)
    try:
        r.font.name = "微软雅黑"
    except:
        pass

    # ─── 保存 ───
    doc.save(output_path)
    return output_path


# ═══ 主入口 ═══
if __name__ == "__main__":
    import datetime
    today = datetime.date.today().strftime("%Y%m%d")
    
    # 命令行参数：可指定日期
    if len(sys.argv) > 1:
        today = sys.argv[1]
    
    json_path = os.path.join(OUTPUT_DIR, f"{today}.json")
    if not os.path.exists(json_path):
        print(f"❌ JSON不存在: {json_path}")
        sys.exit(1)
    
    output = gen_docx(json_path)
    print(f"✅ DOCX生成成功: {output}")
    
    # 复制到桌面方便发微信
    desktop_docx = f"C:/Users/Public/Desktop/{today}_公众号文章.docx"
    try:
        import shutil
        shutil.copy2(output, desktop_docx)
        print(f"✅ 已复制到桌面: {desktop_docx}")
    except Exception as e:
        print(f"⚠️ 复制桌面失败: {e}")
