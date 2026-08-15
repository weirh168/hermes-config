#!/usr/bin/env python3
"""
结构化知识库搜索 — 替代工作流中简单的 grep 检索
用法:
  python kb_search.py "卧室风水"           # 简约输出（给工作流用）
  python kb_search.py "卧室风水" --full    # 完整正文
  python kb_search.py --list               # 列出知识库索引
"""
import os, sys, re, json
from pathlib import Path

KB_ROOT = "E:/课程/国学风水知识库"
INDEX_FILE = "INDEX.md"
CHAPTERS_DIR = "_chapters"
GLOSSARY_FILE = "_glossary.md"
PATTERNS_FILE = "_patterns.md"


def load_index(kb_path: str) -> dict | None:
    """加载知识库的 INDEX.md 元数据"""
    meta_path = os.path.join(kb_path, "_meta.json")
    if os.path.exists(meta_path):
        with open(meta_path, encoding="utf-8") as f:
            return json.load(f)
    return None


def search_chapters(keyword: str, full: bool = False) -> list[dict]:
    """在结构化知识库中搜索，返回匹配的章节内容"""
    results = []
    
    if not os.path.exists(KB_ROOT):
        return results
    
    keyword_lower = keyword.lower()
    
    for entry in sorted(os.listdir(KB_ROOT)):
        entry_path = os.path.join(KB_ROOT, entry)
        if not os.path.isdir(entry_path):
            continue
        
        meta = load_index(entry_path)
        if not meta:
            continue
        
        chapters_dir = os.path.join(entry_path, CHAPTERS_DIR)
        if not os.path.isdir(chapters_dir):
            continue
        
        # 搜索每个章节
        for ch_file in sorted(os.listdir(chapters_dir)):
            if not ch_file.endswith(".md"):
                continue
            
            ch_path = os.path.join(chapters_dir, ch_file)
            with open(ch_path, encoding="utf-8") as f:
                content = f.read()
            
            # 匹配
            if keyword_lower in content.lower():
                lines = content.split("\n")
                title = lines[0].replace("# ", "").strip() if lines else ch_file
                
                # 找关键词上下文
                context_lines = []
                for i, line in enumerate(lines):
                    if keyword_lower in line.lower():
                        start = max(0, i - 2)
                        end = min(len(lines), i + 3)
                        ctx = lines[start:end]
                        context_lines.extend(ctx)
                        context_lines.append("---")
                
                result = {
                    "book": meta.get("source", entry),
                    "chapter": title,
                    "chapter_file": ch_path,
                    "match_count": len(context_lines) // 2,
                }
                
                if full:
                    result["content"] = content[:3000]
                else:
                    result["context"] = "\n".join(context_lines[:20])
                
                results.append(result)
        
        # 也搜术语表和模式表
        if not results:
            for extra_file in [GLOSSARY_FILE, PATTERNS_FILE]:
                extra_path = os.path.join(entry_path, extra_file)
                if os.path.exists(extra_path):
                    with open(extra_path, encoding="utf-8") as f:
                        content = f.read()
                    if keyword_lower in content.lower():
                        results.append({
                            "book": meta.get("source", entry),
                            "chapter": extra_file.replace(".md", ""),
                            "chapter_file": extra_path,
                            "match_count": content.count(keyword),
                            "context": content[:1000] if not full else content[:3000],
                        })
    
    return results


def list_all_books():
    """列出所有已处理的知识库"""
    print(f"\n📚 结构化知识库 ({KB_ROOT})\n")
    print(f"{'─'*70}")
    print(f"{'书名':<30} {'章节':>5} {'字数':>8} {'状态'}")
    print(f"{'─'*70}")
    
    total_chapters = 0
    total_chars = 0
    
    for entry in sorted(os.listdir(KB_ROOT)):
        entry_path = os.path.join(KB_ROOT, entry)
        if not os.path.isdir(entry_path):
            continue
        
        meta = load_index(entry_path)
        if not meta:
            continue
        
        chapters_dir = os.path.join(entry_path, CHAPTERS_DIR)
        ch_count = len([f for f in os.listdir(chapters_dir) if f.endswith(".md")]) if os.path.isdir(chapters_dir) else 0
        
        source = meta.get("source", entry)
        print(f"  {source:<28} {ch_count:>5} {meta.get('total_chars',0):>8,} ✅")
        total_chapters += ch_count
        total_chars += meta.get("total_chars", 0)
    
    print(f"{'─'*70}")
    print(f"  总计: {total_chapters} 章节, {total_chars:,} 字")


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return
    
    if sys.argv[1] == "--list":
        list_all_books()
        return
    
    keyword = sys.argv[1]
    full = "--full" in sys.argv
    
    results = search_chapters(keyword, full)
    
    if not results:
        # 回退到全文搜索
        print(f"🔍 未在结构化索引中找到 \"{keyword}\"")
        print(f"   回退到全文搜索...")
        os.system(f"grep -rl \"{keyword}\" {KB_ROOT}/*.md 2>/dev/null | head -5")
        return
    
    # 输出结果（简约模式 — 供工作流用）
    print(f"📖 在 {len(results)} 个章节中找到 \"{keyword}\":")
    print()
    
    seen_books = set()
    for r in results[:5]:
        book_key = r["book"]
        if book_key not in seen_books:
            print(f"📕 {r['book']}")
            seen_books.add(book_key)
        print(f"  📄 {r['chapter']} ({r['match_count']} 处匹配)")
        if not full and r.get("context"):
            print(f"     {r['context'][:150].replace(chr(10), chr(10)+'     ')}")
        print()


if __name__ == "__main__":
    main()
