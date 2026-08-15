#!/usr/bin/env python3
"""
知识链接器：给已有文章追加 [[永久笔记]] 链接
扫描 09_风水文章/ 中的 MD 文件，匹配关键词后追加「相关阅读」
用法: python link_articles.py [vault_path]
"""
import sys, os, json, re, textwrap

VAULT = "E:/课程/国学风水知识库" if len(sys.argv) < 2 else sys.argv[1]

# 永久笔记索引：title → 路径 + 别名
def build_permanent_index():
    index = {}
    perm_dir = os.path.join(VAULT, "P-Permanent")
    if not os.path.isdir(perm_dir):
        return index
    for root, dirs, files in os.walk(perm_dir):
        for f in files:
            if not f.endswith(".md"):
                continue
            path = os.path.join(root, f)
            with open(path, encoding="utf-8") as fh:
                content = fh.read()
            # 提取 title 和 aliases
            title_match = re.search(r'^# (.+)$', content, re.MULTILINE)
            if not title_match:
                continue
            title = title_match.group(1).strip()
            # 生成相对路径
            rel = os.path.relpath(path, VAULT).replace('\\', '/')
            rel_noext = rel[:-3]  # 去掉 .md
            # 提取别名
            aliases = [title]
            alias_match = re.search(r'aliases:\s*\[(.+?)\]', content)
            if alias_match:
                extras = [a.strip().strip("'\"") for a in alias_match.group(1).split(',')]
                aliases.extend(extras)
            index[title.lower()] = (rel_noext, content, aliases)
    return index


def find_moc_index():
    """扫描 MOC 目录建立话题映射"""
    mocs = {}
    moc_dir = os.path.join(VAULT, "MOC")
    if not os.path.isdir(moc_dir):
        return mocs
    for f in os.listdir(moc_dir):
        if not f.endswith(".md"):
            continue
        path = os.path.join(moc_dir, f)
        with open(path, encoding="utf-8") as fh:
            content = fh.read()
        title_match = re.search(r'^# (.+?) 知识地图', content, re.MULTILINE)
        if title_match:
            rel = os.path.join("MOC", f).replace('\\', '/')[:-3]
            mocs[title_match.group(1).strip().lower()] = rel
    return mocs


def scan_articles():
    """扫描已发表的文章"""
    articles = []
    article_dir = os.path.join(VAULT, "09_风水文章")
    if not os.path.isdir(article_dir):
        return articles
    for f in sorted(os.listdir(article_dir)):
        if not f.endswith(".md"):
            continue
        path = os.path.join(article_dir, f)
        with open(path, encoding="utf-8") as fh:
            content = fh.read()
        # 跳过已有相关阅读的文章
        if "## 相关阅读" in content or "## 相关链接" in content:
            continue
        title_match = re.search(r'^# (.+)$', content, re.MULTILINE)
        title = title_match.group(1).strip() if title_match else f
        articles.append((path, title, content))
    return articles


def match_links(content, perm_index, mocs):
    """基于关键词匹配查找相关永久笔记"""
    matches = []
    text_lower = content.lower()
    
    for keyword, (path, note_content, aliases) in perm_index.items():
        # 关键词出现
        for alias in aliases:
            if alias.lower() in text_lower:
                matches.append((path, alias))
                break
    
    # 去重
    seen = set()
    unique = []
    for path, alias in matches:
        if path not in seen:
            seen.add(path)
            unique.append((path, alias))
    
    # 也从 MOC 匹配
    for topic, rel in mocs.items():
        if topic in text_lower:
            if rel not in seen:
                seen.add(rel)
                unique.append((rel, f"📖 {topic}"))

    return unique[:8]  # 最多 8 条


def append_links(path, content, links):
    """追加相关阅读到文章末尾"""
    section = "\n\n## 相关阅读\n"
    for rel, label in links:
        section += f"- [[{rel}|{label}]]\n"
    
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content + section)
    return len(links)


def main():
    print(f"📚 知识链接器 — {VAULT}")
    
    perm_index = build_permanent_index()
    mocs = find_moc_index()
    articles = scan_articles()
    
    print(f"   永久笔记: {len(perm_index)} 条")
    print(f"   MOC: {len(mocs)} 个")
    print(f"   待处理文章: {len(articles)} 篇")
    
    total_links = 0
    for path, title, content in articles:
        links = match_links(content, perm_index, mocs)
        if links:
            count = append_links(path, content, links)
            total_links += count
            print(f"   ✅ {title[:30]}... → {count} 条链接")
        else:
            print(f"   ⏭️ {title[:30]}... 无匹配")
    
    print(f"\n✅ 完成！共链接 {total_links} 条知识")
    return {"articles": len(articles), "links_added": total_links}


if __name__ == "__main__":
    result = main()
    print(json.dumps(result, ensure_ascii=False))
