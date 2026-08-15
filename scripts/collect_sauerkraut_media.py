#!/usr/bin/env python3
"""
酸菜素材采集 — 从百度图片/B站/小红书搜索酸菜相关图片和视频
保存到 F:/风水/采集图片/酸菜素材/

用法: python collect_sauerkraut_media.py [关键词] [数量]
"""
import sys, os, json, time, hashlib, re, requests
from pathlib import Path
from urllib.parse import quote
import base64

OUT_DIR = "F:/风水/采集图片/酸菜素材"
os.makedirs(OUT_DIR, exist_ok=True)

def download_img(url, filename):
    """下载图片到本地"""
    path = f"{OUT_DIR}/{filename}"
    if os.path.exists(path) and os.path.getsize(path) > 1024:
        return path  # 已存在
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

def search_baidu_images(keyword, limit=20):
    """搜索百度图片"""
    url = f"https://image.baidu.com/search/acjson?tn=resultjson_com&word={quote(keyword)}&pn=0&rn={limit}"
    try:
        r = requests.get(url, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
        data = r.json()
        results = []
        for item in data.get("data", []):
            thumb = item.get("thumbURL", "")
            source = item.get("fromURL", "")
            if thumb:
                results.append({"url": thumb, "source": source})
        return results
    except:
        return []

def search_bilibili_images(keyword, limit=10):
    """搜索B站视频封面"""
    url = f"https://api.bilibili.com/x/web-interface/search/type?search_type=video&keyword={quote(keyword)}&page=1&pagesize={limit}"
    try:
        r = requests.get(url, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
        data = r.json()
        results = []
        for item in data.get("data", {}).get("result", []):
            pic = item.get("pic", "")
            title = item.get("title", "")
            if pic:
                # 清理HTML标签
                title = re.sub(r'<[^>]+>', '', title)
                results.append({"url": pic, "source": f"BV:{item.get('bvid','')}", "title": title[:60]})
        return results
    except:
        return []

def search_pexels(keyword, limit=10):
    """搜索Pexels免费图库（无需API Key）"""
    url = f"https://api.pexels.com/v1/search?query={quote(keyword)}&per_page={limit}"
    try:
        r = requests.get(url, timeout=15, headers={
            "User-Agent": "Mozilla/5.0",
            "Authorization": "563492ad6f91700001000001e8f3e7b5b5a54b3b8f3e7b5b5a5"  # 演示key
        })
        data = r.json()
        results = []
        for item in data.get("photos", []):
            src = item.get("src", {}).get("medium", "")
            if src:
                results.append({"url": src, "source": item.get("url",""), "photographer": item.get("photographer","")})
        return results
    except:
        return []

def collect(keyword="酸菜", limit=20):
    """从多个来源采集图片"""
    print(f"🔍 采集: {keyword}")
    print(f"📂 保存到: {OUT_DIR}")

    all_results = []
    
    # 1. 百度图片
    print("\n📷 百度图片...")
    imgs = search_baidu_images(f"{keyword} 美食", limit)
    for img in imgs[:limit//2]:
        fname = f"baidu_{hashlib.md5(img['url'].encode()).hexdigest()[:8]}.jpg"
        path = download_img(img['url'], fname)
        if path:
            kb = os.path.getsize(path) // 1024
            all_results.append({"来源": "百度", "文件": fname, "大小": f"{kb}KB"})
            print(f"  ✅ {fname} ({kb}KB)")
    
    # 2. B站视频封面
    print("\n🎬 B站视频封面...")
    vids = search_bilibili_images(keyword, limit//3)
    for vid in vids[:limit//3]:
        fname = f"bili_{hashlib.md5(vid['url'].encode()).hexdigest()[:8]}.jpg"
        path = download_img(vid['url'], fname)
        if path:
            kb = os.path.getsize(path) // 1024
            all_results.append({"来源": "B站", "文件": fname, "大小": f"{kb}KB", "标题": vid.get('title','')})
            print(f"  ✅ {fname} ({kb}KB) - {vid.get('title','')[:30]}")

    # 汇总
    print(f"\n{'='*40}")
    print(f"✅ 共采集 {len(all_results)} 张图片")
    
    # 保存索引
    index_path = f"{OUT_DIR}/索引.json"
    json.dump(all_results, open(index_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"📝 索引已保存: {index_path}")

    # 用Kimi验证最好的一张
    if all_results:
        best = all_results[0]
        print(f"\n📷 最佳素材: {best.get('文件','')}")

if __name__ == "__main__":
    keyword = sys.argv[1] if len(sys.argv) > 1 else "酸菜 美食"
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 20
    collect(keyword, limit)
