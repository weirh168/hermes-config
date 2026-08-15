#!/usr/bin/env python3
"""
古籍原文下载 v2：多来源搜索+下载
1. 国学大师网 (通过书库浏览)
2. 古诗文网
3. CTEXT扫描版
"""
import asyncio, json, os, re, urllib.parse
from pathlib import Path
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright

OUTPUT_DIR = Path("E:/课程/福运堂命理知识库/古籍全文")
os.makedirs(OUTPUT_DIR, exist_ok=True)

BOOKS = [
    {"name": "渊海子平", "sources": [
        "https://www.gushiwen.cn/guwen/book_466735D2A3F5.aspx",
        "https://www.guoxue123.com/biji/mingli/yuanhai/",
    ]},
    {"name": "滴天髓", "sources": [
        "https://www.gushiwen.cn/guwen/book_466735D2A3F6.aspx",
        "https://www.guoxue123.com/biji/mingli/ditiansui/",
    ]},
    {"name": "三命通会", "sources": [
        "https://www.gushiwen.cn/guwen/book_466735D2A3F7.aspx",
        "https://www.guoxue123.com/biji/mingli/sanming/",
    ]},
    {"name": "子平真诠", "sources": [
        "https://www.gushiwen.cn/guwen/book_466735D2A3F8.aspx",
        "https://www.guoxue123.com/biji/mingli/ziping/",
    ]},
    {"name": "穷通宝鉴", "sources": [
        "https://www.gushiwen.cn/guwen/book_466735D2A3F9.aspx",
        "https://www.guoxue123.com/biji/mingli/qiongtong/",
    ]},
    {"name": "神峰通考", "sources": [
        "https://www.guoxue123.com/biji/mingli/shenfeng/",
    ]},
    {"name": "千里命稿", "sources": [
        "https://www.guoxue123.com/biji/mingli/qianli/",
    ]},
    {"name": "星平会海", "sources": [
        "https://www.guoxue123.com/biji/mingli/xingping/",
    ]},
]

async def try_url(page, url):
    """尝试从URL提取正文"""
    try:
        await page.goto(url, timeout=15000, wait_until="domcontentloaded")
        await page.wait_for_timeout(3000)
    except:
        return None
    
    if page.url != url and "404" in await page.title():
        return None
    
    html = await page.content()
    soup = BeautifulSoup(html, "html.parser")
    
    for sel in [".con_content", ".content", "#content", ".article-content",
                ".book-content", ".main-content", ".text", "article",
                ".post-content", ".entry-content", "#con"]:
        el = soup.select_one(sel)
        if el:
            texts = []
            for p in el.find_all(["p", "div", "section", "span", "br"]):
                t = p.get_text(strip=True)
                if t and len(t) > 5:
                    texts.append(t)
            if texts and len("".join(texts)) > 500:
                return "\n\n".join(texts)
    
    # fallback: body text
    body = soup.body
    if body:
        texts = []
        for p in body.find_all(["p"], recursive=True):
            t = p.get_text(strip=True)
            if t and len(t) > 10:
                texts.append(t)
        if len("".join(texts)) > 500:
            return "\n\n".join(texts)
    
    return None

async def main():
    print("🚀 古籍原文下载 v2\n")
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        ctx = await browser.new_context(
            viewport={"width": 1280, "height": 900},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        )
        page = await ctx.new_page()
        
        ok = 0
        for book in BOOKS:
            name = book["name"]
            print(f"📖 {name}...", end=" ", flush=True)
            
            text = None
            url_used = ""
            
            for url in book["sources"]:
                text = await try_url(page, url)
                if text:
                    url_used = url
                    break
            
            if text and len(text) > 500:
                clean = name.replace("·", "").replace(" ", "")
                md = f"""# {name}

> 来源：{url_used}

{text}

---
*采集：2026-07-26*
"""
                with open(OUTPUT_DIR / f"{clean}·全文.md", "w", encoding="utf-8") as f:
                    f.write(md)
                print(f"✅ ({len(text)}字符)")
                ok += 1
            else:
                print(f"❌")
        
        await browser.close()
        
        print(f"\n📊 {ok}/{len(BOOKS)} 部下载完成")
        for f in sorted(OUTPUT_DIR.glob("*·全文.md")):
            size = f.stat().st_size
            if size > 2000:  # 只显示真正有内容的
                print(f"  ✅ {f.stem}: {size//1024}KB")

if __name__ == "__main__":
    asyncio.run(main())
