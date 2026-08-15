#!/usr/bin/env python3
"""
book_to_skill_pipeline.py — book-to-skill 自动化流水线

流程：
  1. 扫描知识库目录，找到所有待处理的文档
  2. 用 book-to-skill extract.py 提取文本
  3. 手动/模板生成 Skill 文件（跳过 AI 生成，因为 API 不稳定）
  4. 输出到 ~/.hermes/skills/<skill-name>/

用法：
  python book_to_skill_pipeline.py <知识库目录> [--dry-run]
  python book_to_skill_pipeline.py E:/课程/国学风水知识库/
  python book_to_skill_pipeline.py E:/课程/知识库/04_自动抓取/ --dry-run

支持格式：.md .pdf .docx .epub
"""

import sys, os, json, shutil, subprocess
from pathlib import Path
from datetime import datetime

# ============ 配置 ============

HERMES_SKILLS_DIR = Path.home() / ".hermes" / "skills"
BOOK_SKILL_WORKDIR = Path("/tmp/book_skill_work")
SUPPORTED_EXTENSIONS = {
    ".md", ".markdown", ".pdf", ".docx", ".epub", ".html",
    ".txt", ".rtf", ".mobi", ".azw", ".azw3", ".xhtml",
}

# 跳过这些文件/目录
SKIP_PATTERNS = {
    "lockdown_record", "公众号收集", "图片及视频", "图片标注",
    "图片索引", "日报_", "知识库全文",
}

# ============ 核心函数 ============

def find_documents(kb_dir):
    """扫描知识库，找到所有待处理的文档"""
    kb_path = Path(kb_dir)
    if not kb_path.exists():
        print(f"❌ 目录不存在: {kb_dir}")
        return []
    
    documents = []
    for ext in SUPPORTED_EXTENSIONS:
        for f in kb_path.rglob(f"*{ext}"):
            # 跳过跳过模式
            skip = False
            for pattern in SKIP_PATTERNS:
                if pattern in f.name or pattern in str(f.parent):
                    skip = True
                    break
            if skip:
                continue
            documents.append(f)
    
    # 按目录分组
    grouped = {}
    for doc in documents:
        key = doc.parent.name
        grouped.setdefault(key, []).append(doc)
    
    return grouped

def extract_with_book_to_skill(doc_path):
    """用 book-to-skill extract.py 提取文本"""
    try:
        result = subprocess.run(
            ["book-to-skill", str(doc_path), "--mode", "text", "--install-missing", "no"],
            capture_output=True, text=True, timeout=60
        )
        if result.returncode == 0:
            # 读取提取结果
            meta_file = BOOK_SKILL_WORKDIR / "metadata.json"
            text_file = BOOK_SKILL_WORKDIR / "full_text.txt"
            if meta_file.exists() and text_file.exists():
                with open(meta_file) as f:
                    meta = json.load(f)
                with open(text_file) as f:
                    text = f.read()
                return {"success": True, "meta": meta, "text": text}
        return {"success": False, "error": result.stderr[:200]}
    except subprocess.TimeoutExpired:
        return {"success": False, "error": "timeout"}
    except Exception as e:
        return {"success": False, "error": str(e)[:200]}

def generate_skill_template(extracted_text, doc_name, doc_dir_name):
    """
    基于提取的文本，生成 Skill 文件模板。
    不依赖 AI，直接结构化输出。
    """
    # 清理文本（去掉 SOURCE 头部）
    if "\n===\nSOURCE:" in extracted_text:
        parts = extracted_text.split("\n===\nSOURCE:")
        clean_text = parts[-1] if len(parts) > 1 else extracted_text
    else:
        clean_text = extracted_text
    
    # 提取标题和章节
    lines = clean_text.strip().split('\n')
    title = ""
    sections = []
    current_section = []
    current_title = ""
    
    for line in lines:
        if line.startswith('# '):
            if current_title and current_section:
                sections.append((current_title, '\n'.join(current_section)))
            current_title = line[2:].strip()
            current_section = [line]
            if not title:
                title = current_title
        elif line.startswith('## '):
            if current_section:
                current_section.append(line)
        elif line.startswith('### '):
            if current_section:
                current_section.append(line)
        else:
            if current_section:
                current_section.append(line)
    
    if current_title and current_section:
        sections.append((current_title, '\n'.join(current_section)))
    
    # 如果没有章节，整篇作为一个章节
    if not sections and title:
        sections = [(title, clean_text)]
    
    # 生成 Skill 文件
    skill_name = doc_name.replace('.md', '').replace('.pdf', '').replace('.docx', '').replace('.epub', '').lower().replace(' ', '-')
    if '-' not in skill_name:
        skill_name = skill_name.replace('_', '-')
    
    # 确保 skill_name 是有效的 Python 标识符
    skill_name = ''.join(c if c.isalnum() or c == '-' else '-' for c in skill_name)
    skill_name = skill_name.strip('-')
    
    return skill_name, title, sections, clean_text

