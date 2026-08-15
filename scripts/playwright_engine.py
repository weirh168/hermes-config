#!/usr/bin/env python3
"""采集引擎 v3 — 反爬优化版：随机延迟/多UA/指数退避/持久化"""
import re, time, random

# ========== 反爬配置 ==========
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36 Edg/122.0.0.0",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
]
MIN_DELAY = 0.5  # 最小请求间隔(秒)
MAX_DELAY = 1.5  # 最大随机延迟
MAX_RETRIES = 3  # 最大重试次数

CHROME_PATH = "C:/Users/P15/.cache/ms-playwright/chromium-1223/chrome-linux64/chrome"

# ========== Scrapling引擎 ==========
USE_SCRAPLING = True
try:
    from scrapling import Fetcher
except:
    USE_SCRAPLING = False

def _random_delay():
    """随机延迟，避免频率检测"""
    time.sleep(random.uniform(MIN_DELAY, MAX_DELAY))

def _get_headers():
    """随机UA + 标准浏览器头"""
    return {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
    }

def _scrapling_search(keyword):
    """方案A: Scrapling轻量搜索"""
    for attempt in range(MAX_RETRIES):
        try:
            f = Fetcher()
            resp = f.get(f"https://www.bing.com/search?q={keyword}",
                        headers=_get_headers(), timeout=10)
            if resp.status == 200:
                texts = [str(t).strip() for t in resp.css("*::text") if len(str(t).strip()) > 15]
                cn = [t for t in texts if re.search(r'[\u4e00-\u9fff]{5,}', t)]
                if cn:
                    return cn, "Scrapling"
            elif resp.status == 429:
                _random_delay()  # 被限流，等更久
                _random_delay()
                continue
        except:
            if attempt < MAX_RETRIES - 1:
                _random_delay()
                continue
    return None, None

def _playwright_search(keyword):
    """方案B: Playwright Chrome全浏览器指纹"""
    from playwright.sync_api import sync_playwright
    for attempt in range(2):
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(
                    headless=True, executable_path=CHROME_PATH,
                    args=["--no-sandbox", "--disable-setuid-sandbox",
                          "--disable-blink-features=AutomationControlled"])
                ctx = browser.new_context(
                    user_agent=random.choice(USER_AGENTS),
                    viewport={"width": random.choice([1366,1440,1536]), "height": random.choice([768,900,864])})
                page = ctx.new_page()
                page.goto(f"https://www.bing.com/search?q={keyword}", timeout=20000)
                page.wait_for_load_state("networkidle")
                body = page.inner_text("body")
                texts = re.findall(r'[\u4e00-\u9fff\u3000-\u303f]{15,}', body)
                result = [t.strip() for t in texts if len(t.strip()) > 15]
                browser.close()
                if result:
                    return result, "Playwright"
        except:
            if attempt == 0:
                _random_delay()
                continue
    return [], "Playwright"

# ========== 公开API ==========

def search_bing(keyword, timeout=15000):
    """三层反爬搜索：Scrapling → search_site → Playwright"""
    start = time.time()
    _random_delay()
    
    # 方案A: Scrapling
    if USE_SCRAPLING:
        result, engine = _scrapling_search(keyword)
        if result:
            print(f"  [{engine}] {len(result)}条 ({time.time()-start:.1f}s)")
            return result
        print("  [Scrapling] 失败, 降级...")
    
    # 方案B: Playwright
    result, engine = _playwright_search(keyword)
    if result:
        print(f"  [{engine}] {len(result)}条 ({time.time()-start:.1f}s)")
        return result
    
    print(f"  [全部失败] ({time.time()-start:.1f}s)")
    return []

def search_site(site, keyword, timeout=15000):
    """通过Bing搜索指定站点（绕过DNS封锁/反爬）"""
    return search_bing(f"site:{site} {keyword}", timeout)

def search_baidu(keyword, timeout=15000):
    """百度搜索（Playwright强制）"""
    start = time.time()
    _random_delay()
    result, _ = _playwright_search(f"site:baidu.com {keyword}")
    if result:
        print(f"  [Baidu] {len(result)}条 ({time.time()-start:.1f}s)")
    return result

if __name__ == "__main__":
    r = search_bing("八字命理")
    print(f"测试: {len(r)}条")