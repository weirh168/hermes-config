#!/usr/bin/env python3
"""图片检索工具 - 根据主题/标签查找风水图片"""
import json, sys, os

INDEX_PATH = "E:/课程/国学风水知识库/图片索引.json"

def load_index():
    if not os.path.exists(INDEX_PATH):
        print("索引文件不存在，请先运行 batch_vision_v1.py")
        return []
    with open(INDEX_PATH, 'r', encoding='utf-8') as f:
        return json.load(f)

def search(keyword, index=None):
    """搜索匹配关键词的图片"""
    if index is None:
        index = load_index()

    results = []
    kw = keyword.lower()
    for record in index:
        # 在所有字段中搜索
        text = json.dumps(record, ensure_ascii=False).lower()
        if kw in text:
            results.append({
                "路径": f"F:/风水/风水图片及视频/{record['相对路径']}",
                "简述": record.get("简述", ""),
                "标签": record.get("风水要素", []),
                "适用文章": record.get("适用主题", [])
            })
    return results

def list_tags(index=None):
    """列出所有标签"""
    if index is None:
        index = load_index()
    tags = set()
    for record in index:
        for tag in record.get("风水要素", []):
            tags.add(tag)
    return sorted(tags)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法:")
        print("  python img_search.py <关键词>    搜索图片")
        print("  python img_search.py --tags      列出所有标签")
        sys.exit(1)

    idx = load_index()
    print(f"已加载 {len(idx)} 条索引\n")

    if sys.argv[1] == "--tags":
        tags = list_tags(idx)
        print("所有风水标签:")
        for t in tags:
            print(f"  - {t}")
    else:
        keyword = sys.argv[1]
        results = search(keyword, idx)
        print(f"搜索 '{keyword}': {len(results)} 条结果\n")
        for r in results[:10]:
            print(f"📷 {r['简述']}")
            print(f"   路径: {r['路径']}")
            print(f"   标签: {', '.join(r['标签'])}")
            print()
