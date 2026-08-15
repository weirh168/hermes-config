#!/usr/bin/env python3
"""
分批下载：每次启动新浏览器下载一篇，稳定不崩
"""
import asyncio, json, os, re, requests, urllib.parse
from pathlib import Path
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright

OUTPUT_DIR = Path("E:/课程/命理知识库/06_外部收集/兰志勇_公众号文章")
os.makedirs(OUTPUT_DIR, exist_ok=True)
RECORD_FILE = OUTPUT_DIR / "_downloaded_titles.json"
URL_FILE = OUTPUT_DIR / "_article_urls.json"

def norm_title(t):
    """标准化标题用于对比：统一标点、去除空格"""
    t = t.replace(':', '：').replace(':', '：')
    t = t.replace(',', '，').replace(',', '，')
    t = t.replace('?', '？').replace('?', '？')
    t = t.replace('!', '！').replace('!', '！')
    t = t.replace('(', '（').replace(')', '）')
    t = t.replace('(', '（').replace(')', '）')
    t = re.sub(r'\s+', '', t)
    return t.strip()

# 已下载记录（标准化）
downloaded_titles = set()
if RECORD_FILE.exists():
    with open(RECORD_FILE) as f:
        downloaded_titles = {norm_title(t) for t in json.load(f)}

# 读取URL列表
if URL_FILE.exists():
    with open(URL_FILE) as f:
        ARTICLES = json.load(f)
    print(f"📋 读取URL列表：{len(ARTICLES)} 篇")
else:
    ARTICLES = []
    print("⚠️ 没有URL列表文件，先搜索")

def save_record():
    with open(RECORD_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted(list(downloaded_titles)), f, ensure_ascii=False)


def is_downloaded(title):
    return norm_title(title) in downloaded_titles

def clean_content(html):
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
    images = []
    seen_srcs = set()
    for img_tag in content_el.find_all("img"):
        src = img_tag.get("data-src") or img_tag.get("src") or ""
        if not src or src in seen_srcs or "emotion" in src:
            continue
        seen_srcs.add(src)
        images.append({"src": src, "idx": len(images)})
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
        if re.match(r'^[\s\d\W]+$', text) or "展开全文" in text:
            continue
        paragraphs.append(text)
    return title, author, date, images, "\n\n".join(paragraphs)

def download_image(src, article_dir, idx):
    try:
        r = requests.get(src, timeout=15, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })
        if r.status_code != 200:
            return None
        ext = ".jpg"
        if "wx_fmt=" in src:
            fmt = src.split("wx_fmt=")[-1].split("&")[0].split("?")[0]
            if fmt in ("png", "gif", "jpeg", "webp", "bmp"):
                ext = f".{fmt}"
        fname = f"img_{idx:02d}{ext}"
        with open(article_dir / fname, "wb") as f:
            f.write(r.content)
        return fname
    except:
        return None

async def download_one(art):
    """单独下载一篇文章，用全新浏览器"""
    title_text = art["title"]
    url = art["url"]
    
    # 已下载跳过
    if is_downloaded(title_text):
        return "skip"
    
    print(f"  📥 {title_text[:40]}...", end=" ", flush=True)
    
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            ctx = await browser.new_context(
                viewport={"width": 1280, "height": 900},
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            )
            page = await ctx.new_page()
            
            await page.goto(url, timeout=20000, wait_until="domcontentloaded")
            await page.wait_for_timeout(3000)
            
            if "sogou.com" in page.url:
                direct = await page.query_selector("a[href*='mp.weixin.qq.com']")
                if direct:
                    real_url = await direct.get_attribute("href")
                    await page.goto(real_url, timeout=20000, wait_until="domcontentloaded")
                else:
                    await page.wait_for_timeout(5000)
            
            if "mp.weixin.qq.com" not in page.url:
                await browser.close()
                return "fail"
            
            # 懒加载
            await page.wait_for_timeout(2000)
            await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            await page.wait_for_timeout(2000)
            await page.evaluate("window.scrollTo(0, 0)")
            await page.wait_for_timeout(1500)
            await page.evaluate("""() => {
                document.querySelectorAll('#js_content img[data-src]').forEach(img => {
                    if(!img.src) img.src = img.dataset.src;
                });
            }""")
            await page.wait_for_timeout(3000)
            
            html = await page.content()
            title, author, pub_date, images, content = clean_content(html)
            if not title:
                title = title_text
            if not content:
                await browser.close()
                return "empty"
            
            clean_title = re.sub(r'[\\/:*?"<>|]', '', title).strip()[:30]
            article_dir = OUTPUT_DIR / clean_title
            os.makedirs(article_dir, exist_ok=True)
            
            local_imgs = []
            if images:
                for img_info in images:
                    fn = download_image(img_info["src"], article_dir, img_info["idx"])
                    if fn:
                        local_imgs.append(fn)
            
            md_imgs = "\n".join(f"![配图]({clean_title}/{fn})" for fn in local_imgs)
            md = f"""---
title: {title}
source: {author or "晟贤堂"}
date: {pub_date or ""}
url: {page.url}
tags: [形家风水, 兰志勇, 晟贤堂]
images: {len(local_imgs)}
---

# {title}

> {author or "晟贤堂"} | {pub_date or ""}

{content}

{md_imgs}

---
*采集：2026-07-26*
"""
            with open(article_dir / f"{clean_title}.md", "w", encoding="utf-8") as f:
                f.write(md)
            with open(OUTPUT_DIR / f"{clean_title}.md", "w", encoding="utf-8") as f:
                f.write(md)
            
            downloaded_titles.add(norm_title(title))
            save_record()
            
            await browser.close()
            print(f"✅ ({len(local_imgs)}图)")
            return "ok"
            
    except Exception as e:
        print(f"❌ {e}")
        return "error"


