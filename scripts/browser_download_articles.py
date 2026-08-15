#!/usr/bin/env python3
"""
Playwright 驱动：下载晟贤堂风水文章 + 配图
"""
import asyncio, json, os, re, urllib.parse, requests
from pathlib import Path
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright

OUTPUT_DIR = Path("E:/课程/命理知识库/06_外部收集/兰志勇_公众号文章")
os.makedirs(OUTPUT_DIR, exist_ok=True)

def clean_wechat_content(html):
    """提取微信文章内容+图片"""
    soup = BeautifulSoup(html, "html.parser")
    
    title_el = soup.select_one("#activity-name, .rich_media_title")
    title = title_el.get_text(strip=True) if title_el else ""
    
    author_el = soup.select_one("#js_name, .rich_media_meta_nickname")
    author = author_el.get_text(strip=True) if author_el else ""
    
    date_el = soup.select_one("#publish_time")
    date = date_el.get_text(strip=True) if date_el else ""
    
    content_el = soup.select_one("#js_content, .rich_media_content")
    if not content_el:
        return title, author, date, [], ""
    
    # 提取所有图片（全文档搜索）
    images = []
    seen_srcs = set()
    for img_tag in content_el.find_all("img"):
        src = img_tag.get("data-src") or img_tag.get("src") or ""
        if not src or src in seen_srcs:
            continue
        seen_srcs.add(src)
        # 过滤掉表情、图标等小图
        if "emotion" in src or "emoji" in src:
            continue
        images.append({"src": src, "idx": len(images)})
    
    # 提取文本段落
    seen_texts = set()
    paragraphs = []
    for elem in content_el.find_all(["p", "section"], recursive=True):
        text = elem.get_text(strip=True)
        if not text or len(text) < 3:
            continue
        h = text[:50]
        if h in seen_texts:
            continue
        seen_texts.add(h)
        if re.match(r'^[\s\d\W]+$', text):
            continue
        if "展开全文" in text:
            continue
        paragraphs.append(text)
    
    content = "\n\n".join(paragraphs)
    return title, author, date, images, content


def download_image(img_info, article_dir, idx):
    """下载单张图片"""
    src = img_info["src"]
    try:
        r = requests.get(src, timeout=15, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })
        if r.status_code != 200:
            return None
        
        # 从URL推断扩展名
        ext = ".jpg"
        if "wx_fmt=" in src:
            fmt = src.split("wx_fmt=")[-1].split("&")[0].split("?")[0]
            if fmt in ("png", "gif", "jpeg", "webp", "bmp"):
                ext = f".{fmt}"
        elif ".png" in src:
            ext = ".png"
        elif ".gif" in src:
            ext = ".gif"
        
        # 文件名
        fname = f"img_{idx:02d}{ext}"
        fpath = article_dir / fname
        with open(fpath, "wb") as f:
            f.write(r.content)
        return fname
    except:
        return None


