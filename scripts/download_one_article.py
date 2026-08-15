#!/usr/bin/env python3
"""
下载单篇文章（独立进程，每篇新浏览器+设置cookie避免反爬）
用法: python download_one_article.py <url> <title>
"""
import sys, json, os, re, requests, urllib.parse
from pathlib import Path
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

OUTPUT_DIR = Path("E:/课程/命理知识库/06_外部收集/兰志勇_公众号文章")
os.makedirs(OUTPUT_DIR, exist_ok=True)
RECORD_FILE = OUTPUT_DIR / "_downloaded_titles.json"

def norm_title(t):
    t = t.replace('：', '：').replace('：', '：')
    t = t.replace('，', '，').replace('，', '，')
    t = t.replace('？', '？').replace('？', '？')
    t = re.sub(r'\s+', '', t)
    return t.strip()

def download_one(url, title_text):
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            ctx = browser.new_context(
                viewport={"width": 1280, "height": 900},
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            )
            page = ctx.new_page()
            
            # 先搜搜狗首页设cookie
            page.goto("https://weixin.sogou.com/", timeout=15000, wait_until="domcontentloaded")
            page.wait_for_timeout(1000)
            
            # 再访问目标链接
            page.goto(url, timeout=20000, wait_until="domcontentloaded")
            page.wait_for_timeout(3000)
            
            # 反爬检测
            if "antispider" in page.url:
                # 用搜索页再刷一次cookie
                sq = urllib.parse.quote("晟贤堂风水研究院")
                page.goto(f"https://weixin.sogou.com/weixin?type=2&query={sq}", timeout=15000, wait_until="domcontentloaded")
                page.wait_for_timeout(3000)
                page.goto(url, timeout=20000, wait_until="domcontentloaded")
                page.wait_for_timeout(3000)
            
            # 找微信链接
            if "sogou.com" in page.url and "antispider" not in page.url:
                direct = page.query_selector("a[href*='mp.weixin.qq.com']")
                if direct:
                    real_url = direct.get_attribute("href")
                    page.goto(real_url, timeout=20000, wait_until="domcontentloaded")
                else:
                    page.wait_for_timeout(5000)
            
            if "mp.weixin.qq.com" not in page.url:
                browser.close()
                print(f"FAIL|not_wechat|{page.url[:60]}", flush=True)
                return "fail"
            
            # 懒加载
            page.wait_for_timeout(2000)
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            page.wait_for_timeout(2000)
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_timeout(1500)
            page.evaluate("""() => {
                document.querySelectorAll('#js_content img[data-src]').forEach(img => {
                    if(!img.src) img.src = img.dataset.src;
                });
            }""")
            page.wait_for_timeout(3000)
            
            html = page.content()
            soup = BeautifulSoup(html, "html.parser")
            
            title_el = soup.select_one("#activity-name, .rich_media_title")
            title = title_el.get_text(strip=True) if title_el else title_text
            author_el = soup.select_one("#js_name, .rich_media_meta_nickname")
            author = author_el.get_text(strip=True) if author_el else ""
            date_el = soup.select_one("#publish_time")
            date = date_el.get_text(strip=True) if date_el else ""
            content_el = soup.select_one("#js_content, .rich_media_content")
            
            if not content_el:
                browser.close()
                print("FAIL|no_content", flush=True)
                return "empty"
            
            # 图片
            images = []
            seen_srcs = set()
            for img_tag in content_el.find_all("img"):
                src = img_tag.get("data-src") or img_tag.get("src") or ""
                if not src or src in seen_srcs or "emotion" in src:
                    continue
                seen_srcs.add(src)
                images.append({"src": src, "idx": len(images)})
            
            # 文本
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
            
            content = "\n\n".join(paragraphs)
            if not content:
                browser.close()
                print("FAIL|empty_content", flush=True)
                return "empty"
            
            clean_title = re.sub(r'[\\/:*?"<>|]', '', title).strip()[:30]
            article_dir = OUTPUT_DIR / clean_title
            os.makedirs(article_dir, exist_ok=True)
            
            local_imgs = []
            for img_info in images:
                try:
                    r = requests.get(img_info["src"], timeout=15, headers={
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                    })
                    if r.status_code == 200:
                        ext = ".jpg"
                        if "wx_fmt=" in img_info["src"]:
                            fmt = img_info["src"].split("wx_fmt=")[-1].split("&")[0].split("?")[0]
                            if fmt in ("png", "gif", "jpeg", "webp", "bmp"):
                                ext = f".{fmt}"
                        fname = f"img_{img_info['idx']:02d}{ext}"
                        with open(article_dir / fname, "wb") as f:
                            f.write(r.content)
                        local_imgs.append(fname)
                except:
                    pass
            
            md_imgs = "\n".join(f"![配图]({clean_title}/{fn})" for fn in local_imgs)
            md = f"""---
title: {title}
source: {author or "晟贤堂"}
date: {date or ""}
url: {page.url}
tags: [形家风水, 兰志勇, 晟贤堂]
images: {len(local_imgs)}
---

# {title}

> {author or "晟贤堂"} | {date or ""}

{content}

{md_imgs}

---
*采集：2026-07-26*
"""
            with open(article_dir / f"{clean_title}.md", "w", encoding="utf-8") as f:
                f.write(md)
            with open(OUTPUT_DIR / f"{clean_title}.md", "w", encoding="utf-8") as f:
                f.write(md)
            
            record = []
            if RECORD_FILE.exists():
                with open(RECORD_FILE) as f:
                    record = json.load(f)
            normalized = norm_title(title)
            if normalized not in record:
                record.append(normalized)
                with open(RECORD_FILE, "w", encoding="utf-8") as f:
                    json.dump(sorted(record), f, ensure_ascii=False)
            
            browser.close()
            print(f"OK|{title}|{len(local_imgs)}图", flush=True)
            return "ok"
            
    except Exception as e:
        print(f"ERR|{title_text[:30]}|{e}", flush=True)
        return "error"

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("用法: python download_one_article.py <url> <title>")
        sys.exit(1)
    download_one(sys.argv[1], sys.argv[2])
