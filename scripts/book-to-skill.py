#!/usr/bin/env python3
"""
book-to-skill — 将文档转换为 Hermes Skill 格式

功能：
  1. 扫描文档目录（支持 .md, .pdf, .docx, .epub）
  2. 提取结构和框架
  3. 生成 SKILL.md + chapters/ + glossary.md + patterns.md + cheatsheet.md

用法：
  python book-to-skill.py <输入目录或文件> [--output <输出目录>] [--dry-run]
  
示例：
  python book-to-skill.py "E:/课程/知识库/01_爆款文案/" --dry-run
  python book-to-skill.py "E:/课程/知识库/SOPs/" --output "C:/Users/P15/AppData/Local/hermes/skills/"
"""

import os
import sys
import re
import json
import argparse
from pathlib import Path
from datetime import datetime
from collections import defaultdict

# ============ 配置 ============

HERMES_SKILLS_DIR = Path.home() / "AppData" / "Local" / "hermes" / "skills"

# 支持的文件扩展名
SUPPORTED_EXTENSIONS = {
    ".md", ".markdown", ".txt",
    ".pdf", ".docx", ".epub",
    ".html", ".htm",
}

# 跳过模式
SKIP_PATTERNS = {
    "lockdown_record", "公众号收集", "图片及视频", "图片标注",
    "图片索引", "日报_", "知识库全文", "临时", "backup",
}


# ============ 文本提取 ============

def extract_md_text(file_path):
    """提取 Markdown 文本"""
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            return f.read()
    except Exception as e:
        return None


def extract_pdf_text(file_path):
    """提取 PDF 文本（尝试多种方法）"""
    # 方法1: PyMuPDF (fitz)
    try:
        import fitz
        doc = fitz.open(file_path)
        text_parts = []
        for page in doc:
            text = page.get_text()
            if text.strip():
                text_parts.append(text)
        doc.close()
        if text_parts:
            return "\n\n".join(text_parts)
    except ImportError:
        pass
    except Exception:
        pass
    
    # 方法2: pdfplumber
    try:
        import pdfplumber
        with pdfplumber.open(file_path) as pdf:
            text_parts = []
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    text_parts.append(text)
            if text_parts:
                return "\n\n".join(text_parts)
    except ImportError:
        pass
    except Exception:
        pass
    
    # 方法3: pdftotext
    try:
        import subprocess
        result = subprocess.run(
            ["pdftotext", "-layout", file_path, "-"],
            capture_output=True, text=True, timeout=60
        )
        if result.returncode == 0 and result.stdout and result.stdout.strip():
            return result.stdout
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass
    except Exception:
        pass
    
    return None


def extract_docx_text(file_path):
    """提取 Word 文档文本"""
    try:
        from docx import Document
        doc = Document(file_path)
        return "\n\n".join([p.text for p in doc.paragraphs])
    except ImportError:
        return None
    except Exception:
        return None


def extract_text(file_path):
    """根据文件类型提取文本"""
    ext = Path(file_path).suffix.lower()
    
    if ext in ['.md', '.markdown', '.txt']:
        return extract_md_text(file_path)
    elif ext == '.pdf':
        return extract_pdf_text(file_path)
    elif ext == '.docx':
        return extract_docx_text(file_path)
    else:
        return None


# ============ 结构分析 ============

def analyze_structure(text, filename):
    """分析文档结构"""
    lines = text.split('\n')
    
    # 提取标题层级
    headings = []
    current_title = ""
    sections = []
    current_section_lines = []
    
    for line in lines:
        # 检测标题
        if line.startswith('# '):
            if current_title and current_section_lines:
                sections.append((current_title, '\n'.join(current_section_lines)))
            current_title = line[2:].strip()
            current_section_lines = [line]
        elif line.startswith('## '):
            if current_section_lines and not any(l.startswith('#') for l in current_section_lines):
                # 子标题作为新节
                if current_section_lines:
                    sections.append((" ".join(l.strip() for l in current_section_lines[:3]), current_section_lines))
                current_title = line[3:].strip()
                current_section_lines = [line]
            else:
                current_section_lines.append(line)
        elif line.startswith('### '):
            current_section_lines.append(line)
        else:
            if current_section_lines:
                current_section_lines.append(line)
    
    # 添加最后一节
    if current_title and current_section_lines:
        sections.append((current_title, '\n'.join(current_section_lines)))
    
    # 如果没有明确章节，整个文档作为一节
    if not sections and current_title:
        sections = [(current_title, text)]
    elif not sections:
        sections = [("<untitled>", text[:1000])]
    
    # 提取框架/原则
    frameworks = extract_frameworks(text)
    
    # 提取反模式
    anti_patterns = extract_anti_patterns(text)
    
    # 提取术语
    glossary = extract_glossary(text)
    
    return {
        'title': current_title or filename,
        'sections': sections,
        'frameworks': frameworks,
        'anti_patterns': anti_patterns,
        'glossary': glossary,
        'word_count': len(text.split()),
        'token_estimate': len(text) // 4,
    }


