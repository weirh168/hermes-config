#!/usr/bin/env python3
"""
晟贤堂公众号文章下载器 v2
- 搜狗微信搜索 → 提取真实文章URL
- 自动下载全文并保存到知识库
- 支持指定公众号名搜索

用法:
  直接搜索下载: python wechat_downloader.py
  指定公众号:   python wechat_downloader.py --account "晟贤堂风水研究院"
  下载指定URL:  python wechat_downloader.py --url "https://..."
  批量URL文件:  python wechat_downloader.py --file urls.txt
"""

import requests, re, json, os, sys, time, html, asyncio
from datetime import datetime
from urllib.parse import urlparse, unquote, quote

# ============ 配置 ============
KB_DIR = "E:/课程/国学风水知识库/公众号收集"
INDEX_FILE = os.path.join(KB_DIR, "文章索引.json")
ACCOUNT_NAME = "晟贤堂风水研究院"
SEARCH_KEYWORDS = ["晟贤堂", "晟贤堂风水", "兰志勇风水", "城市形峦风水学"]

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
HEADERS = {"User-Agent": UA}


def load_index():
    if os.path.exists(INDEX_FILE):
        with open(INDEX_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                return {item["url"]: item for item in data}
            return data
    return {}


def save_index(index):
    os.makedirs(KB_DIR, exist_ok=True)
    if isinstance(index, dict):
        index_list = list(index.values())
    else:
        index_list = index
    with open(INDEX_FILE, "w", encoding="utf-8") as f:
        json.dump(index_list, f, ensure_ascii=False, indent=2)


def extract_wx_article(url):
    """从公众号文章URL提取标题+正文"""
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        if r.status_code != 200 or len(r.text) < 1000:
            return None, "访问失败"
        
        text = r.text
        
        # 提取标题
        title = "无标题"
        for pat in [r'var msg_title = [\'"]([^\'"]+)[\'"]', 
                     r'<title>(.*?)</title>',
                     r'og:title".*?content="([^"]+)"']:
            m = re.search(pat, text)
            if m:
                title = m.group(1).strip()
                break
        
        # 提取作者
        author_m = re.search(r'var msg_copyright = [\'"]([^\'"]+)[\'"]', text)
        author = author_m.group(1) if author_m else "未知"
        
        # 提取正文 (核心)
        body = ""
        # 方法1: js_content
        js_match = re.search(r'id="js_content"[^>]*>(.*?)</div>\s*<script', text, re.DOTALL)
        if js_match:
            content = js_match.group(1)
            content = re.sub(r'<br\s*/?>', '\n', content)
            content = re.sub(r'<p[^>]*>', '\n', content)
            content = re.sub(r'</p>', '', content)
            content = re.sub(r'<section[^>]*>', '\n', content)
            content = re.sub(r'</section>', '', content)
            content = re.sub(r'<span[^>]*>', '', content)
            content = re.sub(r'</span>', '', content)
            content = re.sub(r'<[^>]+>', '', content)
            body = re.sub(r'\n{3,}', '\n\n', content).strip()
        
        if not body:
            # 方法2: rich_media_content
            rm_match = re.search(r'rich_media_content.*?>(.*?)</div>', text, re.DOTALL)
            if rm_match:
                body = re.sub(r'<[^>]+>', '', rm_match.group(1))
                body = re.sub(r'\s+', ' ', body).strip()[:2000]
        
        # 提取图片链接
        img_urls = re.findall(r'data-src="(https?://[^"]+)"', text)
        if not img_urls:
            img_urls = re.findall(r'src="(https?://mmbiz\.qpic\.cn[^"]+)"', text)
        
        # 提取发布时间
        pub_time = ""
        for pat in [r'var create_time = (\d+)', r'ct = "(\d+)"', r'"ct":"(\d+)"']:
            tm = re.search(pat, text)
            if tm:
                try:
                    ts = int(tm.group(1))
                    if ts > 1000000000:  # Unix timestamp
                        pub_time = datetime.fromtimestamp(ts).strftime('%Y-%m-%d %H:%M')
                    break
                except:
                    pass
        
        return {
            "title": title,
            "author": author,
            "body": body,
            "pub_time": pub_time,
            "url": url,
            "images": img_urls[:20],
        }, None
    
    except Exception as e:
        return None, str(e)


def save_article(data, index):
    """保存文章到知识库"""
    url = data["url"]
    title = data["title"]
    body = data["body"]
    
    safe_title = re.sub(r'[\\/:*?"<>|]', ' ', title)[:40].strip()
    filename = f"{safe_title}.md"
    filepath = os.path.join(KB_DIR, filename)
    
    # 写入Markdown，保留图片
    images_section = ""
    if data.get("images"):
        images_section = "\n\n## 文章图片\n"
        for img_url in data["images"][:10]:
            images_section += f"![img]({img_url})\n"
    
    content = f"""> 作者: {data['author']}
> 来源: {url}
> 收集时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
> 原文标题: {title}

{body}
{images_section}
"""
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    
    index[url] = {
        "url": url,
        "title": title,
        "author": data['author'],
        "date": data.get("pub_time", datetime.now().strftime('%Y-%m-%d %H:%M')),
        "file": filepath,
        "chars": len(body),
        "extracted_at": datetime.now().isoformat()
    }
    
    return filepath


# ============ Playwright 搜狗搜索 ============
async def sogou_search(account_name):
    """用Playwright搜搜狗微信，获取真实文章URL"""
    from playwright.async_api import async_playwright
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True,
            args=['--no-sandbox', '--disable-setuid-sandbox']
        )
        context = await browser.new_context(
            user_agent=UA,
            viewport={"width": 1920, "height": 1080}
        )
        page = await context.new_page()
        
        all_urls = set()
        keywords = [account_name] + SEARCH_KEYWORDS
        
        for kw in keywords:
            print(f"\n🔍 搜狗搜索: {kw}")
            try:
                await page.goto(
                    f"https://weixin.sogou.com/weixin?type=2&query={quote(kw)}",
                    timeout=30000,
                    wait_until="domcontentloaded"
                )
                await page.wait_for_timeout(5000)
                
                # 获取页面内容
                html = await page.content()
                
                # 从data-share提取URL
                shares = re.findall(r'data-share\s*=\s*"([^"]+)"', html)
                for share in shares:
                    wx_urls = re.findall(r'https://mp\.weixin\.qq\.com/s/[a-zA-Z0-9_-]+', share)
                    for u in wx_urls:
                        all_urls.add(u)
                
                # 从JavaScript变量中提取
                # 搜狗把真实链接放在 a 标签的 href 中，格式为 /weixin?url=XXX
                hrefs = re.findall(r'href="/weixin\?[^"]*url=([^"&]+)', html)
                for h in hrefs:
                    decoded = unquote(h)
                    if 'mp.weixin.qq.com' in decoded:
                        all_urls.add(decoded)
                
                # 从页面中直接提取
                direct = re.findall(r'https://mp\.weixin\.qq\.com/s/[a-zA-Z0-9_-]+', html)
                for u in direct:
                    all_urls.add(u)
                
                print(f"  找到 {len(all_urls)} 篇 (累计)")
                
            except Exception as e:
                print(f"  超时或错误: {str(e)[:50]}")
            
            await page.wait_for_timeout(3000)
        
        await browser.close()
        return list(all_urls)


