#!/usr/bin/env python3
"""
酸菜全网采集 — Playwright+Stealth + unified_search
采集百度图片、B站封面、小红书/知乎/微博/微信文本

用法: python acid_crawl.py [关键词] [图片数量] [文本数量]
"""
import sys, os, json, time, hashlib, re, requests, subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright
from playwright_stealth import Stealth

OUT_DIR = "E:/课程/酸菜素材"
os.makedirs(OUT_DIR, exist_ok=True)

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"

def download(url, prefix="img"):
    if not url or not url.startswith("http"): return None
    ext = os.path.splitext(url.split("?")[0].split("/")[-1])[1] or ".jpg"
    if len(ext) > 5: ext = ".jpg"
    fname = f"{prefix}_{hashlib.md5(url.encode()).hexdigest()[:8]}{ext}"
    path = f"{OUT_DIR}/{fname}"
    if os.path.exists(path) and os.path.getsize(path) > 1024: return path
    try:
        r = requests.get(url, timeout=15, headers={"User-Agent": UA,
            "Referer": "https://www.baidu.com/"})
        if r.status_code == 200 and len(r.content) > 2048:
            with open(path, "wb") as f: f.write(r.content)
            return path
    except: pass
    return None

def crawl_baidu_images(page, keyword, limit=10):
    """百度图片"""
    print("📷 百度图片...", flush=True)
    results = []
    page.goto(f"https://image.baidu.com/search/index?tn=baiduimage&word={keyword}",
              wait_until="domcontentloaded", timeout=20000)
    page.wait_for_timeout(2000)
    for _ in range(3):
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(1500)
    urls = page.evaluate('''() => {
        const imgs = document.querySelectorAll("img");
        const seen = new Set(), res = [];
        imgs.forEach(img => {
            const src = img.getAttribute("data-imgurl") || img.src || "";
            if (src.startsWith("http") && !src.includes("baidu.com/img")) {
                const k = src.split("?")[0].slice(0,40);
                if (!seen.has(k)) { seen.add(k); res.push(src); }
            }
        });
        return res.slice(0,20);
    }''')
    for src in urls[:limit]:
        path = download(src, "bd")
        if path: results.append({"来源":"百度图片","文件":os.path.basename(path),
            "大小":f"{os.path.getsize(path)//1024}KB"})
    return results

def crawl_bilibili_covers(page, keyword, limit=6):
    """B站视频封面"""
    print("🎬 B站封面...", flush=True)
    results = []
    page.goto(f"https://search.bilibili.com/all?keyword={keyword}&order=click",
              wait_until="domcontentloaded", timeout=20000)
    page.wait_for_timeout(2000)
    page.evaluate("window.scrollTo(0, 800)")
    page.wait_for_timeout(1000)
    urls = page.evaluate('''() => {
        const imgs = document.querySelectorAll("img");
        return Array.from(imgs).map(i => i.src).filter(s =>
            s.includes("hdslb.com/bfs/archive") || s.includes("hdslb.com/bfs/fs"));
    }''')
    titles = page.evaluate('''() => {
        const els = document.querySelectorAll("a.title");
        return Array.from(els).slice(0,10).map(e => e.textContent.trim().slice(0,40));
    }''')
    for i, src in enumerate(urls[:limit]):
        path = download(src, "bili")
        if path:
            title = titles[i] if i < len(titles) else ""
            results.append({"来源":"B站","文件":os.path.basename(path),
                "大小":f"{os.path.getsize(path)//1024}KB","标题":title})
    return results

def crawl_text(keyword, count=5):
    """用 unified_search 采文本"""
    print("📝 全网文本搜索...", flush=True)
    results = []
    try:
        r = subprocess.run(
            [sys.executable, "C:/Users/P15/AppData/Local/hermes/scripts/unified_search.py", keyword, str(count)],
            capture_output=True, text=True, timeout=25
        )
        # 提取stdout中的JSON
        out = r.stdout
        json_start = out.find("\n{")
        if json_start >= 0:
            json_str = out[json_start:].strip()
            data = json.loads(json_str)
            for platform, items in data.items():
                if platform == "keyword": continue
                for item in (items or []):
                    results.append({"来源":platform,"标题":item.get("title","")[:60]})
    except Exception as e:
        print(f"  ⚠️ 文本搜索: {str(e)[:30]}", flush=True)
    return results

def main(keyword="酸菜 老坛 零添加", img_limit=10, text_count=5):
    print(f"🔍 采集: {keyword}")
    all_imgs = []
    all_texts = []

    # 图片采集（Playwright+Stealth）
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        Stealth().apply_stealth_sync(page)

        all_imgs += crawl_baidu_images(page, keyword, img_limit)
        all_imgs += crawl_bilibili_covers(page, keyword, img_limit//2)

        browser.close()

    # 文本采集（unified_search）
    all_texts = crawl_text(keyword, text_count)

    # 汇总
    total = len(all_imgs) + len(all_texts)
    print(f"\n{'='*40}")
    print(f"✅ 采集完成: {len(all_imgs)}张图片 + {len(all_texts)}条文本 = {total}项")

    if all_imgs:
        json.dump(all_imgs, open(f"{OUT_DIR}/图片索引.json","w",encoding="utf-8"),
                  ensure_ascii=False, indent=2)
    if all_texts:
        json.dump(all_texts, open(f"{OUT_DIR}/文本索引.json","w",encoding="utf-8"),
                  ensure_ascii=False, indent=2)

    # 知识库
    kb = "# 酸菜素材库\n\n"
    for i, img in enumerate(all_imgs[:20], 1):
        kb += f"{i}. [{img['来源']}] {img.get('标题','') or img['文件']}\n"
    kb += "\n## 文本素材\n"
    for i, txt in enumerate(all_texts[:20], 1):
        kb += f"{i}. [{txt['来源']}] {txt['标题'][:50]}\n"
    Path("E:/课程/国学风水知识库/公众号收集/酸菜素材库.md").write_text(kb, encoding="utf-8")
    print("📝 知识库已更新")

if __name__ == "__main__":
    kw = sys.argv[1] if len(sys.argv) > 1 else "酸菜 老坛 零添加"
    il = int(sys.argv[2]) if len(sys.argv) > 2 else 10
    tc = int(sys.argv[3]) if len(sys.argv) > 3 else 5
    main(kw, il, tc)