def write_skill_files(skill_name, title, sections, clean_text, output_dir):
    """写入 Skill 文件"""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # 1. SKILL.md
    chapters_index = []
    for i, (sec_title, _) in enumerate(sections, 1):
        slug = sec_title.lower().replace(' ', '-').replace('(', '').replace(')', '')
        slug = ''.join(c if c.isalnum() or c == '-' else '' for c in slug).strip('-')
        if not slug:
            slug = f"section{i}"
        chapters_index.append(f"| [ch{i}](chapters/ch{i}-{slug}.md) | {sec_title} | |")
    
    skill_md = f"""---
name: {skill_name}
description: {title} — 从知识库提取的结构化 Skill。用于风水学习、知识查询、内容参考。
---

# {title}

## 核心概念

{sections[0][1][:500] if sections else '暂无内容'}

## 章节索引

| # | Title | Key Concepts |
|---|-------|--------------|
"""
    for line in chapters_index:
        skill_md += line + "\n"
    
    skill_md += f"""
## 支持文件

- [chapters/](chapters/) — 按章节拆分的内容
- [glossary.md](glossary.md) — 术语表
- [patterns.md](patterns.md) — 模式合集
- [cheatsheet.md](cheatsheet.md) — 速查表
"""
    
    with open(output_dir / "SKILL.md", 'w', encoding='utf-8') as f:
        f.write(skill_md)
    
    # 2. chapters/
    chapters_dir = output_dir / "chapters"
    chapters_dir.mkdir(exist_ok=True)
    
    for i, (sec_title, content) in enumerate(sections, 1):
        slug = sec_title.lower().replace(' ', '-').replace('(', '').replace(')', '')
        slug = ''.join(c if c.isalnum() or c == '-' else '' for c in slug).strip('-')
        if not slug:
            slug = f"section{i}"
        
        chapter_file = chapters_dir / f"ch{i}-{slug}.md"
        with open(chapter_file, 'w', encoding='utf-8') as f:
            f.write(f"# {sec_title}\n\n{content}")
    
    # 3. glossary.md（从文本中提取术语定义）
    glossary_content = "# 术语表\n\n"
    # 提取格式：术语 — 定义（支持多种分隔符）
    import re
    # 提取格式：术语 — 定义 或 **术语**：定义 或 **术语：定义**
    import re
    definitions_found = []
    
    # 模式1: **术语** — 定义 或 **术语**：定义
    pat1 = r'\*\*([^*]{2,30})\*\*[—:：]\s*(.+?)(?=\n|$)'
    for m in re.finditer(pat1, clean_text, re.MULTILINE):
        term = m.group(1).strip()
        defn = m.group(2).strip()
        if len(term) > 2 and len(defn) > 3 and 'F:' not in defn and 'http' not in defn:
            definitions_found.append((term, defn))
    
    # 模式2: **术语：定义**（整个在 ** 里面）
    pat2 = r'\*\*([^*]{2,30})[：:]([^*]{2,50})\*\*'
    for m in re.finditer(pat2, clean_text):
        term = m.group(1).strip()
        defn = m.group(2).strip()
        if len(term) > 2 and len(defn) > 1 and defn not in ['打个比方']:
            definitions_found.append((term, defn))
    
    if definitions_found:
        for term, defn in definitions_found[:30]:
            glossary_content += f"- **{term}** — {defn}\n"
    else:
        glossary_content += "（暂无结构化术语定义，建议手动补充）\n"
    
    with open(output_dir / "glossary.md", 'w', encoding='utf-8') as f:
        f.write(glossary_content)
    
    # 4. patterns.md（从文本中提取表格和模式）
    patterns_content = "# 模式合集\n\n"
    # 提取 Markdown 表格
    table_pattern = r'\|(.+)\|\n\|[-\s|:]+\|\n((?:\|.+\|\n?)*)'
    tables = re.findall(table_pattern, clean_text)
    if tables:
        patterns_content += "## 对比表\n\n"
        for header, rows in tables[:5]:
            header_clean = re.sub(r'\*\*', '', header).strip()
            patterns_content += f"### {header_clean}\n\n"
            header_cell = re.sub(r'\*\*', '', header).strip()
            patterns_content += f"| {header_cell} |\n"
            patterns_content += "|:-----|"
            # 根据列数添加分隔符
            cols = len(header.strip().split('|')) - 2
            patterns_content += ":" + ":|:" * (cols - 2) + ":\n"
            for row in rows.strip().split('\n'):
                if row.strip().startswith('|') and not row.strip().startswith('|:'):
                    cells = [c.strip() for c in row.strip().strip('|').split('|')]
                    cells = [re.sub(r'\*\*', '', c) for c in cells]
                    patterns_content += "| " + " | ".join(cells) + " |\n"
            patterns_content += "\n"
    else:
        patterns_content += "（暂无结构化表格，建议手动补充）\n"
    
    with open(output_dir / "patterns.md", 'w', encoding='utf-8') as f:
        f.write(patterns_content)
    
    # 5. cheatsheet.md（提取要点和特征）
    cheatsheet_content = "# 速查表\n\n"
    if sections:
        cheatsheet_content += "## 章节要点\n\n"
        for i, (sec_title, content) in enumerate(sections[:10]):
            # 提取列表项（- **xxx** 或 1. xxx 或 **特征一**）
            bullet_points = []
            for line in content.split('\n'):
                line = line.strip()
                if line.startswith(('- ', '* ')) or re.match(r'^\d+\.\s', line) or re.match(r'^\*\*特征', line):
                    bullet_points.append(re.sub(r'^[-*\d.]+\s*', '', line))
            
            if bullet_points:
                cheatsheet_content += f"### {sec_title}\n\n"
                for bp in bullet_points[:8]:
                    bp = re.sub(r'\*\*', '', bp)
                    cheatsheet_content += f"- {bp}\n"
                cheatsheet_content += "\n"
    
    with open(output_dir / "cheatsheet.md", 'w', encoding='utf-8') as f:
        f.write(cheatsheet_content)
    
    return str(output_dir)

