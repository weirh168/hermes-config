#!/usr/bin/env python3
"""
Structured Knowledge Base Builder (book-to-skill 灵感)
把 PDF 拆解为结构化索引 + 章节文件，供 Hermes 工作流精准引用

用法:
  python pdf_to_kb.py /path/to/book.pdf           # 处理单本书
  python pdf_to_kb.py /path/to/folder/             # 处理整个文件夹
  python pdf_to_kb.py --list                       # 列出已处理的知识库
"""
import os, sys, re, json, hashlib
from pathlib import Path

# ── 配置 ──
KB_ROOT = "E:/课程/国学风水知识库"
CHAPTERS_DIR = "_chapters"  # 索引文件放 KB_ROOT 下，章节放子目录
INDEX_FILE = "INDEX.md"
GLOSSARY_FILE = "_glossary.md"
PATTERNS_FILE = "_patterns.md"

# ── PDF 解析 ──

def extract_text_from_pdf(pdf_path: str) -> str:
    """提取 PDF 文本，优先 pdfplumber"""
    import subprocess
    
    # 方法1: pdfplumber (纯 Python)
    try:
        import pdfplumber
        text = []
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                t = page.extract_text()
                if t:
                    text.append(t)
        if text and len("".join(text)) > 100:
            return "\n\n".join(text)
    except ImportError:
        pass
    
    # 方法2: pdftotext (最快)
    try:
        r = subprocess.run(
            ["pdftotext", pdf_path, "-", "-layout"],
            capture_output=True, text=True, timeout=60
        )
        if r.returncode == 0 and len(r.stdout) > 100:
            return r.stdout
    except FileNotFoundError:
        pass
    
    # 方法3: PyMuPDF
    try:
        import fitz
        doc = fitz.open(pdf_path)
        text = [page.get_text() for page in doc]
        doc.close()
        if any(len(t) > 50 for t in text):
            return "\n\n".join(text)
    except ImportError:
        pass
    
    return ""


def detect_chapters(text: str) -> list[dict]:
    """智能识别章节结构"""
    lines = text.split("\n")
    chapters = []
    current_chapter = None
    current_content = []
    chapter_num = 0
    
    # 常见的章节目录模式
    chapter_patterns = [
        re.compile(r'^第[一二三四五六七八九十百零\d]+[章节篇部讲课]'),  # 第一章
        re.compile(r'^Chapter\s+\d+', re.IGNORECASE),                   # Chapter 1
        re.compile(r'^\d+\.\d+\s+'),                                     # 1.1
        re.compile(r'^##\s+'),                                           # Markdown H2
        re.compile(r'^[A-Z][^.?!\n]{5,40}$'),                           # 短标题行
    ]
    
    for line in lines:
        line_stripped = line.strip()
        if not line_stripped:
            if current_chapter:
                current_content.append("")
            continue
        
        is_chapter = False
        for pat in chapter_patterns:
            if pat.search(line_stripped):
                is_chapter = True
                break
        
        # 额外: 短行(10-50字)且不含句号，可能是标题
        if not is_chapter and 5 <= len(line_stripped) <= 50 and "。" not in line_stripped and "，" not in line_stripped:
            # 检查是否以数字开头
            if re.match(r'^\d', line_stripped):
                is_chapter = True
        
        if is_chapter and current_chapter is not None:
            # 保存上一章
            chapters.append({
                "num": chapter_num,
                "title": current_chapter,
                "content": "\n".join(current_content).strip(),
                "word_count": len("".join(current_content))
            })
            chapter_num += 1
            current_chapter = line_stripped[:80]
            current_content = []
        elif is_chapter and current_chapter is None:
            current_chapter = line_stripped[:80]
            current_content = []
        else:
            if current_chapter:
                current_content.append(line_stripped)
    
    # 最后一章
    if current_chapter:
        chapters.append({
            "num": chapter_num,
            "title": current_chapter,
            "content": "\n".join(current_content).strip(),
            "word_count": len("".join(current_content))
        })
    
    return chapters


