#!/usr/bin/env python3
"""头条文章交付心跳监控（Refine理念②）
检查：昨日/今日文章是否生成、docx是否转换、插图是否齐。异常输出告警。
用法: python article_heartbeat.py [日期YYYY-MM-DD]  # 默认今天
"""
import sys
from datetime import date, timedelta
from pathlib import Path

CONTENT_DIR = Path(r"E:/输出文章/内容发布")
IMG_BASE = Path(r"E:/输出文章/图片")

def main():
    target = date.today()
    if len(sys.argv) > 1:
        try:
            target = date.fromisoformat(sys.argv[1])
        except ValueError:
            print(f"日期格式错误: {sys.argv[1]}，用今天")
    tag = target.strftime('%Y%m%d')
    iso = target.isoformat()
    print(f"🔍 心跳检查: {iso}")

    problems = []
    ok_count = 0

    # 1. md文章
    mds = list(CONTENT_DIR.glob(f"*{tag}*.md"))
    if not mds:
        problems.append(f"❌ 无文章: {CONTENT_DIR} 无 {tag} 相关md")
    else:
        ok_count += len(mds)
        print(f"  ✅ md文章 {len(mds)}篇")

    # 2. docx
    docxs = list(CONTENT_DIR.glob(f"*{tag}*.docx"))
    if not docxs:
        problems.append(f"❌ 无docx: {tag} 相关docx未生成")
    else:
        ok_count += len(docxs)
        print(f"  ✅ docx {len(docxs)}篇")

    # 3. 插图目录（匹配iso或tag格式）
    img_dirs = [d for d in IMG_BASE.iterdir() if d.is_dir() and (tag in d.name or iso in d.name)] if IMG_BASE.exists() else []
    if not img_dirs:
        problems.append(f"⚠️ 无插图目录: {tag} 相关插图未生成")
    else:
        total_imgs = sum(len(list(d.glob('*.jpg'))) for d in img_dirs)
        ok_count += total_imgs
        print(f"  ✅ 插图 {total_imgs}张 ({len(img_dirs)}个目录)")

    print(f"\n结果: {'✅ 正常' if not problems else '⚠️ 有异常 (' + str(len(problems)) + '项)'}")
    for p in problems:
        print(f"  {p}")
    if problems:
        sys.exit(1)
    sys.exit(0)

if __name__ == '__main__':
    main()
