#!/usr/bin/env python3
"""
知识库 MOC 生成器
用法:
  python build_moc.py              # 生成总目录 _MOC.md
  python build_moc.py --per-topic  # 生成每个主题独立 MOC → MOC/
  python build_moc.py --all        # 两个都生成
"""
import os, json, sys
from pathlib import Path

KB_ROOT = "E:/课程/国学风水知识库"
MOC_DIR = os.path.join(KB_ROOT, "MOC")

# 主题映射：目录名 → 主题中文名
TOPIC_MAP = {
    "已瘦身形气风水128": "形气风水",
    "132-密道追踪簋心风水陵里的阴兵虎符宜昌之外鬼事": "密道追踪",
    "140-冒死记录中国神秘事件真全本": "冒死记录",
    "28-山医卜命相五术杂谈-四书五经丶": "山医卜命相五术",
    "30-写在脸上的风水1-禅海商道": "面相风水（上）",
    "31-写在脸上的风水2-禅海商道": "面相风水（下）",
    "33-用我30年的经历为你揭开周易的神秘-四书五经丶": "易经周易",
    "97-揭秘玄学各大预测术根源之真传一句话假传万卷书-乾鹿丰": "玄学预测",
    "187-请块所谓的开光玉不如养活的灵宠": "开光灵宠",
}

# 独立笔记 → 主题映射
NOTE_TOPICS = {
    "卧室风水.md": "专题：卧室风水",
    "入户大门风水.md": "专题：大门风水",
    "客厅风水布局实战_3个关键让你的客厅旺财旺运.md": "专题：客厅风水",
}


def get_books():
    """获取已结构化的书籍列表（有 _meta.json 的目录）"""
    books = []
    for entry in sorted(os.listdir(KB_ROOT)):
        entry_path = os.path.join(KB_ROOT, entry)
        if not os.path.isdir(entry_path):
            continue
        meta_path = os.path.join(entry_path, "_meta.json")
        if not os.path.exists(meta_path):
            continue
        with open(meta_path, encoding="utf-8") as f:
            meta = json.load(f)
        books.append((entry, meta))
    return books


def get_topic_name(entry_name):
    """目录名 → 主题中文名"""
    if entry_name in TOPIC_MAP:
        return TOPIC_MAP[entry_name]
    # 从目录名提取可读名
    name = entry_name.replace("_", " ").replace("-", " ")
    return name[:30]


def build_topic_moc(entry_name, meta):
    """为单个书籍生成主题 MOC"""
    topic = get_topic_name(entry_name)
    entry_path = os.path.join(KB_ROOT, entry_name)
    chapters_dir = os.path.join(entry_path, "_chapters")
    
    lines = [
        f"# {topic}\n",
        f"> 来源: {meta.get('source', entry_name)}",
        f"> 章节: {meta.get('chapters', 0)} | 字数: {meta.get('total_chars', 0):,}",
        f"> 更新: 自动生成\n",
        "---\n",
    ]

    # 术语表 & 模式表
    gloss_path = os.path.join(entry_path, "_glossary.md")
    patt_path = os.path.join(entry_path, "_patterns.md")
    if os.path.exists(gloss_path):
        rel = os.path.relpath(gloss_path, KB_ROOT)
        lines.append(f"- [📖 术语表]({rel})")
    if os.path.exists(patt_path):
        rel = os.path.relpath(patt_path, KB_ROOT)
        lines.append(f"- [📐 模式表]({rel})")
    lines.append("")

    # 章节列表
    if os.path.isdir(chapters_dir):
        lines.append("## 📑 章节\n")
        for ch_file in sorted(os.listdir(chapters_dir)):
            if ch_file.endswith(".md"):
                ch_path = os.path.join(chapters_dir, ch_file)
                with open(ch_path, encoding="utf-8") as f:
                    title = f.readline().strip("# \n")
                rel = os.path.relpath(ch_path, KB_ROOT)
                # 只取标题前 60 字
                title = title[:60]
                lines.append(f"- [{title}]({rel})")

    return "\n".join(lines)


