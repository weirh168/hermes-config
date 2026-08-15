#!/usr/bin/env python3
"""
步骤1：打开浏览器搜晟贤堂，翻页提取每篇文章的真实微信直链
输出：真实URL列表文件
"""
import json, os, re, urllib.parse, time
from pathlib import Path
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright

OUTPUT_DIR = Path("E:/课程/命理知识库/06_外部收集/兰志勇_公众号文章")
os.makedirs(OUTPUT_DIR, exist_ok=True)
DIRECT_URLS_FILE = OUTPUT_DIR / "_direct_urls.json"

async def extract_real_url(page):
    """从搜狗文章页提取真实微信链接"""
    html = await page.content()
    soup = BeautifulSoup(html, "html.parser")
    results = []
    
    for item in soup.select(".news-box, .wx-rb-wrapper, .txt-box"):
        # 文章标题和链接
        title_el = item.select_one("h3 a, .tit a, .title a")
        if not title_el:
            continue
        sogou_url = title_el.get("href", "")
        title = title_el.get_text(strip=True)
        if not title or len(title) < 5:
            continue
        if sogou_url.startswith("/"):
            sogou_url = "https://weixin.sogou.com" + sogou_url
        
        # 找真实微信URL（可能在data-share或某个属性里）
        real_url = ""
        for a_tag in item.find_all("a"):
            href = a_tag.get("href", "")
            if "mp.weixin.qq.com" in href:
                real_url = href
                break
        
        # 也找data-shareurl
        share_el = item.select_one("[data-shareurl]")
        if share_el:
            share_url = share_el.get("data-shareurl", "")
            if "mp.weixin.qq.com" in share_url:
                real_url = share_url
        
        results.append({
            "title": title,
            "sogou_url": sogou_url,
            "real_url": real_url
        })
    
    return results


async def collect():
    print("🚀 启动浏览器...")
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        ctx = await browser.new_context(
            viewport={"width": 1280, "height": 900},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        )
        page = await ctx.new_page()
        
        # 先访问搜狗首页
        await page.goto("https://weixin.sogou.com/", timeout=15000, wait_until="domcontentloaded")
        await page.wait_for_timeout(2000)
        
        SEARCH_QUERIES = [
            "晟贤堂风水研究院",
            "晟贤堂 兰志勇",
            "兰志勇 风水",
            "晟贤堂 形家",
            "晟贤堂 寻龙点穴",
        ]
        
        all_articles = []
        seen_titles = set()
        
        for q in SEARCH_QUERIES:
            sq = urllib.parse.quote(q)
            url = f"https://weixin.sogou.com/weixin?type=2&query={sq}&ie=utf8"
            
            print(f"\n🔍 搜索：{q}")
            await page.goto(url, timeout=20000, wait_until="domcontentloaded")
            await page.wait_for_timeout(3000)
            
            # 翻页收集
            for pg in range(1, 6):
                articles = await extract_real_url(page)
                new = 0
                for a in articles:
                    if a["title"] not in seen_titles:
                        seen_titles.add(a["title"])
                        all_articles.append(a)
                        new += 1
                print(f"  第{pg}页 → 新增{new}篇（累计{len(all_articles)}）")
                
                nxt = await page.query_selector("#sogou_next, .next, a:has-text('下一页')")
                if not nxt:
                    break
                try:
                    await nxt.click()
                    await page.wait_for_timeout(4000)
                except:
                    break
        
        await browser.close()
    
    # 统计有真实URL的
    has_real = [a for a in all_articles if a["real_url"]]
    no_real = [a for a in all_articles if not a["real_url"]]
    
    print(f"\n{'='*50}")
    print(f"📊 共采集 {len(all_articles)} 篇")
    print(f"✅ 含真实微信链接：{len(has_real)} 篇")
    print(f"⚠️ 无真实链接：{len(no_real)} 篇（需要点击获取）")
    
    if no_real:
        print(f"\n📡 第二轮：打开无真实链接的文章，提取真实地址...")
        
        async with async_playwright() as p2:
            browser2 = await p2.chromium.launch(headless=True)
            ctx2 = await browser2.new_context(
                viewport={"width": 1280, "height": 900},
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            )
            page2 = await ctx2.new_page()
            
            # 先过搜狗首页
            await page2.goto("https://weixin.sogou.com/", timeout=15000, wait_until="domcontentloaded")
            await page2.wait_for_timeout(2000)
            
            got = 0
            for i, a in enumerate(no_real):
                print(f"  [{i+1}/{len(no_real)}] {a['title'][:35]}...", end=" ", flush=True)
                try:
                    await page2.goto(a["sogou_url"], timeout=15000, wait_until="domcontentloaded")
                    await page2.wait_for_timeout(3000)
                    
                    current = page2.url
                    if "mp.weixin.qq.com" in current:
                        a["real_url"] = current
                        got += 1
                        print(f"✅ {current[:60]}")
                    else:
                        # 找链接
                        direct = await page2.query_selector("a[href*='mp.weixin.qq.com']")
                        if direct:
                            real_url = await direct.get_attribute("href")
                            a["real_url"] = real_url
                            got += 1
                            print(f"✅ {real_url[:60]}")
                        else:
                            # 等自动跳转
                            await page2.wait_for_timeout(5000)
                            if "mp.weixin.qq.com" in page2.url:
                                a["real_url"] = page2.url
                                got += 1
                                print(f"✅（自动跳转）")
                            else:
                                print(f"⚠️ {page2.url[:50]}")
                except Exception as e:
                    print(f"❌ {e}")
                
                await page2.wait_for_timeout(1000)
            
            await browser2.close()
            print(f"\n第二轮获取真实链接：{got}/{len(no_real)}")
            print(f"综合：{len([a for a in all_articles if a['real_url']])}/{len(all_articles)}")
    
    # 只保留有真实URL的
    final = [a for a in all_articles if a["real_url"]]
    
    # 保存
    output = {
        "total": len(final),
        "articles": final
    }
    with open(DIRECT_URLS_FILE, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    
    print(f"\n✅ 真实URL已保存到 {DIRECT_URLS_FILE}")
    print(f"📊 共 {len(final)} 篇可直接下载")
    
    return final

if __name__ == "__main__":
    import asyncio
    asyncio.run(collect())