def extract_glossary(text: str) -> list[dict]:
    """使用 AI 提取关键术语"""
    # 用简单规则提取：加粗/引号内的术语、专业词
    terms = set()
    
    # 模式1: **术语** (Markdown 加粗)
    for m in re.finditer(r'\*\*([^*]{2,30}?)\*\*', text):
        terms.add(m.group(1).strip())
    
    # 模式2: 「术语」
    for m in re.finditer(r'[「『]([^』」]{2,20}?)[』」]', text):
        terms.add(m.group(1).strip())
    
    # 模式3: 引号内的专业词
    for m in re.finditer(r'[""]([^""]{2,25}?)[""]', text):
        t = m.group(1).strip()
        if len(t) >= 2 and not t.endswith(('的', '了', '是', '在', '有')):
            terms.add(t)
    
    # 按长度排序，取前50个
    sorted_terms = sorted(terms, key=len, reverse=True)[:50]
    
    return [{"term": t, "context": ""} for t in sorted_terms]


def extract_patterns(text: str) -> list[str]:
    """提取核心模式/方法论"""
    patterns = []
    lines = text.split("\n")
    
    for line in lines:
        s = line.strip()
        # 包含方法/原则/模式关键词
        if re.search(r'(方法|原则|原理|定律|公式|模式|步骤|流程|框架|模型)', s):
            if 10 <= len(s) <= 100:
                patterns.append(s)
    
    return patterns[:30]


def slugify(name: str) -> str:
    """中文友好的 slug"""
    name = re.sub(r'[^\u4e00-\u9fff\w\s-]', '', name)
    name = re.sub(r'[-\s]+', '-', name).strip('-')
    return name[:40]


