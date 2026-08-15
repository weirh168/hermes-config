#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
collect_reports.py — 行业报告采集（公开PDF）
来源：政府/协会/研究机构公开报告（合法公开资源）

用法: python collect_reports.py [关键词]
      python collect_reports.py --list   # 默认关键词列表
"""
import re
import subprocess
import sys
import time
from pathlib import Path

OUT_DIR = Path(r"E:/课程/福运堂知识库/01_行业报告")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0"

# 默认采集主题（与用户业务相关）
TOPICS = [
    "建筑行业 报告 pdf",
    "建筑施工 数字化转型 报告",
    "人工智能 行业应用 报告 pdf",
    "知识付费 市场 报告 pdf",
    "传统文化 国学 市场 报告",
    "小程序 市场 报告 pdf",
    "职业教育 技能培训 报告",
]


def firecrawl_search(query, n=5):
    """Firecrawl搜索（免费免Key）"""
    import requests
    url = "https://api.firecrawl.dev/v1/search"
    payload = {"query": query, "limit": n}
    try:
        r = requests.post(url, json=payload, headers={"Content-Type": "application/json"}, timeout=30)
        if r.status_code == 200:
            data = r.json()
            results = []
            for item in data.get("data", []):
                results.append({
                    "title": item.get("title", ""),
                    "url": item.get("url", ""),
                })
            return results
    except Exception as e:
        print(f"  Firecrawl错误: {e}")
    return []


def bing_search(query, n=5):
    """必应搜索公开PDF"""
    url = f"https://www.bing.com/search?q={query}&count={n}"
    r = subprocess.run(
        ["curl", "-s", "--max-time", "20", "-H", f"User-Agent: {UA}", url],
        capture_output=True, text=True, encoding='utf-8', errors='ignore', timeout=30)
    return r.stdout


def extract_pdf_links(html, n=5):
    """提取PDF链接"""
    links = set()
    # <a href="...pdf">...</a>
    for m in re.finditer(r'href="([^"]+\.pdf[^"]*)"', html, re.I):
        url = m.group(1)
        if url.startswith('http'):
            links.add(url)
        elif url.startswith('/'):
            links.add('https://www.bing.com' + url)
    # 必应跳转链接
    for m in re.finditer(r'href="(https?://[^"]+)"', html):
        url = m.group(1)
        if 'bing.com' in url and 'go.microsoft' in url:
            continue
        if '.pdf' in url.lower():
            links.add(url)
    return list(links)[:n]


def download_pdf(url, filename):
    """下载PDF"""
    out = OUT_DIR / filename
    if out.exists() and out.stat().st_size > 1000:
        return True, "已存在"
    r = subprocess.run(
        ["curl", "-sL", "--max-time", "60", "-H", f"User-Agent: {UA}", "-o", str(out), url],
        capture_output=True, text=True, timeout=90)
    if out.exists() and out.stat().st_size > 5000:
        return True, f"{out.stat().st_size/1024:.0f}KB"
    out.unlink(missing_ok=True)
    return False, "下载失败/过小"


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if len(sys.argv) > 1 and not sys.argv[1].startswith('--'):
        topics = [sys.argv[1]]
    else:
        topics = TOPICS

    total_ok = 0
    for topic in topics:
        print(f"\n🔍 搜索: {topic}")
        # 优先Firecrawl，失败fallback必应
        results = firecrawl_search(topic)
        links = []
        if results:
            for item in results:
                url = item.get("url", "")
                if url:
                    links.append(url)
            print(f"  Firecrawl: {len(links)} 个结果")
        else:
            html = bing_search(topic)
            links = extract_pdf_links(html)
            print(f"  必应: {len(links)} 个PDF链接")

        # 尝试下载（仅PDF或可访问链接）
        for url in links[:3]:
            if not url.startswith('http'):
                continue
            name = re.sub(r'[\\/:*?"<>|]', '_', topic.split(' ')[0]) + "_" + str(abs(hash(url)) % 10000) + ".pdf"
            ok, msg = download_pdf(url, name)
            if ok:
                print(f"  ✅ {name} ({msg})")
                total_ok += 1
            else:
                print(f"  ⚠️ {msg}")
        time.sleep(1)

    print(f"\n📊 完成: 成功{total_ok}份报告 → {OUT_DIR}")


if __name__ == '__main__':
    main()
