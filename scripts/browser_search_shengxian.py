#!/usr/bin/env python3
"""
Playwright 驱动：搜狗微信搜索兰志勇/晟贤堂风水研究院文章
"""
import asyncio, json, os, re, urllib.parse
from pathlib import Path
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright

OUTPUT_DIR = Path("E:/课程/命理知识库/06_外部收集/兰志勇_公众号文章")
os.makedirs(OUTPUT_DIR, exist_ok=True)

async def search():
    print("🚀 启动 Playwright 浏览器...")
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        page = await context.new_page()
        
        # 1️⃣ 搜索文章
        query = urllib.parse.quote("晟贤堂风水研究院 兰志勇")
        url = f"https://weixin.sogou.com/weixin?type=2&query={query}&ie=utf8"
        
        print(f"📡 搜索：晟贤堂风水研究院 兰志勇")
        await page.goto(url, timeout=20000, wait_until="domcontentloaded")
        await page.wait_for_timeout(3000)
        print(f"   页面已加载，标题: {await page.title()}")
        
        # 2️⃣ 提取文章
        html = await page.content()
        soup = BeautifulSoup(html, "html.parser")
        
        articles = []
        seen_urls = set()
        
        # 搜狗搜索结果多种格式
        for a_tag in soup.find_all("a", href=True):
            href = a_tag["href"]
            text = a_tag.get_text(strip=True)
            if not text or len(text) < 6:
                continue
            if "mp.weixin.qq.com" in href and href not in seen_urls:
                # 处理相对路径
                if href.startswith("//"):
                    href = "https:" + href
                seen_urls.add(href)
                articles.append({"title": text, "url": href})
        
        # 更精确：找搜索结果区块
        for item in soup.select(".news-box, .wx-rb-wrapper, .txt-box"):
            title_el = item.select_one("h3 a, .tit a")
            if title_el:
                href = title_el.get("href", "")
                title = title_el.get_text(strip=True)
                if href and href not in seen_urls and len(title) > 5:
                    if href.startswith("//"):
                        href = "https:" + href
                    seen_urls.add(href)
                    articles.append({"title": title, "url": href})
        
        print(f"\n📊 原始结果：{len(articles)} 条链接")
        
        # 3️⃣ 筛选：只保留风水/命理相关
        keywords = [
            "风水", "兰志勇", "晟贤", "旺", "财", "运", "生基", 
            "阴宅", "阳宅", "点穴", "寻龙", "形家", "峦头", 
            "理气", "催", "煞", "葬", "祖坟", "龙脉", "砂水"
        ]
        filtered = []
        for a in articles:
            title = a["title"]
            if any(k in title for k in keywords):
                filtered.append(a)
        
        # 如果关键词筛太狠了，放宽到标题含常见风水词
        if len(filtered) < 5:
            broad_kw = ["风水", "兰志勇", "晟贤", "形家", "阴宅", "阳宅", "生基"]
            filtered = [a for a in articles if any(k in a["title"] for k in broad_kw)]
            # 如果还是少，拿全部
            if len(filtered) < 3:
                filtered = articles[:20]
        
        print(f"🎯 筛选后：{len(filtered)} 篇风水相关文章\n")
        for i, a in enumerate(filtered[:20], 1):
            print(f"  {i:2d}. {a['title'][:55]}")
            print(f"       {a['url'][:85]}")
        
        # 4️⃣ 尝试翻页
        try:
            next_btn = await page.query_selector("#sogou_next, .next, .page_next, a:has-text('下一页')")
            if next_btn:
                print("\n📡 翻到第2页...")
                await next_btn.click()
                await page.wait_for_timeout(4000)
                html2 = await page.content()
                soup2 = BeautifulSoup(html2, "html.parser")
                for a_tag in soup2.find_all("a", href=True):
                    href = a_tag["href"]
                    text = a_tag.get_text(strip=True)
                    if "mp.weixin.qq.com" in href and href not in seen_urls and len(text) > 5:
                        if href.startswith("//"):
                            href = "https:" + href
                        seen_urls.add(href)
                        if any(k in text for k in keywords):
                            filtered.append({"title": text, "url": href})
                print(f"   第2页新增 {len(filtered)-len([a for a in filtered if a['url'] in seen_urls])} 篇")
        except:
            pass
        
        # 5️⃣ 保存
        result = {
            "total": len(filtered),
            "articles": filtered
        }
        save_path = "/tmp/shengxian_articles.json"
        with open(save_path, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"\n✅ 结果保存到 {save_path}")
        
        await browser.close()
        return filtered

if __name__ == "__main__":
    asyncio.run(search())
