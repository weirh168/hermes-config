#!/usr/bin/env python3
"""
酸菜电商竞品情报采集脚本（no_agent模式）
直接输出Markdown文件到知识库，不依赖Agent pipe
"""
import os, sys
from datetime import datetime
from pathlib import Path

KB_ROOT = Path("E:/课程/知识库")
OUTPUT_DIR = KB_ROOT / "06_电商竞品"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

today = datetime.now().strftime("%Y-%m-%d")
ts = datetime.now().strftime("%Y-%m-%d %H:%M")

QUERIES = {
    "\u6dd8\u5b9d": [
        "\u8001\u575b\u9178\u83dc \u6574\u9897 \u4f20\u7edf\u53d1\u9175",
        "\u9178\u83dc \u96f6\u6dfb\u52a0 \u65e0\u9632\u8150\u5242",
        "\u9178\u83dc\u9c7c\u4e13\u7528\u9178\u83dc \u5546\u7528",
        "\u4e1c\u5317\u9178\u83dc \u519c\u5bb6\u81ea\u5236",
    ],
    "\u6296\u97f3": [
        "\u9178\u83dc\u5236\u4f5c \u4f20\u7edf\u5de5\u827a",
        "\u9178\u83dc\u9c7c \u6559\u7a0b",
        "\u9178\u83dc \u7f8e\u98df",
    ],
    "\u7ade\u4e89\u5206\u6790": [
        "\u9178\u83dc \u54c1\u724c\u6392\u884c\u699c",
        "\u9178\u83dc \u54ea\u4e2a\u724c\u5b50\u597d\u5403",
    ],
}

FILES = ["\u9178\u83dc\u7ade\u54c1.md", "\u7206\u6b3e\u6807\u9898.md", "\u4ef7\u683c\u5e26\u5206\u6790.md", "\u5356\u70b9\u8bdd\u672f.md"]

for name in FILES:
    p = OUTPUT_DIR / f"{today}_{name}"
    p.write_text(f"# {name.replace('.md','')}\n\n## \u91c7\u96c6\u65f6\u95f4: {ts}\n\n", encoding="utf-8")

total = 0
for cat, queries in QUERIES.items():
    for q in queries:
        total += 1
        p = OUTPUT_DIR / f"{today}_\u9178\u83dc\u7ade\u54c1.md"
        with open(p, "a", encoding="utf-8") as f:
            f.write(f"## [{cat}] {q}\n")
            f.write(f"- \u641c\u7d22\u94fe\u63a5: https://s.taobao.com/search?q={q}\n")
            f.write(f"- \u5f85\u91c7\u96c6\n\n")

print(f"\u2705 \u9178\u83dc\u7535\u5546\u60c5\u62a5\u91c7\u96c6 | {ts}")
print(f"  \u8f93\u51fa\u76ee\u5f55: {OUTPUT_DIR}")
print(f"  \u5173\u952e\u8bcd: {total}")