def extract_frameworks(text):
    """提取框架和原则"""
    frameworks = []
    
    # 模式1: 明确标记的框架
    patterns = [
        r'框架[:：]\s*(.+)',
        r'原则[:：]\s*(.+)',
        r'方法论[:：]\s*(.+)',
        r'Step\s*\d+[:：]?\s*(.+)',
        r'步骤\s*\d+[:：]?\s*(.+)',
    ]
    
    for pattern in patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        frameworks.extend(matches[:10])
    
    # 去重
    seen = set()
    unique_frameworks = []
    for f in frameworks:
        if f not in seen and len(f) > 5:
            seen.add(f)
            unique_frameworks.append(f.strip())
    
    return unique_frameworks[:20]


def extract_anti_patterns(text):
    """提取反模式"""
    anti_patterns = []
    
    # 常见反模式标记
    patterns = [
        r'(?:反模式|避免|不要|错误做法|禁忌|雷区)[:：]?\s*([^\n]{10,100})',
        r'(?:切记|注意|小心)[：:]\s*([^\n]{10,100})',
    ]
    
    for pattern in patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        anti_patterns.extend(matches)
    
    return [ap.strip() for ap in anti_patterns[:15]]


def extract_glossary(text, max_terms=30):
    """提取术语表"""
    glossary = {}
    
    # 模式1: **术语** — 定义
    pat1 = r'\*\*([^*]{2,40})\*\*[—:：]\s*([^\n]{10,200})'
    for m in re.finditer(pat1, text):
        term = m.group(1).strip()
        defn = m.group(2).strip()
        if len(term) > 2 and len(defn) > 5:
            glossary[term] = defn
    
    # 模式2: 术语：定义（行内）
    pat2 = r'([A-Za-z\u4e00-\u9fa5]{2,20})[：:]\s*([^\n,，。；;]{10,100})(?=[\n\r]|$)'
    for m in re.finditer(pat2, text):
        term = m.group(1).strip()
        defn = m.group(2).strip()
        if term not in glossary and len(defn) > 5:
            glossary[term] = defn
    
    # 限制数量
    return dict(list(glossary.items())[:max_terms])


# ============ Skill 生成 ============

def generate_skill_name(source_path, source_name):
    """生成 Skill 名称"""
    # 清理文件名
    name = Path(source_path).stem if Path(source_path).exists() else source_name
    name = name.lower().replace(' ', '-').replace('_', '-')
    name = re.sub(r'[^a-z0-9\-]', '', name)
    name = name.strip('-')
    return name or 'knowledge-base'


def create_skill_structure(analysis, skill_name, output_dir, dry_run=False):
    """创建 Skill 目录结构"""
    output_dir = Path(output_dir) / skill_name
    if dry_run:
        print(f"  📁 [DRY RUN] 不会写入: {output_dir}")
        return str(output_dir)
    
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # 1. 生成 SKILL.md
    skill_md = generate_skill_md(analysis, output_dir)
    
    # 2. 生成章节文件
    chapters_dir = output_dir / "chapters"
    chapters_dir.mkdir(exist_ok=True)
    generate_chapters(analysis['sections'], chapters_dir)
    
    # 3. 生成术语表
    generate_glossary(analysis['glossary'], output_dir)
    
    # 4. 生成模式清单
    generate_patterns(analysis['frameworks'], analysis['anti_patterns'], output_dir)
    
    # 5. 生成速查表
    generate_cheatsheet(analysis, output_dir)
    
    # 统计
    files = list(output_dir.rglob("*"))
    total_size = sum(f.stat().st_size for f in files if f.is_file())
    
    return str(output_dir)