def process_document(doc_path, dry_run=False):
    """处理单个文档"""
    doc_name = doc_path.name
    doc_dir = doc_path.parent.name
    
    print(f"\n📄 处理: {doc_name}")
    
    # 步骤1: 提取文本
    print(f"  🔍 步骤1: 提取文本...")
    extracted = extract_with_book_to_skill(doc_path)
    if not extracted["success"]:
        print(f"  ❌ 提取失败: {extracted.get('error', 'unknown')}")
        return None
    
    print(f"  ✅ 提取成功: {extracted['meta'].get('words', 0)} 词")
    
    # 步骤2: 生成 Skill 模板
    print(f"  📝 步骤2: 生成 Skill 模板...")
    skill_name, title, sections, clean_text = generate_skill_template(
        extracted["text"], doc_name, doc_dir
    )
    
    # 步骤3: 写入文件
    print(f"  💾 步骤3: 写入 Skill 文件...")
    output_dir = HERMES_SKILLS_DIR / skill_name
    
    if dry_run:
        print(f"  🧪 [DRY RUN] 不会写入文件")
        print(f"  📁 目标目录: {output_dir}")
        print(f"  📑 章节数: {len(sections)}")
        print(f"  📊 文本大小: {len(clean_text)} chars")
        return {"skill_name": skill_name, "output_dir": str(output_dir), "sections": len(sections), "dry_run": True}
    
    # 写入文件
    write_skill_files(skill_name, title, sections, clean_text, output_dir)
    
    # 验证
    files = list(output_dir.rglob("*"))
    total_size = sum(f.stat().st_size for f in files if f.is_file())
    
    print(f"  ✅ 完成: {len(files)} 文件, {total_size} bytes")
    return {"skill_name": skill_name, "output_dir": str(output_dir), "sections": len(sections), "files": len(files)}

# ============ 主流程 ============

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="book-to-skill 自动化流水线")
    parser.add_argument("kb_dir", nargs="+", help="知识库目录或文件列表")
    parser.add_argument("--dry-run", action="store_true", help="只预览，不写入")
    parser.add_argument("--skill", help="只处理指定 skill 名称")
    
    args = parser.parse_args()
    
    print(f"{'='*60}")
    print(f"book-to-skill 自动化流水线")
    print(f"{'='*60}")
    
    # 处理所有输入（目录或文件）
    all_results = []
    for kb_dir in args.kb_dir:
        print(f"\n📂 处理: {kb_dir}")
        from pathlib import Path
        kb_path = Path(kb_dir)
        
        if kb_path.is_file():
            # 单个文件
            grouped = {kb_path.parent.name: [kb_path]}
        elif kb_path.is_dir():
            # 目录递归
            grouped = find_documents(str(kb_path))
        else:
            print(f"  ⚠️  跳过: 不存在")
            continue
        
        if not grouped:
            print(f"  ⚠️  没有支持的文档")
            continue
        
        for dir_name, docs in grouped.items():
            for doc in docs:
                result = process_document(doc, dry_run=args.dry_run)
                if result:
                    all_results.append(result)
    
    # 汇总
    print(f"\n{'='*60}")
    print(f"📊 汇总:")
    print(f"  处理成功: {len(all_results)}")
    for r in all_results:
        status = "[DRY RUN]" if r.get('dry_run') else "✅"
        print(f"  {status} {r['skill_name']}: {r['sections']} 章节")
    print(f"{'='*60}")

if __name__ == "__main__":
    main()
