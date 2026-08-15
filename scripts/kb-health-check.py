#!/usr/bin/env python3
"""
知识库健康检查 — 用法: python kb-health-check.py [--fix]

扫描所有知识库，输出健康分 + 问题清单。
--fix 模式会执行推荐的修复（删除空文件、移入待整理等）。

健康分规则：
- 100 分满分
- -5 每个空文件
- -2 每个孤立文件（无内部链接）
- -3 每个重复文件
- -8 大量未整理素材（超过阈值）
"""

import os
import re
import sys
import hashlib
from datetime import datetime, timedelta
from collections import defaultdict

KNOWLEDGE_BASES = {
    "酸菜营销": "E:/课程/知识库",
    "国学风水": "E:/课程/国学风水知识库",
    "命理": "E:/课程/命理知识库",
    "AI科技": "E:/课程/AI知识库",
}

ORPHAN_THRESHOLD_DAYS = 30  # 超过30天未链接的算孤立
LARGE_UNSORTED_THRESHOLD = 20  # 素材区超过20个文件算未整理
WIKI_LINK_RE = re.compile(r'\[\[([^\]|]+)(?:\|[^\]]+)?\]\]')
MARKDOWN_LINK_RE = re.compile(r'\[([^\]]+)\]\(([^)]+)\)')

FIX_MODE = "--fix" in sys.argv


def scan_kb(name: str, root: str) -> dict:
    """Scan a knowledge base and return stats + issues."""
    if not os.path.isdir(root):
        return {"name": name, "path": root, "exists": False}

    issues = []
    total_files = 0
    empty_files = []
    orphan_files = []
    duplicates = []
    unsorted_entries = []
    all_links = defaultdict(set)  # file -> set of linked targets
    file_hashes = {}
    file_sizes = defaultdict(list)
    linked_files = set()

    for dirpath, dirnames, filenames in os.walk(root):
        # Skip hidden dirs
        dirnames[:] = [d for d in dirnames if not d.startswith('.')]
        
        for f in filenames:
            if not f.endswith('.md'):
                continue
            
            fpath = os.path.join(dirpath, f)
            total_files += 1

            try:
                size = os.path.getsize(fpath)
                mtime = os.path.getmtime(fpath)
                content = open(fpath, 'r', encoding='utf-8', errors='ignore').read()
            except Exception:
                continue

            # Empty files
            if not content.strip():
                empty_files.append(fpath)
                continue

            # Detect internal wiki links
            links = set()
            for m in WIKI_LINK_RE.finditer(content):
                target = m.group(1).strip()
                links.add(target)
                linked_files.add(target)
            for m in MARKDOWN_LINK_RE.finditer(content):
                target = m.group(2).strip()
                if not target.startswith('http') and not target.startswith('/'):
                    links.add(target.split('#')[0].rsplit('/', 1)[-1].replace('.md', ''))
                    linked_files.add(target)

            all_links[fpath] = links

            # Detect potential orphans: files with no internal links to other KB files
            rel_path = os.path.relpath(fpath, root)
            is_in_source_dir = any(
                parent in rel_path.split(os.sep)
                for parent in ['00_素材', '素材', '图片素材', '外部收集']
            )

            if not is_in_source_dir and not links and not f.endswith('index.md'):
                age_days = (datetime.now() - datetime.fromtimestamp(mtime)).days
                if age_days > 7:
                    orphan_files.append((fpath, age_days))

            # Detect duplicates by content hash
            content_hash = hashlib.md5(content.encode()).hexdigest()
            if content_hash in file_hashes:
                duplicates.append((fpath, file_hashes[content_hash]))
            else:
                file_hashes[content_hash] = fpath

    # Check for unsorted files in source/material directories
    for dirpath, dirnames, filenames in os.walk(root):
        if any(d in dirpath for d in ['素材', '00_素材', '图片素材', '外部收集', '自动抓取']):
            md_count = sum(1 for f in filenames if f.endswith('.md'))
            if md_count > LARGE_UNSORTED_THRESHOLD:
                rel = os.path.relpath(dirpath, root)
                unsorted_entries.append((rel, md_count))
            # Don't recurse into subdirs of素材 - count only top-level
            dirnames[:] = []

    # Build report
    score = 100
    report_items = []

    if empty_files:
        penalty = min(len(empty_files) * 5, 30)
        score -= penalty
        report_items.append({
            "type": "empty",
            "severity": "high" if len(empty_files) > 3 else "medium",
            "count": len(empty_files),
            "files": empty_files[:10],
            "msg": f"空文件 {len(empty_files)} 个 (-{penalty}分)",
            "fix": "删除" if FIX_MODE else None,
        })

    if orphan_files:
        active = [f for f, d in orphan_files if d < ORPHAN_THRESHOLD_DAYS]
        stale = [f for f, d in orphan_files if d >= ORPHAN_THRESHOLD_DAYS]
        if stale:
            penalty = min(len(stale) * 2, 20)
            score -= penalty
            report_items.append({
                "type": "orphan",
                "severity": "medium",
                "count": len(stale),
                "msg": f"孤立笔记 {len(stale)} 个（无内部链接，超过 {ORPHAN_THRESHOLD_DAYS} 天）(-{penalty}分)",
                "files": [f[0] for f in stale[:10]],
                "fix": "建议检查是否需要删除或添加链接" if not FIX_MODE else None,
            })

    if duplicates:
        penalty = min(len(duplicates) * 3, 15)
        score -= penalty
        report_items.append({
            "type": "duplicate",
            "severity": "medium",
            "count": len(duplicates),
            "msg": f"重复内容 {len(duplicates)} 组 (-{penalty}分)",
            "files": duplicates[:10],
            "fix": "保留一份，删除其余" if not FIX_MODE else None,
        })

    if unsorted_entries:
        penalty = min(sum(c * 1 for _, c in unsorted_entries), 10)
        score -= penalty
        report_items.append({
            "type": "unsorted",
            "severity": "low",
            "count": sum(c for _, c in unsorted_entries),
            "msg": f"素材区未整理: {', '.join(f'{d}({c}篇)' for d, c in unsorted_entries)} (-{penalty}分)",
            "fix": "运行归档或手动分类" if not FIX_MODE else None,
        })

    score = max(0, score)

    return {
        "name": name,
        "path": root,
        "exists": True,
        "total_files": total_files,
        "score": score,
        "issues": report_items,
    }


