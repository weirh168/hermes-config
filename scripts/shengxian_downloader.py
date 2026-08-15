#!/usr/bin/env python3
"""
晟贤堂风水研究院 · 公众号文章下载器
搜索+下载一站式，自动去重保存在知识库

用法:
  python shengxian_downloader.py           # 搜索+下载新文章
  python shengxian_downloader.py --all     # 强制重新下载全部
  python shengxian_downloader.py --url "https://..."  # 下载指定URL
"""

import requests, re, json, os, time, html
from datetime import datetime
from urllib.parse import urlparse, unquote

# ============ 配置 ============
KB_DIR = "E:/课程/国学风水知识库/公众号收集"
IMG_DIR = "E:/课程/国学风水知识库/images"
INDEX_FILE = os.path.join(KB_DIR, "文章索引.json")
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"}

# 已知的晟贤堂文章URL（初始种子）
SEED_URLS = [
    "https://mp.weixin.qq.com/s/ZUtmMq7zTZfTdT0hmZLbnQ",   # 葫芦穴（已有）
    "https://mp.weixin.qq.com/s/BMPR7twSM3ujwMTmJqMLyg",   # 反弓煞（已有）
    "https://mp.weixin.qq.com/s/TwAAZt9xERFThuIXPu7hgw",   # Firecrawl找到
]

# 搜索关键词
SEARCH_QUERIES = [
    "晟贤堂风水 兰志勇",
    "晟贤堂 形峦风水",
    "兰志勇 风水 案例",
    "晟贤堂风水研究院 城市形峦",
    "兰志勇 形气风水",
    "晟贤堂 寻龙点穴",
]


def load_index():
    """加载文章索引"""
    if os.path.exists(INDEX_FILE):
        with open(INDEX_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                # 转成dict格式，以URL为key
                return {item["url"]: item for item in data}
            return data
    return {}


def save_index(index):
    """保存文章索引"""
    os.makedirs(KB_DIR, exist_ok=True)
    if isinstance(index, dict):
        index_list = list(index.values())
    else:
        index_list = index
    with open(INDEX_FILE, "w", encoding="utf-8") as f:
        json.dump(index_list, f, ensure_ascii=False, indent=2)


def firecrawl_search(query, limit=10):
    """Firecrawl免Key搜索文章URL"""
    try:
        r = requests.post(
            "https://api.firecrawl.dev/v1/search",
            json={"query": query, "limit": limit},
            headers={"Content-Type": "application/json"},
            timeout=15
        )
        data = r.json()
        if data.get("success"):
            return data.get("data", [])
    except:
        pass
    return []


def extract_article(url):
    """从公众号文章URL提取标题+正文"""
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        if r.status_code != 200 or len(r.text) < 1000:
            return None, "访问失败"
        
        text = r.text
        
        # 提取标题
        title = "无标题"
        title_m = re.search(r'var msg_title = [\'"]([^\'"]+)[\'"]', text)
        if title_m:
            title = title_m.group(1).strip()
        
        # 检查是否是目标公众号
        if '晟贤' not in text and '兰志勇' not in text:
            return None, "非目标公众号"
        
        # 提取作者
        author = "未知"
        author_m = re.search(r'var msg_copyright = [\'"]([^\'"]+)[\'"]', text)
        if author_m:
            author = author_m.group(1)
        
        # 提取正文 (js_content)
        body = ""
        js_match = re.search(r'id="js_content"[^>]*>(.*?)</div>\s*<script', text, re.DOTALL)
        if js_match:
            content = js_match.group(1)
            # 保留段落结构
            content = re.sub(r'<br\s*/?>', '\n', content)
            content = re.sub(r'<p[^>]*>', '\n', content)
            content = re.sub(r'</p>', '', content)
            content = re.sub(r'<section[^>]*>', '\n', content)
            content = re.sub(r'</section>', '', content)
            content = re.sub(r'<[^>]+>', '', content)
            body = re.sub(r'\n{3,}', '\n\n', content).strip()
        
        if not body:
            # 备用方法：从其他位置找
            body_m = re.search(r'rich_media_content.*?>(.*?)</div>', text, re.DOTALL)
            if body_m:
                body = re.sub(r'<[^>]+>', '', body_m.group(1))
                body = re.sub(r'\s+', ' ', body).strip()[:2000]
        
        # 提取发布时间
        pub_time = ""
        time_m = re.search(r'var create_time = (\d+)', text)
        if time_m:
            ts = int(time_m.group(1))
            pub_time = datetime.fromtimestamp(ts).strftime('%Y-%m-%d %H:%M')
        
        return {
            "title": title,
            "author": author,
            "body": body,
            "pub_time": pub_time,
            "url": url
        }, None  # None = no error
    
    except Exception as e:
        return None, str(e)


def save_article(data, index):
    """保存文章到知识库"""
    url = data["url"]
    title = data["title"]
    body = data["body"]
    
    # 文件名
    safe_title = re.sub(r'[\\/:*?"<>|]', ' ', title)[:40].strip()
    filename = f"{safe_title}.md"
    filepath = os.path.join(KB_DIR, filename)
    
    # 写入Markdown
    content = f"""> 作者: 晟贤堂风水研究院
> 来源: {url}
> 收集时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
> 原文标题: {title}

{body}
"""
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    
    # 更新索引
    index[url] = {
        "url": url,
        "title": title,
        "author": "晟贤堂风水研究院",
        "date": data.get("pub_time", datetime.now().strftime('%Y-%m-%d %H:%M')),
        "file": filepath,
        "chars": len(body),
        "extracted_at": datetime.now().isoformat()
    }
    
    return filepath


def main():
    import sys
    
    index = load_index()
    print(f"📚 已收录文章: {len(index)}篇")
    existing_urls = set(index.keys())
    
    # 收集所有目标URL
    target_urls = set()
    
    # 1. 添加种子URL
    for url in SEED_URLS:
        target_urls.add(url)
    
    # 2. 从搜索中找新URL
    if "--url" not in sys.argv:
        print("\n🔍 多轮搜索中...")
        for query in SEARCH_QUERIES:
            print(f"   搜索: {query}")
            results = firecrawl_search(query, limit=5)
            for res in results:
                url = res.get("url", "")
                if "mp.weixin.qq.com" in url:
                    target_urls.add(url)
            time.sleep(1)
    
    # 3. 如果指定了 --url
    for arg in sys.argv[1:]:
        if "mp.weixin.qq.com" in arg:
            target_urls.add(arg)
    
    print(f"\n📋 共发现 {len(target_urls)} 个文章URL")
    print(f"📥 待下载: {len(target_urls - existing_urls)} 篇 (已有 {len(existing_urls)} 篇)")
    
    # 下载文章
    new_count = 0
    for url in target_urls:
        if url in existing_urls and "--all" not in sys.argv:
            print(f"  ⏭️ 跳过(已有): {url[:50]}")
            continue
        
        print(f"  ↓ 下载中: {url[:50]}...")
        result, error = extract_article(url)
        
        if result is None:
            print(f"    ❌ 失败: {error}")
            continue
        
        body = result.get("body", "")
        if len(body) < 100:
            print(f"    ❌ 内容不足: {len(body)}字")
            continue
        
        filepath = save_article(result, index)
        print(f"    ✅ 保存: {os.path.basename(filepath)} ({len(body)}字)")
        new_count += 1
        time.sleep(2)  # 礼貌延迟
    
    # 保存索引
    save_index(index)
    
    print(f"\n📊 本次新增: {new_count}篇 | 总计: {len(index)}篇")
    print(f"📁 保存目录: {KB_DIR}")


if __name__ == "__main__":
    main()
