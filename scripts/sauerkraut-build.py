#!/usr/bin/env python3
"""
酸菜文章发布包生成器（build.py 的酸菜专用版）
输出到 E:\课程\待发布\{文章名}.title / .txt / .imgs / .docx
"""
import sys, os, re, subprocess, json, tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError

KB = "E:/课程/酸菜知识库"
OUT = "E:/课程/待发布"
IMG_DIRS = []
GEN_DIR = "E:/课程/酸菜知识库/images"

def find_md(article_name):
    result = subprocess.run(
        ['find', KB, '-name', f'{article_name}.md', '-type', 'f'],
        capture_output=True, text=True, timeout=10
    )
    for line in result.stdout.strip().split('\n'):
        if line and os.path.exists(line):
            return line
    return None

def main():
    if len(sys.argv) < 2:
        print("用法: python sauerkraut-build.py 文章名")
        sys.exit(1)
    article_name = sys.argv[1]
    md_path = find_md(article_name)
    if not md_path:
        print(f"文章不存在: {article_name}.md (已搜索酸菜知识库子目录)")
        sys.exit(1)
    print(f"✅ 找到文章: {md_path}")
    print(f"   打包输出: {OUT}")

if __name__ == "__main__":
    main()