def build_knowledge_base(pdf_path: str, force: bool = False) -> dict:
    """处理单本 PDF，构建知识库"""
    pdf_path = os.path.abspath(pdf_path)
    if not os.path.exists(pdf_path):
        return {"error": f"文件不存在: {pdf_path}"}
    
    filename = os.path.basename(pdf_path)
    name = os.path.splitext(filename)[0]
    slug = slugify(name)
    
    # 输出目录
    book_dir = os.path.join(KB_ROOT, slug)
    chapters_dir = os.path.join(book_dir, CHAPTERS_DIR)
    
    # 检查是否已处理
    index_path = os.path.join(book_dir, INDEX_FILE)
    if os.path.exists(index_path) and not force:
        return {"status": "skipped", "message": f"已存在: {index_path}", "slug": slug}
    
    print(f"📖 处理: {filename}")
    
    # 1. 提取文本
    print("  [1/4] 提取文本...")
    text = extract_text_from_pdf(pdf_path)
    if not text or len(text) < 200:
        return {"error": f"文本提取失败或内容太少 ({len(text)} chars)"}
    print(f"    提取 {len(text)} 字符")
    
    # 2. 识别章节
    print("  [2/4] 识别章节结构...")
    chapters = detect_chapters(text)
    print(f"    发现 {len(chapters)} 个章节")
    
    # 3. 提取术语和模式
    print("  [3/4] 提取术语和模式...")
    glossary = extract_glossary(text)
    patterns = extract_patterns(text)
    print(f"    术语: {len(glossary)}, 模式: {len(patterns)}")
    
    # 4. 写入文件
    print("  [4/4] 写入知识库...")
    os.makedirs(chapters_dir, exist_ok=True)
    
    # INDEX.md
    with open(os.path.join(book_dir, INDEX_FILE), "w", encoding="utf-8") as f:
        f.write(f"# {name}\n\n")
        f.write(f"> 来源: {filename}\n")
        f.write(f"> 章节数: {len(chapters)}\n")
        f.write(f"> 总字数: {sum(c['word_count'] for c in chapters)}\n\n")
        f.write("## 章节索引\n\n")
        for ch in chapters:
            f.write(f"- [{ch['title']}]({slug}/{CHAPTERS_DIR}/ch{ch['num']:03d}.md)\n")
            f.write(f"  - {ch['content'][:80].replace(chr(10), ' ')}...\n")
    
    # 章节文件
    for ch in chapters:
        ch_file = os.path.join(chapters_dir, f"ch{ch['num']:03d}.md")
        with open(ch_file, "w", encoding="utf-8") as f:
            f.write(f"# {ch['title']}\n\n")
            f.write(f"{ch['content']}\n")
    
    # 术语表
    if glossary:
        with open(os.path.join(book_dir, GLOSSARY_FILE), "w", encoding="utf-8") as f:
            f.write("# 术语表\n\n")
            for g in glossary:
                f.write(f"- {g['term']}\n")
    
    # 模式表
    if patterns:
        with open(os.path.join(book_dir, PATTERNS_FILE), "w", encoding="utf-8") as f:
            f.write("# 核心模式\n\n")
            for p in patterns:
                f.write(f"- {p}\n")
    
    # 元数据
    meta = {
        "source": filename,
        "slug": slug,
        "chapters": len(chapters),
        "total_chars": len(text),
        "glossary_terms": len(glossary),
        "patterns": len(patterns),
    }
    with open(os.path.join(book_dir, "_meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    
    print(f"  ✅ 完成: {book_dir}")
    return {"status": "success", "slug": slug, "chapters": len(chapters), "path": book_dir}


def list_knowledge_base():
    """列出已处理的知识库"""
    if not os.path.exists(KB_ROOT):
        print(f"❌ 知识库目录不存在: {KB_ROOT}")
        return
    
    items = []
    for entry in os.listdir(KB_ROOT):
        meta_path = os.path.join(KB_ROOT, entry, "_meta.json")
        index_path = os.path.join(KB_ROOT, entry, INDEX_FILE)
        if os.path.exists(meta_path):
            with open(meta_path, encoding="utf-8") as f:
                meta = json.load(f)
            items.append(meta)
        elif os.path.exists(index_path):
            items.append({"slug": entry, "source": "?", "chapters": 0})
    
    if not items:
        print("📭 知识库为空")
        return
    
    print(f"\n📚 知识库 ({len(items)} 本)\n")
    print(f"{'─'*60}")
    for item in sorted(items, key=lambda x: x.get('slug', '')):
        path = os.path.join(KB_ROOT, item.get('slug', ''))
        has_index = os.path.exists(os.path.join(path, INDEX_FILE))
        has_glossary = os.path.exists(os.path.join(path, GLOSSARY_FILE))
        tags = []
        if has_index: tags.append("📖")
        if has_glossary: tags.append("📝")
        print(f"  {' '.join(tags)} {item.get('source', item.get('slug','?'))}")
        print(f"     {item.get('chapters', 0)} 章节, {item.get('total_chars', 0):,} 字")
    print()


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return
    
    if sys.argv[1] == "--list":
        list_knowledge_base()
        return
    
    path = sys.argv[1]
    force = "--force" in sys.argv
    
    if os.path.isfile(path) and path.lower().endswith((".pdf", ".epub")):
        result = build_knowledge_base(path, force)
    elif os.path.isdir(path):
        # 处理文件夹内所有 PDF
        pdfs = sorted([f for f in os.listdir(path) if f.lower().endswith(".pdf")])
        if not pdfs:
            print(f"❌ 文件夹内无 PDF 文件: {path}")
            return
        print(f"📚 发现 {len(pdfs)} 个 PDF 文件\n")
        results = []
        for pdf in pdfs:
            result = build_knowledge_base(os.path.join(path, pdf), force)
            results.append(result)
            print()
        
        success = sum(1 for r in results if r.get("status") == "success")
        skipped = sum(1 for r in results if r.get("status") == "skipped")
        errors = sum(1 for r in results if "error" in r)
        print(f"✅ {success} 成功, {skipped} 跳过, {errors} 失败")
    else:
        print(f"❌ 不支持的文件: {path}")
        print("支持: .pdf, .epub, 或文件夹")


if __name__ == "__main__":
    main()