def generate_skill_md(analysis, output_dir):
    """生成 SKILL.md"""
    title = analysis['title']
    sections = analysis['sections']
    
    # 构建章节索引
    chapters_index = []
    for i, (sec_title, _) in enumerate(sections, 1):
        slug = sec_title.lower().replace(' ', '-').replace('(', '').replace(')', '')
        slug = re.sub(r'[^a-z0-9\-]', '', slug).strip('-')
        if not slug:
            slug = f"section{i}"
        chapters_index.append(f"| [ch{i}](chapters/ch{i}-{slug}.md) | {sec_title} | |")
    
    # 核心内容预览
    preview = sections[0][1][:500] if sections else "暂无内容"
    
    skill_content = f"""---
name: {analysis['skill_name']}
description: {title} — 从知识库提取的结构化 Skill。用于查询框架、原则、操作步骤。
---

# {title}

> 生成时间: {datetime.now().strftime('%Y-%m-%d')}
> 词数: {analysis['word_count']} | Token估计: ~{analysis['token_estimate']:,}

## 核心框架

{chr(10).join(f'- {fw}' for fw in analysis['frameworks'][:10])}

## 反模式（需避免）

{chr(10).join(f'- ⚠️ {ap}' for ap in analysis['anti_patterns'][:5]) if analysis['anti_patterns'] else '（暂无）'}

## 章节索引

| # | 章节 | 内容 |
|---|------|------|
"""
    for line in chapters_index:
        skill_content += line + "\n"
    
    skill_content += f"""
## 如何使用

1. **阅读 SKILL.md** — 了解核心框架和章节索引
2. **按需加载章节** — 根据问题找到对应章节文件
3. **查看术语表** — glossary.md 提供关键概念解释
4. **参考速查表** — cheatsheet.md 提供快速参考

## 关联文件

- [chapters/](chapters/) — 按章节拆分的详细内容
- [glossary.md](glossary.md) — 术语表
- [patterns.md](patterns.md) — 框架与反模式
- [cheatsheet.md](cheatsheet.md) — 速查表

---
*此 Skill 由 book-to-skill 自动生成*
"""
    
    (output_dir / "SKILL.md").write_text(skill_content, encoding='utf-8')
    return skill_content


def generate_chapters(sections, chapters_dir):
    """生成章节文件"""
    for i, (title, content) in enumerate(sections, 1):
        slug = title.lower().replace(' ', '-').replace('(', '').replace(')', '')
        slug = re.sub(r'[^a-z0-9\-]', '', slug).strip('-')
        if not slug:
            slug = f"section{i}"
        
        chapter_content = f"# {title}\n\n{content}"
        (chapters_dir / f"ch{i}-{slug}.md").write_text(chapter_content, encoding='utf-8')


def generate_glossary(glossary, output_dir):
    """生成术语表"""
    content = "# 术语表\n\n"
    if glossary:
        for term, defn in sorted(glossary.items()):
            content += f"- **{term}** — {defn}\n"
    else:
        content += "（暂无结构化术语定义）\n"
    
    (output_dir / "glossary.md").write_text(content, encoding='utf-8')


def generate_patterns(frameworks, anti_patterns, output_dir):
    """生成模式清单"""
    content = "# 模式清单\n\n"
    
    content += "## 框架与原则\n\n"
    if frameworks:
        for fw in frameworks[:15]:
            content += f"- {fw}\n"
    else:
        content += "（暂无提取到框架）\n"
    
    content += "\n## 反模式\n\n"
    if anti_patterns:
        for ap in anti_patterns[:10]:
            content += f"- ⚠️ {ap}\n"
    else:
        content += "（暂无提取到反模式）\n"
    
    (output_dir / "patterns.md").write_text(content, encoding='utf-8')


