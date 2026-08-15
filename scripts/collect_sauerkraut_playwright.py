#!/usr/bin/env python3
"""
酸菜素材采集 v3 — 用 Playwright 浏览器自动化采集图片+视频
从百度图片、B站搜索酸菜相关素材，下载到本地

用法: python collect_sauerkraut_playwright.py [关键词] [数量]
"""
import sys, os, json, time, hashlib, re, requests
from pathlib import Path
from playwright.sync_api import sync_playwright

OUT_DIR = "F:/风水/采集图片/酸菜素材"
os.makedirs(OUT_DIR, exist_ok=True)

def download_img(url, prefix="img"):
    """下载图片"""
    if not url or not url.startswith("http"):
        return None
    ext = os.path.splitext(url.split("?")[0].split("/")[-1])[1] or ".jpg"
    if len(ext) > 5: ext = ".jpg"
    fname = f"{prefix}_{hashlib.md5(url.encode()).hexdigest()[:8]}{ext}"
    path = f"{OUT_DIR}/{fname}"
    if os.path.exists(path) and os.path.getsize(path) > 1024:
        return path
    try:
        r = requests.get(url, timeout=15, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })
        if r.status_code == 200 and len(r.content) > 2048:
            with open(path, "wb") as f:
                f.write(r.content)
            return path
    except:
        pass
    return None

def collect_baidu_images(page, keyword, limit=10):
    """从百度图片搜索并下载"""
    print("\n📷 百度图片...", flush=True)
    results = []
    search_url = f"https://image.baidu.com/search/index?tn=baiduimage&word={keyword}"
    page.goto(search_url, wait_until="domcontentloaded", timeout=20000)
    page.wait_for_timeout(2000)

    # 滚动加载更多
    for _ in range(3):
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(1500)

    # 提取图片URL
    imgs = page.evaluate("""
        () => {
            const imgs = document.querySelectorAll('img');
            const results = [];
            const seen = new Set();
            imgs.forEach(img => {
                const src = img.getAttribute('data-imgurl') || img.src || '';
                if (src.startsWith('http') && !src.includes('baidu.com/img') && !src.includes('gif')) {
                    const key = src.split('?')[0].slice(0,50);
                    if (!seen.has(key)) { seen.add(key); results.push(src); }
                }
            });
            return results.slice(0, 20);
        }
    """)

    for src in imgs[:limit]:
        path = download_img(src, "bd")
        if path:
            kb = os.path.getsize(path) // 1024
            results.append({"来源":"百度图片","文件":os.path.basename(path),"大小":f"{kb}KB"})
            print(f"  ✅ {os.path.basename(path)} ({kb}KB)", flush=True)
    
    return results

def collect_bilibili(page, keyword, limit=6):
    """从B站搜索酸菜视频并下载封面"""
    print("\n🎬 B站视频封面...", flush=True)
    results = []
    page.goto(f"https://search.bilibili.com/all?keyword={keyword}&order=click", 
              wait_until="domcontentloaded", timeout=20000)
    page.wait_for_timeout(2000)

    videos = page.evaluate("""
        () => {
            const cards = document.querySelectorAll('.bili-video-card, .video-card, [class*="video"]');
            return Array.from(cards).slice(0, 10).map(card => {
                const img = card.querySelector('img');
                const titleEl = card.querySelector('a.title, [title]');
                return {
                    img: img ? (img.getAttribute('src') || '') : '',
                    title: titleEl ? (titleEl.getAttribute('title') || titleEl.textContent || '') : ''
                };
            }).filter(v => v.img.startsWith('http'));
        }
    """)

    for v in videos[:limit]:
        if v['img']:
            path = download_img(v['img'], "bili")
            if path:
                kb = os.path.getsize(path) // 1024
                title = v.get('title','')[:30]
                results.append({"来源":"B站","文件":os.path.basename(path),"大小":f"{kb}KB","标题":title})
                print(f"  ✅ {os.path.basename(path)} ({kb}KB) - {title}", flush=True)

    return results

def collect_zhihu(page, keyword, limit=5):
    """从知乎搜索酸菜相关内容"""
    print("\n📝 知乎...", flush=True)
    results = []
    try:
        page.goto(f"https://www.zhihu.com/search?type=content&q={keyword}", 
                  wait_until="domcontentloaded", timeout=15000)
        page.wait_for_timeout(2000)

        items = page.evaluate("""
            () => {
                const cards = document.querySelectorAll('.Card, [data-za-module]');
                return Array.from(cards).slice(0, 8).map(c => {
                    const link = c.querySelector('a[href*="answer"], a[href*="question"]');
                    const text = c.textContent || '';
                    return { url: link ? link.href : '', text: text.trim().slice(0, 60) };
                }).filter(i => i.text.length > 10);
            }
        """)
        for item in items[:limit]:
            results.append({"来源":"知乎","链接":item['url'][:80],"标题":item['text'][:40]})
            print(f"  📄 {item['text'][:30]}...", flush=True)
    except Exception as e:
        print(f"  ⚠️ 知乎失败: {str(e)[:30]}", flush=True)

    return results

def main(keyword="酸菜 老坛", limit=15):
    """主流程"""
    print(f"🔍 采集: {keyword}")
    print(f"📂 保存到: {OUT_DIR}")

    all_results = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            locale="zh-CN"
        )
        page = context.new_page()

        all_results += collect_baidu_images(page, keyword, limit//2)
        all_results += collect_bilibili(page, keyword, limit//3)
        all_results += collect_zhihu(page, keyword, limit//3)

        browser.close()

    # 保存结果
    print(f"\n{'='*40}")
    print(f"✅ 共采集 {len(all_results)} 项")
    
    if all_results:
        json.dump(all_results, open(f"{OUT_DIR}/索引.json","w",encoding="utf-8"), ensure_ascii=False, indent=2)
        print(f"📝 索引: {OUT_DIR}/索引.json")
        
        # 同步到知识库
        kb = "# 酸菜营销素材库（Playwright采集）\n\n"
        for i, item in enumerate(all_results, 1):
            kb += f"{i}. [{item.get('来源','?')}] {item.get('标题','') or item.get('文件','')}\n"
            if item.get('链接'): kb += f"   链接: {item['链接']}\n"
            kb += "\n"
        kb_path = "E:/课程/国学风水知识库/公众号收集/酸菜素材库.md"
        with open(kb_path, 'w', encoding='utf-8') as f:
            f.write(kb)
        print(f"📝 知识库: {kb_path}")

if __name__ == "__main__":
    keyword = sys.argv[1] if len(sys.argv) > 1 else "酸菜 老坛"
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 15
    main(keyword, limit)
