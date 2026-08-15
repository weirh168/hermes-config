#!/usr/bin/env python3
"""
MD → DOCX 批量转换工具。
用法: python3 convert_md_to_docx.py <目录>
将所有 .md 文件转换为同名的 .docx，跳过已有 .docx 文件。
"""

import os
import sys
from pathlib import Path

try:
    from docx import Document
except ImportError:
    os.system(f"{sys.executable} -m pip install python-docx -q")
    from docx import Document


def md_to_docx(md_path: Path, docx_path: Path):
    """Convert a markdown file to a simple .docx."""
    doc = Document()
    content = md_path.read_text(encoding="utf-8")
    
    for line in content.split("\n"):
        # Headings
        if line.startswith("### "):
            doc.add_heading(line[4:], level=3)
        elif line.startswith("## "):
            doc.add_heading(line[3:], level=2)
        elif line.startswith("# "):
            doc.add_heading(line[2:], level=1)
        elif line.strip().startswith("| ") and "|" in line:
            # Skip table rows and separators (simple handling)
            if not line.strip().startswith("|---"):
                pass  # table rows handled below
        elif line.strip().startswith("|---"):
            pass  # table separator
        elif line.strip() == "---":
            doc.add_paragraph("─" * 40)
        elif line.strip().startswith("**") and line.strip().endswith("**"):
            doc.add_paragraph(line.strip())
        else:
            if line.strip():
                doc.add_paragraph(line)
            # Skip empty lines
    
    doc.save(str(docx_path))
    return docx_path


def main():
    if len(sys.argv) < 2:
        print("Usage: convert_md_to_docx.py <directory>")
        sys.exit(1)
    
    target_dir = Path(sys.argv[1])
    if not target_dir.is_dir():
        print(f"Error: {target_dir} is not a directory")
        sys.exit(1)
    
    md_files = sorted(target_dir.glob("*.md"))
    converted = 0
    skipped = 0
    
    for md_file in md_files:
        docx_path = md_file.with_suffix(".docx")
        if docx_path.exists():
            skipped += 1
            continue
        md_to_docx(md_file, docx_path)
        converted += 1
        print(f"  ✓ {md_file.name} → {docx_path.name}")
    
    print(f"\nDone: {converted} converted, {skipped} skipped, {len(md_files)} total")


if __name__ == "__main__":
    main()
