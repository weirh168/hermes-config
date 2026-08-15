#!/usr/bin/env python3
"""
风水文章批量采集器
Firecrawl搜索 → Crawl4AI爬取 → 入库知识库

用法:
  python batch_collect.py              # 采集中文风水网站
  python batch_collect.py --target 50  # 设定采集目标数量
"""

import asyncio, json, os, re, sys, time, requests
from datetime import datetime
from urllib.parse import urlparse

# ============ 配置 ============
KB_DIR = "E:/课程/国学风水知识库"
OUT_DIR = os.path.join(KB_DIR, "09_风水文章", "_采集")
TARGET = 100
DELAY = 2  # 爬取间隔（秒）

# 搜索关键词（覆盖不同风水方向）
QUERIES = [
    "形家风水 案例", "形峦风水 实战", "形家阳宅 布局",
    "阳宅风水 布局 禁忌", "阳宅三要 案例", "家居风水 旺财",
    "寻龙点穴 案例", "风水 龙穴 实地",
    "八宅风水 案例", "玄空飞星 布局",
    "商铺风水 选址", "办公室风水 布局",
    "阳宅 明堂 案例", "风水 煞气 化解",
    "厨房风水 灶位", "卧室风水 床位", "大门风水 朝向",
    "客厅风水 财位 实例", "厕所风水 禁忌 案例",
    "公司风水 办公室", "店铺风水 旺财 选址",
    "农村阳宅 风水", "城市阳宅 形峦",
    "风水 古籍 注解", "现代阳宅 风水 设计",
]

# 已知风水网站（直接爬这些，不用搜）
SEED_SITES = [
    "https://www.lokmingtong.com/zh/blog",
    "https://www.hhh.com.tw/columns",
    "https://www.yixiansheng.com/article/list",
    "https://fo.ifeng.com/c/7mMsyNQVtsd",
    "https://www.sohu.com/c/8/146",
    "http://www.ccb.com/Info",
]

# 排除URL（常见无效站点）
EXCLUDE_DOMAINS = [
    "youtube.com", "facebook.com", "instagram.com",
    "twitter.com", "x.com", "pinterest.com",
    "amazon.com", "taobao.com", "jd.com",
    "scribd.com", "books.com.tw", "eslite.com",
    "popularonline.com.my", "cite.com.my",
]

# 已收录的URL（避免重复）
EXISTING_URLS = set()


def load_existing():
    """加载已有文章，避免重复"""
    count = 0
    for root, dirs, files in os.walk(KB_DIR):
        for f in files:
            if f.endswith(".md"):
                path = os.path.join(root, f)
                try:
                    with open(path, "r", encoding="utf-8", errors="ignore") as fp:
                        content = fp.read()
                    urls = re.findall(r'https?://[^\s"\'<>]+', content)
                    for u in urls:
                        EXISTING_URLS.add(u.rstrip('/'))
                    count += 1
                except:
                    pass
    print(f"📚 已扫描 {count} 篇已有文章")
    print(f"🔗 已有 {len(EXISTING_URLS)} 个URL记录")


def is_valid_url(url):
    """判断URL是否值得爬取"""
    if not url or len(url) < 15:
        return False
    if not url.startswith("http"):
        return False
    domain = urlparse(url).netloc.lower()
    for ex in EXCLUDE_DOMAINS:
        if ex in domain:
            return False
    # 只爬中文站点
    if any(ext in domain for ext in [".com", ".cn", ".hk", ".tw"]):
        return True
    return False


def firecrawl_search(query, limit=5):
    """Firecrawl搜索"""
    try:
        r = requests.post(
            "https://api.firecrawl.dev/v1/search",
            json={"query": query, "limit": limit},
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        data = r.json()
        results = []
        for res in data.get("data", []):
            url = res.get("url", "").split('?')[0]  # 去参数
            title = res.get("title", "")
            desc = res.get("description", "")
            if is_valid_url(url) and url not in EXISTING_URLS:
                results.append({"url": url, "title": title, "desc": desc})
        return results
    except:
        return []


async def crawl_article(url):
    """用Crawl4AI爬取单篇文章"""
    from crawl4ai import AsyncWebCrawler
    
    async with AsyncWebCrawler(verbose=False) as crawler:
        result = await crawler.arun(url=url)
    
    if not result.success:
        return None
    
    md = result.markdown
    if len(md) < 500:
        return None
    
    # 清洗 - 去掉导航等垃圾
    lines = md.split('\n')
    clean_lines = []
    skip_prefixes = ['[', '* [', '![', '# [', '|']
    for line in lines:
        line = line.strip()
        if not line or len(line) < 5:
            continue
        # 跳过导航链接
        if any(line.startswith(p) for p in skip_prefixes) and '](' in line:
            continue
        if line.count('](') > 3:
            continue
        clean_lines.append(line)
    
    body = '\n'.join(clean_lines)
    if len(body) < 500:
        body = md  # 回退到原始内容
    
    # 提取标题
    meta = result.metadata or {}
    title = meta.get('title', '') or os.path.basename(urlparse(url).path)[:40]
    title = re.sub(r'[\\/:*?"<>|]', '', title)[:50].strip()
    
    return {
        "title": title,
        "body": body,
        "url": url,
        "length": len(body)
    }


def save_article(data):
    """保存到知识库"""
    os.makedirs(OUT_DIR, exist_ok=True)
    
    # 文件命名
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_title = re.sub(r'[\s\\/:*?"<>|]+', '_', data["title"])[:30]
    filename = f"{ts}_{safe_title}.md"
    filepath = os.path.join(OUT_DIR, filename)
    
    content = f"""> 来源: {data['url']}
> 采集时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
> 字数: {data['length']}

# {data['title']}

{data['body']}
"""
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    
    return filepath


async def main():
    os.environ['PLAYWRIGHT_BROWSERS_PATH'] = 'C:/Users/P15/lib/playwright-deps'
    
    print("=" * 60)
    print("📡 风水文章批量采集器")
    print(f"🎯 目标: {TARGET}篇")
    print("=" * 60)
    
    load_existing()
    
    collected = 0
    page = 1
    
    # 轮询搜索关键词，逐步扩大范围
    while collected < TARGET:
        query_idx = (page - 1) % len(QUERIES)
        query = QUERIES[query_idx]
        
        print(f"\n🔍 [第{page}轮] 搜索: {query}")
        results = firecrawl_search(query, limit=5)
        
        if not results:
            print("   无结果，换关键词")
            page += 1
            continue
        
        print(f"   找到 {len(results)} 个URL")
        
        for item in results:
            if collected >= TARGET:
                break
            
            url = item["url"]
            if url in EXISTING_URLS:
                continue
            
            print(f"   📥 [{collected+1}/{TARGET}] {item['title'][:30]}...", end=" ")
            
            data = await crawl_article(url)
            
            if data and data["length"] >= 500:
                path = save_article(data)
                EXISTING_URLS.add(url)
                collected += 1
                print(f"✅ {data['length']}字")
            else:
                EXISTING_URLS.add(url)  # 标记为无效URL
                print("❌ 内容不足")
            
            await asyncio.sleep(DELAY)
        
        page += 1
        if page > 50:  # 安全阀
            print("\n⚠️ 已达到最大搜索轮次")
            break
    
    print(f"\n{'='*60}")
    print(f"✅ 采集完成! 共 {collected} 篇新文章")
    print(f"📁 保存位置: {OUT_DIR}")
    print(f"{'='*60}")


if __name__ == "__main__":
    asyncio.run(main())
