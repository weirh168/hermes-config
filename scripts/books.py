#!/usr/bin/env python3
"""
书源搜索与下载工具
- 搜索: Project Gutenberg OPDS (英文经典，5万+本书)
- 下载: EPUB, 纯文本
- 缓存: 本地缓存避免重复下载
"""

import os
import sys
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import quote
from datetime import datetime

import requests

# 配置
BOOK_CACHE_DIR = Path.home() / ".hermes" / "books" / "cache"
BOOK_CACHE_DIR.mkdir(parents=True, exist_ok=True)
LOG_FILE = Path.home() / ".hermes" / "books" / "log" / "search.log"
LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

# Gutenberg URL模板
GUTENBERG_OPDS = "https://www.gutenberg.org/ebooks/search.opds/?query={query}&limit={limit}"
GUTENBERG_BOOK = "https://www.gutenberg.org/ebooks/{id}"
GUTENBERG_TXT = "https://www.gutenberg.org/cache/epub/{id}/pg{id}.txt"
GUTENBERG_EPUB = "https://www.gutenberg.org/cache/epub/{id}/pg{id}.epub"


def log(msg: str):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except:
        pass


def search(query: str, limit: int = 10) -> list[dict]:
    """
    搜索Gutenberg书籍
    返回: [{id, title, book_url}, ...]
    """
    url = GUTENBERG_OPDS.format(query=quote(query), limit=limit)
    log(f"搜索: {query}")

    try:
        resp = requests.get(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}, timeout=15)
        resp.raise_for_status()
        root = ET.fromstring(resp.content)

        results = []
        for entry in root.findall(".//{http://www.w3.org/2005/Atom}entry"):
            title_el = entry.find(".//{http://www.w3.org/2005/Atom}title")
            id_el = entry.find(".//{http://www.w3.org/2005/Atom}id")

            if title_el is None or id_el is None:
                continue

            title = title_el.text or ""
            book_id = ""
            m = re.search(r"/ebooks/(\d+)", id_el.text)
            if m:
                book_id = m.group(1)

            if book_id and title:
                results.append({"id": book_id, "title": title, "book_url": f"https://www.gutenberg.org/ebooks/{book_id}"})

        # 去重
        seen = set()
        unique = []
        for r in results:
            if r["id"] not in seen:
                seen.add(r["id"])
                unique.append(r)

        log(f"找到 {len(unique)} 本书")
        return unique[:limit]

    except Exception as e:
        log(f"搜索失败: {e}")
        return []


def get_book_info(book_id: str) -> dict:
    """
    获取书籍信息和下载链接
    返回: {id, title, formats: {epub: url, txt: url}, ...}
    """
    url = GUTENBERG_BOOK.format(id=book_id)
    try:
        resp = requests.get(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}, timeout=15)
        resp.raise_for_status()

        info = {"id": book_id, "url": url}

        # 标题
        m = re.search(r'<meta name="title" content="([^"]+)"', resp.text)
        if m:
            info["title"] = m.group(1)

        # 作者
        m = re.search(r'Author</a>\s*:\s*<a[^>]*>([^<]+)</a>', resp.text)
        if m:
            info["authors"] = [m.group(1).strip()]

        # 语言
        m = re.search(r'Language</a>\s*:\s*<b>([^<]+)</b>', resp.text)
        if m:
            info["language"] = m.group(1)

        # 下载链接 - 直接匹配
        formats = {}
        for m in re.finditer(r'href="(/ebooks/\d+\.(?:epub|txt)[^"]*)"', resp.text):
            href = m.group(1)
            if ".txt" in href or ".txt.utf-8" in href:
                formats["txt"] = "https://www.gutenberg.org" + href
            elif ".epub" in href:
                formats["epub"] = "https://www.gutenberg.org" + href

        info["formats"] = formats
        return info

    except Exception as e:
        log(f"获取书籍信息失败: {e}")
        return {}


