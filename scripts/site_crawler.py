#!/usr/bin/env python3
"""
定向爬虫：从已知风水网站批量采集文章
用Crawl4AI爬列表页→提取文章链接→逐个爬取正文
"""

import asyncio, os, re, json
from datetime import datetime
from urllib.parse import urljoin
from crawl4ai import AsyncWebCrawler

OUT_DIR = "E:/课程/国学风水知识库/09_风水文章/_采集"
os.makedirs(OUT_DIR, exist_ok=True)

# 目标网站配置：(网站名, 列表页URL, 文章链接匹配模式, 最大篇数)
SITES = [
    ("搜狐风水1", "https://www.sohu.com/c/8/146", r'https://www\.sohu\.com/a/\d+_\d+', 20),
    ("搜狐风水2", "https://www.sohu.com/c/8/146?pvid=1", r'https://www\.sohu\.com/a/\d+_\d+', 20),
    ("搜狐家居风水", "https://home.focus.cn/fengshui/", r'https://home\.focus\.cn/[a-zA-Z0-9/]+', 15),
    ("搜狐命理", "https://www.sohu.com/t/命理", r'https://www\.sohu\.com/a/\d+_\d+', 15),
    ("搜狐阳宅", "https://www.sohu.com/t/阳宅", r'https://www\.sohu\.com/a/\d+_\d+', 15),
    ("搜狐家居", "https://jiaju.sohu.com/", r'https://jiaju\.sohu\.com/\d+', 15),
]

async def crawl_site(name, list_url, url_pattern, max_articles):
    print(f"\n🌐 {name}: 爬取列表页 {list_url}")
    
    async with AsyncWebCrawler(verbose=False) as crawler:
        # 1. 爬列表页
        result = await crawler.arun(url=list_url)
        if not result.success:
            print(f"   ❌ 列表页加载失败")
            return []
        
        html = result.html
        
        # 2. 提取文章链接
        links = re.findall(r'href="(https?://[^"]+)"', html)
        article_urls = []
        for link in links:
            # 去掉URL参数（保留sohu.com/a/数字_数字的格式）
            clean = link.split('?')[0].split('#')[0]
            if re.match(url_pattern, clean):
                if clean not in article_urls:
                    article_urls.append(clean)
        
        article_urls = list(dict.fromkeys(article_urls))[:max_articles]
        print(f"   📋 找到 {len(article_urls)} 篇文章")
        
        # 3. 跳过已采集的
        existing = set()
        for f in os.listdir(OUT_DIR):
            if f.endswith(".md"):
                path = os.path.join(OUT_DIR, f)
                try:
                    existing.add(open(path).readline().strip().replace("> 来源: ", ""))
                except:
                    pass
        
        to_crawl = [u for u in article_urls if u not in existing]
        print(f"   📥 待爬取: {len(to_crawl)} 篇 (已有{len(article_urls)-len(to_crawl)})")
        
        # 4. 爬取每篇文章
        saved = 0
        for i, url in enumerate(to_crawl, 1):
            print(f"   [{i}/{len(to_crawl)}] 爬取中...", end=" ")
            
            article = await crawler.arun(url=url)
            if not article.success or len(article.markdown) < 500:
                print("❌")
                continue
            
            md = article.markdown
            meta = article.metadata or {}
            title = meta.get('title', '')[:40] or os.path.basename(url)[:30]
            title = re.sub(r'[\\/:*?"<>|]', '', title)[:50]
            
            # 清洗
            lines = [l for l in md.split('\n') if len(l.strip()) > 5]
            body = '\n'.join(lines[:200])
            
            if len(body) < 500:
                print("❌ 内容不足")
                continue
            
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe = re.sub(r'[\s\\/:*?"<>|]+', '_', title)[:25]
            fpath = os.path.join(OUT_DIR, f"{ts}_{safe}.md")
            
            with open(fpath, "w", encoding="utf-8") as f:
                f.write(f"> 来源: {url}\n> 采集时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n> 来源站: {name}\n\n# {title}\n\n{body}\n")
            
            saved += 1
            print(f"✅ {len(body)}字")
            
            if saved >= max_articles:
                break
        
        return saved


async def main():
    os.environ['PLAYWRIGHT_BROWSERS_PATH'] = 'C:/Users/P15/lib/playwright-deps'
    
    total = 0
    for name, list_url, pattern, max_n in SITES:
        count = await crawl_site(name, list_url, pattern, max_n)
        total += count
        await asyncio.sleep(3)
    
    # 统计
    all_files = [f for f in os.listdir(OUT_DIR) if f.endswith('.md')]
    print(f"\n{'='*50}")
    print(f"✅ 本次新增: {total} 篇")
    print(f"📚 _采集目录总计: {len(all_files)} 篇")
    print(f"{'='*50}")

asyncio.run(main())