async def search_first():
    """先搜索获取全部URL"""
    print("🔍 搜索文章列表（首次需执行）...")
    from playwright.async_api import async_playwright
    
    SEARCH_QUERIES = [
        "晟贤堂风水研究院", "晟贤堂 兰志勇",
        "兰志勇 风水", "晟贤堂 形家",
        "晟贤堂 阴宅", "晟贤堂 寻龙点穴",
        "兰志勇 形家风水",
    ]
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        ctx = await browser.new_context(
            viewport={"width": 1280, "height": 900},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        )
        page = await ctx.new_page()
        
        all_articles = []
        seen = set()
        
        for q in SEARCH_QUERIES:
            url = f"https://weixin.sogou.com/weixin?type=2&query={urllib.parse.quote(q)}&ie=utf8"
            await page.goto(url, timeout=20000, wait_until="domcontentloaded")
            await page.wait_for_timeout(3000)
            
            for pg in range(1, 6):
                html = await page.content()
                soup = BeautifulSoup(html, "html.parser")
                for item in soup.select(".news-box, .wx-rb-wrapper, .txt-box"):
                    t = item.select_one("h3 a, .tit a, .title a")
                    if not t:
                        continue
                    href = t.get("href", "")
                    title = t.get_text(strip=True)
                    if not href or not title or len(title) < 5 or href in seen:
                        continue
                    seen.add(href)
                    if href.startswith("/"):
                        href = "https://weixin.sogou.com" + href
                    all_articles.append({"title": title, "url": href})
                
                nxt = await page.query_selector("#sogou_next, .next, a:has-text('下一页')")
                if not nxt:
                    break
                await nxt.click()
                await page.wait_for_timeout(4000)
            
            print(f"  {q[:12]} → {len(all_articles)} 篇")
        
        await browser.close()
    
    # 保存
    with open(URL_FILE, "w", encoding="utf-8") as f:
        json.dump(all_articles, f, ensure_ascii=False, indent=2)
    print(f"\n📊 共 {len(all_articles)} 篇，已保存到 {URL_FILE}")
    return all_articles


async def main():
    global ARTICLES
    import urllib.parse
    
    if not ARTICLES:
        ARTICLES = await search_first()
    
    # 过滤已下载
    todo = [a for a in ARTICLES if not is_downloaded(a["title"])]
    done_count = len(ARTICLES) - len(todo)
    
    print(f"\n📊 总计 {len(ARTICLES)} 篇，已完成 {done_count} 篇，待下载 {len(todo)} 篇")
    
    if not todo:
        print("✅ 全部完成！")
        return
    
    # 批量下载（每次新浏览器）
    batch_size = 15  # 每批15篇，减少崩的概率
    for start in range(0, len(todo), batch_size):
        batch = todo[start:start + batch_size]
        print(f"\n{'='*50}")
        print(f"📦 批次 {start//batch_size + 1}/{(len(todo)-1)//batch_size + 1}")
        print(f"{'='*50}")
        
        for art in batch:
            result = await download_one(art)
            if result == "ok":
                done_count += 1
            await asyncio.sleep(1)  # 间隔1秒
        
        print(f"  批次完成，累计 {done_count}/{len(ARTICLES)} 篇")
    
    print(f"\n✅ 全部完成！共下载 {done_count} 篇")

if __name__ == "__main__":
    asyncio.run(main())