def do_fixes(kb_name: str, root: str, report: dict):
    """Execute fixes for issues found."""
    if not report.get("exists"):
        return

    fixed = []
    for issue in report.get("issues", []):
        if issue["type"] == "empty":
            for fpath in issue.get("files", []):
                try:
                    os.remove(fpath)
                    fixed.append(f"删除空文件: {fpath}")
                except Exception as e:
                    fixed.append(f"删除失败: {fpath} ({e})")

    # Update summary
    print(f"\n  🔧 修复 {kb_name}:")
    for f in fixed:
        print(f"    ✓ {f}")
    if not fixed:
        print("    （无自动修复项）")


def main():
    print("=" * 60)
    print("  🏥 知识库健康检查")
    print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    if FIX_MODE:
        print("  ⚠  修复模式已启用")
    print("=" * 60)

    all_scores = []
    total_issues = 0

    for name, path in KNOWLEDGE_BASES.items():
        print(f"\n{'─' * 50}")
        print(f"  📂 {name}")
        print(f"  {path}")
        print(f"{'─' * 50}")

        result = scan_kb(name, path)

        if not result["exists"]:
            print("  ⚠ 目录不存在")
            continue

        print(f"  文件数: {result['total_files']}")
        print(f"  健康分: {'🟢' if result['score'] >= 80 else '🟡' if result['score'] >= 60 else '🔴'} {result['score']}/100")

        if result["issues"]:
            print(f"\n  问题:")
            for issue in sorted(result["issues"], key=lambda x: x["severity"] == "high", reverse=True):
                icon = "🔴" if issue["severity"] == "high" else "🟡" if issue["severity"] == "medium" else "⚪"
                print(f"    {icon} [{issue['severity'].upper()}] {issue['msg']}")
                total_issues += issue["count"]
        else:
            print("  ✅ 无问题")

        if FIX_MODE and result["issues"]:
            do_fixes(name, path, result)

        all_scores.append((name, result["score"]))

    print(f"\n{'=' * 60}")
    avg = sum(s for _, s in all_scores) / len(all_scores) if all_scores else 0
    overall = '🟢优秀' if avg >= 85 else '🟡一般' if avg >= 65 else '🔴需关注'
    print(f"  总体健康: {overall} (平均分: {avg:.0f})")
    print(f"  总问题数: {total_issues}")
    print(f"  详细报告: 见各知识库分段")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    main()
