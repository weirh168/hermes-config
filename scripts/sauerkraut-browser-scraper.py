#!/usr/bin/env python3
"""
酸菜Playwright爬虫 — 无头浏览器抓取JS渲染页面
依赖: playwright (已装v1.60.0), playwright-stealth
系统库: LD_LIBRARY_PATH 指向 playwright-deps
"""
import os, re, json, sys
# 设置库路径（必须放在import之前）
os.environ["LD_LIBRARY_PATH"] = "C:/Users/P15/AppData/Local/hermes/profiles/fengshui/home/lib/playwright-deps/usr/lib/x86_64-linux-gnu:" + os.environ.get("LD_LIBRARY_PATH", "")

from playwright.sync_api import sync_playwright

def create_browser():
    """创建隐身浏览器实例"""
    p = sync_playwright().start()
    browser = p.chromium.launch(
        headless=True,
        args=["--no-sandbox", "--disable-setuid-sandbox"]
    )
    context = browser.new_context(
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        viewport={"width": 1920, "height": 1080},
        locale="zh-CN",
    )
    return p, browser, context

def scrape_page(url, wait_selector=None, timeout=15000):
    """抓取页面内容，支持等待特定元素加载"""
    p, browser, context = create_browser()
    page = context.new_page()
    try:
        page.goto(url, timeout=timeout, wait_until="networkidle")
        if wait_selector:
            page.wait_for_selector(wait_selector, timeout=timeout)
        html = page.content()
        text = page.inner_text("body")
        title = page.title()
        return {"url": url, "title": title, "html": html, "text": text}
    except Exception as e:
        return {"url": url, "error": str(e)}
    finally:
        browser.close()
        p.stop()

def search_baidu(keyword, max_results=10):
    """用Playwright搜索百度（绕过curl反爬）"""
    p, browser, context = create_browser()
    page = context.new_page()
    results = []
    try:
        from urllib.parse import quote
        page.goto(f"https://www.baidu.com/s?wd={quote(keyword)}", timeout=15000, wait_until="networkidle")
        page.wait_for_selector("#content_left", timeout=10000)
        
        items = page.query_selector_all(".result")
        for item in items[:max_results]:
            try:
                title_el = item.query_selector("h3 a")
                title = title_el.inner_text() if title_el else ""
                link = title_el.get_attribute("href") if title_el else ""
                abstract_el = item.query_selector(".c-abstract")
                abstract = abstract_el.inner_text() if abstract_el else ""
                results.append({"title": title, "link": link, "abstract": abstract})
            except: pass
    except Exception as e:
        print(f"  搜索失败: {e}")
    finally:
        browser.close()
        p.stop()
    return results

def search_sogou_full(keyword, max_results=10):
    """用Playwright抓取搜狗全文结果（比curl版获得更完整内容）"""
    p, browser, context = create_browser()
    page = context.new_page()
    results = []
    try:
        from urllib.parse import quote
        page.goto(f"https://www.sogou.com/web?query={quote(keyword)}", timeout=15000, wait_until="networkidle")
        page.wait_for_selector(".results", timeout=10000)
        
        items = page.query_selector_all(".vrwrap")
        for item in items[:max_results]:
            try:
                title_el = item.query_selector("h3 a")
                title = title_el.inner_text() if title_el else ""
                link = title_el.get_attribute("href") if title_el else ""
                # JS渲染后可拿到更多内容
                text = item.inner_text()
                results.append({"title": title, "link": link, "text": text[:300]})
            except: pass
    except Exception as e:
        print(f"  搜索失败: {e}")
    finally:
        browser.close()
        p.stop()
    return results

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "test"
    
    if cmd == "test":
        print("🧪 Playwright爬虫测试\n")
        result = scrape_page("https://www.baidu.com")
        print(f"  百度: {'✅' if result.get('title') else '❌'} {result.get('title','')}")
        print(f"  内容长度: {len(result.get('text',''))}字符")
        
    elif cmd == "search":
        keyword = sys.argv[2] if len(sys.argv) > 2 else "酸菜"
        print(f"🔍 百度搜索: {keyword}")
        results = search_baidu(keyword)
        for i, r in enumerate(results[:5], 1):
            print(f"  {i}. {r['title']}")
            print(f"     {r['abstract'][:80]}")

    elif cmd == "sogou":
        keyword = sys.argv[2] if len(sys.argv) > 2 else "酸菜"
        print(f"🔍 搜狗全文: {keyword}")
        results = search_sogou_full(keyword)
        for i, r in enumerate(results[:5], 1):
            print(f"  {i}. {r['title']}")
            print(f"     {r['text'][:80]}")