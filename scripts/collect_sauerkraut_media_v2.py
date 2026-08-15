#!/usr/bin/env python3
"""
酸菜素材采集 v2 — 用 Scrapling 绕过反爬采集图片
用法: python collect_sauerkraut_media_v2.py [关键词] [数量]
"""
import sys, os, json, time, hashlib, re, requests
from pathlib import Path
from scrapling import Fetcher
from urllib.parse import quote

OUT_DIR = "F:/风水/采集图片/酸菜素材"
os.makedirs(OUT_DIR, exist_ok=True)

def download_img(url, prefix="img"):
    """下载图片"""
    ext = ".jpg"
    if url: ext = os.path.splitext(url.split("?")[0])[1] or ".jpg"
    fname = f"{prefix}_{hashlib.md5(url.encode()).hexdigest()[:8]}{ext}"
    path = f"{OUT_DIR}/{fname}"
    if os.path.exists(path) and os.path.getsize(path) > 1024:
        return path, fname
    try:
        r = requests.get(url, timeout=15, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Referer": "https://www.baidu.com/"
        })
        if r.status_code == 200 and len(r.content) > 2048:
            with open(path, "wb") as f:
                f.write(r.content)
            return path, fname
    except:
        pass
    return None, None

def fetch(fetcher, url):
    """安全fetch"""
    try:
        return fetcher.get(url)
    except:
        return None

def collect(keyword="酸菜", limit=15):
    """采集酸菜素材"""
    print(f"🔍 采集: {keyword}")
    print(f"📂 保存到: {OUT_DIR}")
    
    fetcher = Fetcher()
    all_results = []

    # 通用函数：获取页面文本
    def page_text(url):
        p = fetch(fetcher, url)
        return p.body.decode('utf-8', errors='replace') if p else ""

    # 1. Scrapling 搜百度图片
    print("\n📷 百度图片 (Scrapling)...")
    body = page_text(f"https://image.baidu.com/search/index?tn=baiduimage&word={quote(keyword)}")
    if body:
        srcs = re.findall(r'thumbURL["\']?\s*[:=]\s*["\']([^"\']+)["\']', body)
        for src in srcs[:limit]:
            path, fname = download_img(src, "bd")
            if path:
                kb = os.path.getsize(path) // 1024
                all_results.append({"来源":"百度","文件":fname,"大小":f"{kb}KB"})
                print(f"  ✅ {fname} ({kb}KB)")

    # 2. 百度网页搜索（酸菜相关文章链接）
    print("\n🔗 百度网页...")
    body = page_text(f"https://www.baidu.com/s?wd={quote(keyword + ' 做法 美食')}")
    if body:
        links = re.findall(r'<a[^>]*href="(https?://[^"]+)"[^>]*>(.*?)</a>', body, re.DOTALL)
        seen = set()
        for href, text in links:
            if "酸菜" in text and href not in seen:
                seen.add(href)
                clean = re.sub(r'<[^>]+>', '', text).strip()[:40]
                all_results.append({"来源":"网页","链接":href[:80],"标题":clean})
                print(f"  📄 {clean}")

    # 3. B站搜索
    print("\n🎬 B站...")
    body = page_text(f"https://search.bilibili.com/all?keyword={quote(keyword)}&order=click")
    if body:
        imgs = re.findall(r'<img[^>]+src="([^"]+\.(?:jpg|jpeg|png|webp))"', body)[:limit//2]
        titles = re.findall(r'title="([^"]{5,60})"', body)
        for i, src in enumerate(imgs):
            title = titles[i] if i < len(titles) else ""
            path, fname = download_img(src, "bili")
            if path:
                kb = os.path.getsize(path) // 1024
                all_results.append({"来源":"B站","文件":fname,"大小":f"{kb}KB","标题":title[:40]})
                print(f"  ✅ {fname} ({kb}KB) - {title[:30]}")

    # 汇总
    print(f"\n{'='*40}")
    print(f"✅ 共采集 {len(all_results)} 项")
    
    if all_results:
        json.dump(all_results, open(f"{OUT_DIR}/索引.json","w",encoding="utf-8"), ensure_ascii=False, indent=2)
        print(f"📝 索引: {OUT_DIR}/索引.json")
    else:
        print("⚠️ 未采集到内容，可能被反爬")

if __name__ == "__main__":
    keyword = sys.argv[1] if len(sys.argv) > 1 else "酸菜 老坛"
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 15
    collect(keyword, limit)