# ============ 直接从微信访问 ============
def http_search(keywords=None):
    """用Firecrawl搜索公众号文章"""
    if keywords is None:
        keywords = SEARCH_KEYWORDS
    
    all_urls = set()
    
    for kw in keywords:
        try:
            r = requests.post(
                "https://api.firecrawl.dev/v1/search",
                json={"query": f"{kw} 微信 公众号", "limit": 5},
                headers={"Content-Type": "application/json"},
                timeout=10
            )
            data = r.json()
            for res in data.get("data", []):
                url = res.get("url", "")
                title = res.get("title", "")
                desc = res.get("description", "")
                # 检查标题/描述是否包含晟贤堂
                if "mp.weixin.qq.com/s/" in url:
                    all_urls.add(url)
        except:
            pass
        time.sleep(1)
    
    return list(all_urls)


# ============ 主流程 ============
def main():
    index = load_index()
    account = ACCOUNT_NAME
    
    # 解析参数
    urls_only = []
    for i, arg in enumerate(sys.argv[1:], 1):
        if arg == "--account" and i < len(sys.argv):
            account = sys.argv[i+1]
        elif arg == "--url" and i < len(sys.argv):
            urls_only.append(sys.argv[i+1])
        elif arg.startswith("http"):
            urls_only.append(arg)
    
    print(f"📚 已收录: {len(index)}篇")
    print(f"🏪 公众号: {account}")
    
    # 收集URL
    target_urls = set()
    
    if urls_only:
        # 指定URL
        for u in urls_only:
            target_urls.add(u)
    else:
        # 方法1: Playwright搜狗搜索
        print("\n===== 方法1: 搜狗微信搜索 (Playwright) =====")
        try:
            found = asyncio.run(sogou_search(account))
            for u in found:
                target_urls.add(u)
            print(f"✅ 搜狗找到 {len(found)} 篇")
        except Exception as e:
            print(f"❌ 搜狗失败: {e}")
        
        # 方法2: Firecrawl
        print("\n===== 方法2: Firecrawl搜索 =====")
        found2 = http_search()
        for u in found2:
            target_urls.add(u)
        print(f"✅ Firecrawl找到 {len(found2)} 篇")
        
        print(f"\n📋 共找到 {len(target_urls)} 个不重复URL")
    
    # 下载
    new_count = 0
    existing_count = 0
    
    for url in target_urls:
        if url in index:
            existing_count += 1
            if urls_only:
                print(f"  ⏭️ 已有: {url[:50]}")
            continue
        
        print(f"\n  ↓ {url[:55]}...")
        result, error = extract_wx_article(url)
        
        if result is None:
            print(f"    ❌ {error}")
            continue
        
        body = result.get("body", "")
        if len(body) < 100:
            print(f"    ❌ 内容不足: {len(body)}字")
            continue
        
        filepath = save_article(result, index)
        print(f"    ✅ {os.path.basename(filepath)} ({len(body)}字)")
        new_count += 1
        time.sleep(2)
    
    save_index(index)
    
    print(f"\n{'='*50}")
    print(f"📊 本次新增: {new_count}篇 | 已有: {existing_count}篇 | 总计: {len(index)}篇")
    print(f"📁 {KB_DIR}")


if __name__ == "__main__":
    main()