def build_standalone_notes_moc():
    """为独立风水笔记生成专题 MOC"""
    notes = []
    for f in sorted(os.listdir(KB_ROOT)):
        if f.endswith(".md") and not f.startswith("_"):
            notes.append(f)

    topics = {}
    for f in notes:
        topic = NOTE_TOPICS.get(f, "其他笔记")
        if topic not in topics:
            topics[topic] = []
        topics[topic].append(f)

    lines = ["# 风水专题笔记\n", "> 独立笔记，按主题分组\n", "---\n"]
    for topic in sorted(topics.keys()):
        lines.append(f"## {topic}\n")
        for f in topics[topic]:
            path = os.path.join(KB_ROOT, f)
            with open(path, encoding="utf-8") as fh:
                first_line = fh.readline().strip("# \n")
            lines.append(f"- [{first_line}]({f})")
        lines.append("")

    return "\n".join(lines)


def build_main_moc():
    """生成总目录 _MOC.md（轻量版，引用各主题 MOC）"""
    lines = [
        "# 🏮 国学风水知识库\n",
        "> 总目录 | 各主题详情见 `MOC/` 子文件\n",
        "---\n",
    ]

    # 已处理书籍
    lines.append("## 📚 已处理书籍\n")
    for entry_name, meta in get_books():
        topic = get_topic_name(entry_name)
        moc_file = f"MOC/{entry_name}_MOC.md"
        lines.append(f"- **{topic}** — {meta.get('chapters', 0)} 章, {meta.get('total_chars', 0):,} 字")
        if os.path.exists(os.path.join(KB_ROOT, moc_file)):
            lines.append(f"  - [📖 章节总览]({moc_file})")
        lines.append("")

    # 独立笔记
    lines.append("## 📝 专题笔记\n")
    for f in sorted(os.listdir(KB_ROOT)):
        if f.endswith(".md") and not f.startswith("_"):
            path = os.path.join(KB_ROOT, f)
            with open(path, encoding="utf-8") as fh:
                first_line = fh.readline().strip("# \n")
            topic = NOTE_TOPICS.get(f, "其他")
            lines.append(f"- [{first_line}]({f}) — {topic}")
    
    # 待处理 PDF
    pdf_found = False
    for root, dirs, files in os.walk("E:/课程/知识库"):
        for f in files:
            if f.endswith(".pdf"):
                if not pdf_found:
                    lines.append("\n## 📥 待处理 PDF\n")
                    pdf_found = True
                rel = os.path.relpath(os.path.join(root, f), "E:/课程")
                lines.append(f"- [{f}]({rel})")

    out_path = os.path.join(KB_ROOT, "_MOC.md")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"✅ 总 MOC 已生成: {out_path}")
    print(f"   共 {len(lines)} 行")


def build_all_topic_mocs():
    """为每个书籍生成独立 MOC"""
    os.makedirs(MOC_DIR, exist_ok=True)

    count = 0
    for entry_name, meta in get_books():
        content = build_topic_moc(entry_name, meta)
        # 安全的文件名
        safe_name = entry_name.replace("/", "_").replace(" ", "_")[:50]
        out_path = os.path.join(MOC_DIR, f"{safe_name}_MOC.md")
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(content)
        count += 1
        topic = get_topic_name(entry_name)
        ch_count = meta.get("chapters", 0)
        print(f"   ✅ {topic} ({ch_count} 章) → MOC/{safe_name}_MOC.md")

    # 独立笔记
    notes_content = build_standalone_notes_moc()
    notes_path = os.path.join(MOC_DIR, "专题笔记_MOC.md")
    with open(notes_path, "w", encoding="utf-8") as f:
        f.write(notes_content)
    print(f"   ✅ 专题笔记 → MOC/专题笔记_MOC.md")
    count += 1

    print(f"\n✅ 共生成 {count} 个主题 MOC → {MOC_DIR}/")


def main():
    args = set(sys.argv[1:])

    if "--all" in args:
        build_all_topic_mocs()
        print("")
        build_main_moc()
    elif "--per-topic" in args:
        build_all_topic_mocs()
    else:
        build_main_moc()


if __name__ == "__main__":
    main()