def download(book_id: str, format: str = "epub", dest_dir: Path = None) -> str | None:
    """
    下载书籍
    返回: 文件路径或None
    """
    dest_dir = dest_dir or BOOK_CACHE_DIR
    info = get_book_info(book_id)
    if not info:
        log(f"无法获取书籍信息: {book_id}")
        return None

    title = info.get("title", book_id).replace("/", "_").replace("\\", "_")
    cache_file = dest_dir / f"{book_id}_{title}.{format}"

    # 已缓存且有效
    if cache_file.exists():
        # 验证文件类型
        with open(cache_file, "rb") as f:
            header = f.read(8)
            if format == "epub" and header.startswith(b"PK\x03\x04"):
                log(f"已缓存(有效): {cache_file.name}")
                return str(cache_file)
            elif format == "txt" and header[:10].decode("utf-8", errors="ignore").strip():
                log(f"已缓存(有效): {cache_file.name}")
                return str(cache_file)
        # 无效文件，删除
        cache_file.unlink()

    # 确定下载URL
    url = None
    if format == "epub" and "epub" in info.get("formats", {}):
        url = info["formats"]["epub"]
    elif format == "txt" and "txt" in info.get("formats", {}):
        url = info["formats"]["txt"]
    else:
        # 备选
        if format == "epub":
            url = GUTENBERG_EPUB.format(id=book_id)
        else:
            url = GUTENBERG_TXT.format(id=book_id)

    if not url:
        log(f"无可下载格式: {book_id}")
        return None

    log(f"下载: {title} ({format})")
    try:
        resp = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=120)
        resp.raise_for_status()

        # 验证内容
        content = resp.content
        if format == "epub":
            if not content.startswith(b"PK\x03\x04"):
                log(f"无效EPUB内容: {len(content)} bytes")
                return None
        elif format == "txt":
            if b"<html" in content[:500] or b"<!DOCTYPE" in content[:500]:
                log(f"收到HTML而非文本: {len(content)} bytes")
                return None

        dest_dir.mkdir(parents=True, exist_ok=True)
        with open(cache_file, "wb") as f:
            f.write(content)

        log(f"保存: {cache_file} ({len(content):,} bytes)")
        return str(cache_file)

    except Exception as e:
        log(f"下载失败: {e}")
        return None


def local_list(keyword: str = "") -> list[dict]:
    """列出本地缓存"""
    results = []
    for f in BOOK_CACHE_DIR.rglob("*"):
        if f.is_file():
            name = f.name
            if not keyword or keyword.lower() in name.lower():
                results.append({
                    "name": name,
                    "path": str(f),
                    "size": f.stat().st_size,
                    "mtime": datetime.fromtimestamp(f.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
                })
    return sorted(results, key=lambda x: x["mtime"], reverse=True)


def main():
    if len(sys.argv) < 2:
        print("书源工具 v1.1")
        print("用法:")
        print("  python3 books.py search <关键词> [limit]")
        print("  python3 books.py info <书ID>")
        print("  python3 books.py download <书ID> [format]")
        print("  python3 books.py local [关键词]")
        sys.exit(1)

    cmd = sys.argv[1]

    if cmd == "search":
        query = sys.argv[2]
        limit = int(sys.argv[3]) if len(sys.argv) > 3 else 10
        results = search(query, limit)
        if results:
            print(f"\n找到 {len(results)} 本书:\n")
            for i, b in enumerate(results, 1):
                print(f"  {i}. [{b['id']}] {b['title']}")
                print(f"     {b['book_url']}")
                print()
        else:
            print("未找到结果")

    elif cmd == "info":
        book_id = sys.argv[2]
        info = get_book_info(book_id)
        if info:
            print(json.dumps(info, ensure_ascii=False, indent=2))
        else:
            print("无法获取信息")

    elif cmd == "download":
        book_id = sys.argv[2]
        fmt = sys.argv[3] if len(sys.argv) > 3 else "epub"
        path = download(book_id, fmt)
        if path:
            print(f"✓ 已下载: {path}")
        else:
            print("✗ 下载失败")
            sys.exit(1)

    elif cmd == "local":
        keyword = sys.argv[2] if len(sys.argv) > 2 else ""
        results = local_list(keyword)
        if results:
            print(f"\n本地缓存 ({len(results)} 本):\n")
            for r in results:
                print(f"  {r['name']} ({r['size']:,} bytes, {r['mtime']})")
                print(f"    {r['path']}")
                print()
        else:
            print("本地无缓存")

    else:
        print(f"未知命令: {cmd}")


if __name__ == "__main__":
    main()