def generate_cheatsheet(analysis, output_dir):
    """生成速查表"""
    content = "# 速查表\n\n"
    
    content += "## 快速导航\n\n"
    for i, (title, _) in enumerate(analysis['sections'][:10], 1):
        content += f"{i}. {title}\n"
    
    content += "\n## 关键框架\n\n"
    for fw in analysis['frameworks'][:10]:
        content += f"- {fw}\n"
    
    content += "\n## 注意事项\n\n"
    for ap in analysis['anti_patterns'][:5]:
        content += f"- ⚠️ {ap}\n"
    
    (output_dir / "cheatsheet.md").write_text(content, encoding='utf-8')


# ============ 主流程 ============

def process_document(doc_path, output_dir, dry_run=False):
    """处理单个文档"""
    doc_path = Path(doc_path)
    if not doc_path.exists():
        print(f"  ❌ 文件不存在: {doc_path}")
        return None
    
    print(f"\n  📄 处理: {doc_path.name}")
    
    # 提取文本
    print(f"  🔍 步骤1: 提取文本...")
    text = extract_text(doc_path)
    if not text:
        print(f"  ❌ 无法提取文本")
        return None
    
    print(f"  ✅ 提取成功: {len(text)} 字符, {len(text.split())} 词")
    
    # 分析结构
    print(f"  🔍 步骤2: 分析结构...")
    skill_name = generate_skill_name(doc_path, doc_path.stem)
    analysis = analyze_structure(text, doc_path.name)
    analysis['skill_name'] = skill_name
    
    print(f"  ✅ 发现 {len(analysis['sections'])} 个章节, {len(analysis['frameworks'])} 个框架")
    
    # 生成 Skill
    print(f"  💾 步骤3: 生成 Skill...")
    output_path = create_skill_structure(analysis, skill_name, output_dir, dry_run)
    
    if dry_run:
        print(f"  🧪 [DRY RUN] 预览完成")
    else:
        print(f"  ✅ 已生成: {output_path}")
    
    return {
        'skill_name': skill_name,
        'output_path': output_path,
        'sections': len(analysis['sections']),
        'word_count': analysis['word_count'],
        'token_estimate': analysis['token_estimate'],
    }


def main():
    parser = argparse.ArgumentParser(
        description='book-to-skill: 将文档转换为 Hermes Skill 格式',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python book-to-skill.py "E:/课程/知识库/01_爆款文案/"
  python book-to-skill.py "E:/课程/知识库/SOPs/" --dry-run
  python book-to-skill.py "E:/课程/知识库/01_爆款文案/某SOP.md" --output "C:/Users/P15/skills/"
        """
    )
    parser.add_argument('input', nargs='+', help='输入目录或文件')
    parser.add_argument('--output', default=str(HERMES_SKILLS_DIR),
                        help=f'输出目录 (默认: {HERMES_SKILLS_DIR})')
    parser.add_argument('--dry-run', action='store_true', help='只预览，不写入')
    
    args = parser.parse_args()
    
    print("=" * 60)
    print("book-to-skill 自动化流水线")
    print("=" * 60)
    
    results = []
    
    for input_path in args.input:
        input_p = Path(input_path)
        print(f"\n📂 处理: {input_path}")
        
        if input_p.is_file():
            # 单个文件
            result = process_document(input_p, args.output, args.dry_run)
            if result:
                results.append(result)
        
        elif input_p.is_dir():
            # 目录递归
            count = 0
            for ext in SUPPORTED_EXTENSIONS:
                for f in input_p.rglob(f"*{ext}"):
                    # 跳过
                    skip = False
                    for pattern in SKIP_PATTERNS:
                        if pattern in f.name or pattern in str(f.parent):
                            skip = True
                            break
                    if skip:
                        continue
                    
                    result = process_document(f, args.output, args.dry_run)
                    if result:
                        results.append(result)
                    count += 1
            
            if count == 0:
                print(f"  ⚠️  没有支持的文档")
        
        else:
            print(f"  ⚠️  路径不存在: {input_path}")
    
    # 汇总
    print("\n" + "=" * 60)
    print("📊 汇总:")
    print(f"  处理成功: {len(results)} 个文档")
    for r in results[:10]:
        status = "[DRY RUN]" if args.dry_run else "✅"
        print(f"  {status} {r['skill_name']}: {r['sections']} 章节, ~{r['token_estimate']:,} tokens")
    
    if len(results) > 10:
        print(f"  ... 还有 {len(results) - 10} 个")
    
    print("=" * 60)
    
    return results


if __name__ == "__main__":
    main()
