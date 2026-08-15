#!/usr/bin/env python3
"""Agent-Reach Lite v3 — 补全YouTube/Twitter/RSS"""
import re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from search_bridge import search_bing, search_site

# ========== YouTube字幕提取 ==========
def get_youtube_subtitles(url, lang="zh-Hans"):
    """提取YouTube视频字幕"""
    try:
        import yt_dlp
        ydl_opts = {
            "writesubtitles": True,
            "subtitleslangs": [lang, "en", "zh-Hant"],
            "skip_download": True,
            "quiet": True,
            "no_warnings": True,
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            title = info.get("title", "")
            subtitles = info.get("subtitles", {})
            if lang in subtitles:
                text = "\n".join([s.get("text","") for s in subtitles[lang]])
                return {"title": title, "subtitles": text[:3000], "success": True}
            return {"title": title, "subtitles": "无中文字幕", "success": False}
    except Exception as e:
        return {"success": False, "error": str(e)[:60]}

def search_youtube(keyword, max_results=5):
    """搜索YouTube视频"""
    r = search_site("youtube.com", keyword)
    return [t for t in r if len(t) > 10][:max_results]

# ========== Twitter/X搜索 ==========
def search_twitter(keyword, max_results=5):
    """搜索Twitter/X内容"""
    r = search_site("twitter.com", keyword)
    return [t for t in r if len(t) > 10][:max_results]

# ========== RSS订阅 ==========
def parse_rss(feed_url, max_items=10):
    """订阅RSS源"""
    import feedparser
    try:
        feed = feedparser.parse(feed_url)
        items = []
        for entry in feed.entries[:max_items]:
            items.append({
                "title": entry.get("title", ""),
                "link": entry.get("link", ""),
                "summary": entry.get("summary", "")[:200],
                "published": entry.get("published", ""),
            })
        return {"feed_title": feed.feed.get("title", ""), "items": items, "success": True}
    except Exception as e:
        return {"success": False, "error": str(e)[:60]}

# ========== 统一搜索接口 ==========
def search_all(keyword, count=5):
    """全平台搜索"""
    results = {}
    for name, fn in [
        ("B站", lambda: search_site("bilibili.com", keyword)),
        ("知乎", lambda: search_site("zhihu.com", keyword)),
        ("微博", lambda: search_site("weibo.com", keyword)),
        ("小红书", lambda: search_site("xiaohongshu.com", keyword)),
        ("YouTube", lambda: search_youtube(keyword)),
        ("Twitter", lambda: search_twitter(keyword)),
    ]:
        r = fn()
        results[name] = r[:count]
        import time; time.sleep(0.3)
    return results

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "search"
    
    if cmd == "youtube":
        url = sys.argv[2] if len(sys.argv) > 2 else ""
        if url:
            print(get_youtube_subtitles(url))
        else:
            print("用法: python agent_reach_lite.py youtube <URL>")
    elif cmd == "rss":
        url = sys.argv[2] if len(sys.argv) > 2 else "https://feeds.bbci.co.uk/news/rss.xml"
        r = parse_rss(url)
        for item in r.get("items", [])[:3]:
            print(f'  {item["title"][:60]}')
    else:
        kw = " ".join(sys.argv[1:]) or "酸菜"
        print(f"🔍 {kw}")
        for name, fn in [("YouTube",search_youtube),("Twitter",search_twitter)]:
            r = fn(kw)
            print(f"  {name}: {len(r)}条")
