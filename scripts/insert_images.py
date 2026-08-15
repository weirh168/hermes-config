#!/usr/bin/env python3
"""
在文章的段落间插入图片引用 + 直接嵌入到 DOCX（不依赖 md2docx）
用法: python insert_images.py <article_name>
"""
import sys, os, re, subprocess
from docx import Document
from docx.shared import Inches, Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH

KB_BASE = "E:/课程/酸菜知识库"


def insert_images_into_md(md_path, img_dir):
    """在 Markdown 段落间插入图片引用文本"""
    if not os.path.exists(md_path):
        print(f"❌ 文章不存在: {md_path}")
        return False, []

    with open(md_path, encoding="utf-8") as f:
        lines = f.readlines()

    # 找段落分界点
    insert_points = []
    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("## ") or stripped.startswith("### "):
            insert_points.append(i + 1)
        elif stripped == "" and i > 0 and i < len(lines) - 1:
            nxt = lines[i + 1].strip()
            if nxt and not nxt.startswith("!["):
                insert_points.append(i + 1)

    insert_points = sorted(set(insert_points))
    if insert_points and insert_points[0] < 2:
        insert_points = insert_points[1:]

    # 获取图片文件
    img_exts = ["png", "jpg", "jpeg", "webp"]
    available = sorted([f for f in os.listdir(img_dir)
                        if f.split(".")[-1].lower() in img_exts])
    count = min(len(available), 3)
    step = max(1, len(insert_points) // count) if insert_points and count else 1
    chosen = insert_points[::step][:count] if insert_points else []

    for idx, pos in reversed(list(enumerate(chosen[:count]))):
        if idx < len(available):
            img_file = available[idx]
            img_rel = os.path.join("images", os.path.basename(img_dir), img_file).replace("\\", "/")
            img_md = f"\n![图{idx+1}]({img_rel})\n"
            lines.insert(pos, img_md)

    with open(md_path, "w", encoding="utf-8") as f:
        f.writelines(lines)

    used = [os.path.join(img_dir, available[i]) for i in range(count)]
    print(f"✅ 已插入 {count} 张图片引用到文章")
    return True, used


def build_docx_with_images(md_path, img_paths, output_path):
    """直接用 python-docx 生成 DOCX（嵌入图片）"""
    with open(md_path, encoding="utf-8") as f:
        text = f.read()

    doc = Document()
    # 默认字体
    style = doc.styles['Normal']
    style.font.name = '宋体'
    style.font.size = Pt(11)
    style.paragraph_format.line_spacing = 1.5

    lines = text.split("\n")
    img_idx = 0

    for line in lines:
        stripped = line.strip()

        # 跳过 markdown 图片引用行（实际图片已用 docx 嵌入）
        if stripped.startswith("!["):
            if img_idx < len(img_paths):
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = p.add_run()
                run.add_picture(img_paths[img_idx], width=Inches(4.5))
                # 图注
                cap = doc.add_paragraph()
                cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
                cap.style = doc.styles['Normal']
                cap_run = cap.add_run(f"图{img_idx+1}")
                cap_run.font.size = Pt(9)
                cap_run.font.color.rgb = None
                img_idx += 1
            continue

        # 标题
        if stripped.startswith("## "):
            doc.add_heading(stripped[3:], level=2)
            continue
        if stripped.startswith("### "):
            doc.add_heading(stripped[4:], level=3)
            continue

        # 普通段落
        if stripped:
            doc.add_paragraph(stripped)
        else:
            doc.add_paragraph("")  # 空行

    import tempfile, shutil
    tmp_path = os.path.join(tempfile.gettempdir(), os.path.basename(output_path))
    doc.save(tmp_path)
    # 复制到目标（WPS 可能锁旧文件，先存 /tmp 再复制）
    try:
        shutil.copy2(tmp_path, output_path)
    except PermissionError:
        output_path = tmp_path  # 用 /tmp 的版本
    # 检查文件大小以确认图片嵌入
    size_kb = os.path.getsize(output_path) / 1024
    print(f"💾 输出: {output_path} ({size_kb:.0f}KB, {img_idx}张图)")
    return True


def open_in_wps(docx_path):
    """调 open_wps.py 打开"""
    r = subprocess.run(
        [sys.executable, "C:/Users/P15/AppData/Local/hermes/scripts/open_wps.py", docx_path],
        capture_output=True, text=True, timeout=15
    )
    print(r.stdout.strip())
    if r.returncode != 0:
        print(f"⚠️ WPS 打开失败: {r.stderr[:200]}")
        return False
    return True


def main():
    if len(sys.argv) < 2:
        print("用法: python insert_images.py <article_name> [--check-result <json_file>]")
        print("       --check-result: Kimi 视觉检查结果JSON（只插入通过的图片）")
        sys.exit(1)

    article_name = sys.argv[1]
    check_json = None
    if "--check-result" in sys.argv:
        idx = sys.argv.index("--check-result")
        if idx + 1 < len(sys.argv):
            check_json = sys.argv[idx + 1]

    md_path = os.path.join(KB_BASE, f"{article_name}.md")

    if not os.path.exists(md_path):
        import glob
        files = glob.glob(f"{KB_BASE}/**/{article_name}.md", recursive=True)
        if files:
            md_path = files[0]
        else:
            print(f"❌ 找不到文章: {article_name}.md")
            sys.exit(1)

    img_dir = os.path.join(KB_BASE, "images", article_name)
    if not os.path.isdir(img_dir):
        print(f"⚠️ 图片目录不存在: {img_dir}，跳过插图")
        sys.exit(0)

    # 如果传了检查结果，只取通过的图片
    if check_json:
        if not os.path.exists(check_json):
            print("⚠️ 视觉检查结果不存在，使用全部图片")
        else:
            with open(check_json) as f:
                check_data = json.load(f)
            if "error" in check_data:
                print(f"⚠️ 视觉检查失败 ({check_data['error']})，使用全部图片")
            else:
                passed_files = {r["file"] for r in check_data.get("results", [])
                                if r.get("verdict") == "PASS"}
                if not passed_files:
                    print("⚠️ 所有图片均未通过视觉检查，跳过插图")
                    sys.exit(0)
                # 只保留通过的图片
                all_files = set(os.listdir(img_dir))
                for fname in list(all_files):
                    if fname not in passed_files:
                        os.remove(os.path.join(img_dir, fname))
                print(f"🔍 视觉检查通过: {len(passed_files)}/{check_data.get('total', 0)} 张")

    # 插图片引用到 MD
    ok, img_paths = insert_images_into_md(md_path, img_dir)

    # 直接生成带图的 DOCX
    docx_path = md_path.replace(".md", "_带图.docx")
    build_docx_with_images(md_path, img_paths, docx_path)

    # 打开 WPS
    open_in_wps(docx_path)
    print(f"\n✅ 已完成: {docx_path}")


if __name__ == "__main__":
    main()
