#!/usr/bin/env python3
"""
同会话下载：单浏览器会话跑完全部，崩了重跑自动跳过已下载
"""
import asyncio, json, os, re, urllib.parse, requests, time
from pathlib import Path
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright

OUTPUT_DIR = Path("E:/课程/命理知识库/06_外部收集/兰志勇_公众号文章")
os.makedirs(OUTPUT_DIR, exist_ok=True)
RECORD_FILE = OUTPUT_DIR / "_downloaded_titles.json"
URL_FILE = OUTPUT_DIR / "_article_urls.json"

def norm(t):
    for a, b in [('：','：'),('，','，'),('？','？'),('!','！'),('(','（'),(')','）'),(' ',''),('\u3000','')]:
        t = t.replace(a, b)
    return t.strip()

def save_record(titles):
    with open(RECORD_FILE, "w") as f:
        json.dump(sorted(list(titles)), f, ensure_ascii=False)

def dl_img(src, d, idx):
    try:
        r = requests.get(src, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200: return None
        ext = ".jpg"
        if "wx_fmt=" in src:
            fmt = src.split("wx_fmt=")[-1].split("&")[0]
            if fmt in ("png","gif","jpeg","webp","bmp"): ext = f".{fmt}"
        fn = f"img_{idx:02d}{ext}"
        with open(d/fn, "wb") as f: f.write(r.content)
        return fn
    except: return None

async def main():
    print("🚀 启动...")
    
    downloaded = set()
    if RECORD_FILE.exists():
        downloaded = set(json.loads(RECORD_FILE.read_text()))
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        ctx = await browser.new_context(
            viewport={"width": 1280, "height": 900},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        )
        page = await ctx.new_page()
        
        # 搜狗首页设cookie
        await page.goto("https://weixin.sogou.com/", timeout=15000, wait_until="domcontentloaded")
        await page.wait_for_timeout(2000)
        
        # 多关键词搜索
        SEARCH_QUERIES = [
            "晟贤堂风水研究院", "晟贤堂 兰志勇", "兰志勇 风水",
            "晟贤堂 形家", "晟贤堂 阴宅", "晟贤堂 寻龙点穴", "兰志勇 形家风水",
        ]
        
        all_links = []
        seen = set()
        
        for q in SEARCH_QUERIES:
            sq = urllib.parse.quote(q)
            print(f"\n🔍 {q}")
            await page.goto(f"https://weixin.sogou.com/weixin?type=2&query={sq}&ie=utf8",
                            timeout=20000, wait_until="domcontentloaded")
            await page.wait_for_timeout(3000)
            
            for pg in range(1, 8):
                html = await page.content()
                soup = BeautifulSoup(html, "html.parser")
                for item in soup.select(".news-box, .wx-rb-wrapper, .txt-box"):
                    el = item.select_one("h3 a, .tit a")
                    if not el: continue
                    href = el.get("href","")
                    title = el.get_text(strip=True)
                    if not href or not title or len(title) < 5 or title in seen: continue
                    seen.add(title)
                    if href.startswith("/"): href = "https://weixin.sogou.com" + href
                    all_links.append({"title": title, "url": href})
                
                nxt = await page.query_selector("#sogou_next, a:has-text('下一页')")
                if not nxt: break
                await nxt.click()
                await page.wait_for_timeout(4000)
        
        print(f"\n📊 共 {len(all_links)} 篇")
        
        todo = [a for a in all_links if norm(a["title"]) not in downloaded]
        done = len(all_links) - len(todo)
        print(f"📊 已下载 {done}，待下载 {len(todo)}")
        
        if not todo:
            print("✅ 全部完成")
            await browser.close()
            return
        
        ok = 0
        for i, art in enumerate(todo):
            title = art["title"]
            url = art["url"]
            
            print(f"\n[{done+ok+1}/{len(all_links)}] {title[:40]}...", end=" ", flush=True)
            
            try:
                await page.goto(url, timeout=15000, wait_until="domcontentloaded")
                await page.wait_for_timeout(3000)
                
                if "antispider" in page.url:
                    await page.goto(f"https://weixin.sogou.com/weixin?type=2&query={urllib.parse.quote('晟贤堂')}",
                                    timeout=15000, wait_until="domcontentloaded")
                    await page.wait_for_timeout(3000)
                    await page.goto(url, timeout=15000, wait_until="domcontentloaded")
                    await page.wait_for_timeout(3000)
                
                if "antispider" in page.url:
                    print("❌ 反爬", end=""); continue
                
                if "sogou.com" in page.url:
                    direct = await page.query_selector("a[href*='mp.weixin.qq.com']")
                    if direct:
                        real = await direct.get_attribute("href")
                        await page.goto(real, timeout=20000, wait_until="domcontentloaded")
                        await page.wait_for_timeout(2000)
                    else:
                        await page.wait_for_timeout(5000)
                
                if "mp.weixin.qq.com" not in page.url:
                    print("⚠️ 非微信页", end=""); continue
                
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
                soup = BeautifulSoup(html, "html.parser")
                
                t_el = soup.select_one("#activity-name, .rich_media_title")
                at = t_el.get_text(strip=True) if t_el else title
                a_el = soup.select_one("#js_name")
                author = a_el.get_text(strip=True) if a_el else ""
                d_el = soup.select_one("#publish_time")
                pd = d_el.get_text(strip=True) if d_el else ""
                c_el = soup.select_one("#js_content, .rich_media_content")
                
                if not c_el: print("⚠️ 无内容", end=""); continue
                
                imgs = []
                ss = set()
                for img in c_el.find_all("img"):
                    s = img.get("data-src") or img.get("src") or ""
                    if not s or s in ss or "emotion" in s: continue
                    ss.add(s); imgs.append({"src": s, "idx": len(imgs)})
                
                st = set(); ps = []
                for e in c_el.find_all(["p","section"], recursive=True):
                    t = e.get_text(strip=True)
                    if not t or len(t) < 3: continue
                    h = t[:50]
                    if h in st: continue
                    st.add(h)
                    if re.match(r'^[\s\d\W]+$', t) or "展开全文" in t: continue
                    ps.append(t)
                
                ct = "\n\n".join(ps)
                if not ct: print("⚠️ 空文本", end=""); continue
                
                ct2 = re.sub(r'[\\/:*?"<>|]', '', at).strip()[:30]
                ad = OUTPUT_DIR / ct2
                os.makedirs(ad, exist_ok=True)
                
                li = []
                for img in imgs:
                    fn = dl_img(img["src"], ad, img["idx"])
                    if fn: li.append(fn)
                
                mi = "\n".join(f"![配图]({ct2}/{fn})" for fn in li)
                md = f"""---
title: {at}
source: {author or "晟贤堂"}
date: {pd or ""}
url: {page.url}
tags: [形家风水, 兰志勇, 晟贤堂]
images: {len(li)}
---

# {at}

> {author or "晟贤堂"} | {pd or ""}

{ct}

{mi}

---
*采集：2026-07-26*
"""
                with open(ad/f"{ct2}.md", "w", encoding="utf-8") as f: f.write(md)
                with open(OUTPUT_DIR/f"{ct2}.md", "w", encoding="utf-8") as f: f.write(md)
                
                downloaded.add(norm(at))
                save_record(downloaded)
                ok += 1
                print(f"✅ ({len(li)}图)", end="")
                
            except Exception as e:
                print(f"💥 {e}", end="")
            
            await page.wait_for_timeout(1500)
        
        print(f"\n\n📋 本批 {ok}/{len(todo)}，累计 {done+ok}/{len(all_links)}")
        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
