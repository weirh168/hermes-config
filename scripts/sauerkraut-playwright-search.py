#!/usr/bin/env python3
"""
Playwright搜索工具 — 供其他脚本调用
用法: python sauerkraut-playwright-search.py <关键词> [最大条数]
输出: JSON格式的搜索结果
"""
import os, sys, json
os.environ['LD_LIBRARY_PATH'] = 'C:/Users/P15/AppData/Local/hermes/profiles/fengshui/home/lib/playwright-deps/usr/lib/x86_64-linux-gnu'

import subprocess, json, os
from playwright.sync_api import sync_playwright
from urllib.parse import quote

def search_baidu(keyword, max_results=8):
    """百度搜索"""
    results = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(headless=True, args=["--no-sandbox"])
            page = b.new_page(viewport={"width":1920,"height":1080},
                              user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
            page.goto(f"https://www.baidu.com/s?wd={quote(keyword)}", timeout=15000, wait_until="networkidle")
            page.wait_for_timeout(2000)
            
            items = page.query_selector_all(".result")
            for item in items[:max_results]:
                try:
                    title_el = item.query_selector("h3 a")
                    title = title_el.inner_text().strip() if title_el else ""
                    link = title_el.get_attribute("href") if title_el else ""
                    abstract_el = item.query_selector(".c-abstract, .c-span-last, .content-right_8Zs40")
                    abstract = abstract_el.inner_text().strip() if abstract_el else ""
                    if title: results.append({"title": title, "link": link, "abstract": abstract[:200], "source": "baidu"})
                except: pass
            b.close()
    except: pass
    return results

if __name__ == "__main__":
    kw = sys.argv[1] if len(sys.argv) > 1 else "酸菜"
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 8
    results = search_baidu(kw, limit)
    print(json.dumps(results, ensure_ascii=False, indent=2))