async def download_articles():
    print("🚀 启动 Playwright 浏览器...")
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            viewport={"width": 1280, "height": 900},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        )
        page = await context.new_page()
        
        # 1️⃣ 搜索
        query = urllib.parse.quote("晟贤堂风水研究院 兰志勇")
        url = f"https://weixin.sogou.com/weixin?type=2&query={query}&ie=utf8"
        print(f"📡 搜索...")
        await page.goto(url, timeout=20000, wait_until="domcontentloaded")
        await page.wait_for_timeout(3000)
        
        # 2️⃣ 提取链接
        html = await page.content()
        soup = BeautifulSoup(html, "html.parser")
        
        articles = []
        seen_titles = set()
        for item in soup.select(".news-box, .wx-rb-wrapper, .txt-box"):
            title_el = item.select_one("h3 a, .tit a, .title a")
            if not title_el:
                continue
            href = title_el.get("href", "")
            title = title_el.get_text(strip=True)
            if not title or len(title) < 6 or title in seen_titles:
                continue
            seen_titles.add(title)
            if href.startswith("/"):
                href = "https://weixin.sogou.com" + href
            articles.append({"title": title, "url": href})
        
        print(f"\n📊 找到 {len(articles)} 篇，开始下载（含配图）...\n")
        
        downloaded = []
        for i, art in enumerate(articles, 1):
            print(f"  [{i}/{len(articles)}] {art['title'][:40]}...", end=" ", flush=True)
            
            try:
                # 打开搜狗跳转
                await page.goto(art["url"], timeout=15000, wait_until="domcontentloaded")
                await page.wait_for_timeout(3000)
                
                if "sogou.com" in page.url:
                    direct = await page.query_selector("a[href*='mp.weixin.qq.com']")
                    if direct:
                        real_url = await direct.get_attribute("href")
                        await page.goto(real_url, timeout=20000, wait_until="domcontentloaded")
                        await page.wait_for_timeout(2000)
                    else:
                        await page.wait_for_timeout(5000)
                # 确认到了微信页
                if "mp.weixin.qq.com" not in page.url:
                    print(f"⚠️ 未到微信页: {page.url[:50]}")
                    continue
                
                # 等待微信页面渲染完成
                await page.wait_for_timeout(2000)
                
                # 触发懒加载图片 - 滚动到底部再回顶部
                await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                await page.wait_for_timeout(2000)
                await page.evaluate("window.scrollTo(0, 0)")
                await page.wait_for_timeout(2000)
                
                # 手动设置data-src到src触发加载
                await page.evaluate("""() => {
                    const imgs = document.querySelectorAll('#js_content img[data-src]');
                    imgs.forEach(img => { if(!img.src) img.src = img.dataset.src; });
                }""")
                await page.wait_for_timeout(3000)
                
                # 提取内容+图片
                html = await page.content()
                title, author, pub_date, images, content = clean_wechat_content(html)
                
                if not title:
                    title = art["title"]
                if not content:
                    print("⚠️ 空内容")
                    continue
                
                clean_title = re.sub(r'[\\/:*?"<>|]', '', title).strip() or art["title"][:30]
                article_dir = OUTPUT_DIR / clean_title[:30]
                os.makedirs(article_dir, exist_ok=True)
                
                # 下载图片
                local_images = []
                if images:
                    print(f"\n      配图{len(images)}张...", end=" ", flush=True)
                    for img_info in images:
                        fname = download_image(img_info, article_dir, img_info["idx"])
                        if fname:
                            local_images.append(fname)
                    print(f"下载{len(local_images)}张", end=" ", flush=True)
                
                # 构建markdown（图片用本地路径）
                md_images = ""
                for fname in local_images:
                    md_images += f"\n![配图]({clean_title[:30]}/{fname})\n"
                
                md = f"""---
title: {title}
source: 搜狗微信
author: {author or "晟贤堂"}
date: {pub_date or ""}
url: {page.url}
tags: [形家风水, 兰志勇, 晟贤堂]
images: {len(local_images)}
---

# {title}

> 来源：{author or "晟贤堂"} | {pub_date or ""}

{content}

{md_images}

---
*采集时间：2026-07-26*
"""
                md_path = article_dir / f"{clean_title[:30]}.md"
                with open(md_path, "w", encoding="utf-8") as f:
                    f.write(md)
                
                # 也保存一份在父目录（纯文字版）
                md_simple = OUTPUT_DIR / f"{clean_title[:30]}.md"
                with open(md_simple, "w", encoding="utf-8") as f:
                    f.write(md)
                
                size = os.path.getsize(md_simple)
                downloaded.append({"title": title, "file": str(md_simple), "size": size, "images": len(local_images)})
                print(f"✅ ({size//1024}KB, {len(local_images)}图)")
                
            except Exception as e:
                print(f"❌ {e}")
            
            await page.wait_for_timeout(1500)
        
        print(f"\n{'='*50}")
        print(f"📋 下载完成：{len(downloaded)} 篇（含配图）")
        for d in downloaded:
            print(f"  ✅ {d['title'][:40]} ({d['size']//1024}KB, {d['images']}张图)")
        print(f"📁 {OUTPUT_DIR}")
        
        await browser.close()
        return downloaded

if __name__ == "__main__":
    asyncio.run(download_articles())
