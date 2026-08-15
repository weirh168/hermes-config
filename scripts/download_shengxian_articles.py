#!/usr/bin/env python3
"""批量下载晟贤堂风水研究院公众号文章 v4（完整版）"""
import json, os, re, requests, time, datetime

TARGET_DIR = "E:/课程/命理知识库/06_外部收集/兰志勇_公众号文章"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9",
}

def extract_title(html):
    # 新版: var msg_title = 'xxx'.html(false);
    m = re.search(r"var msg_title\s*=\s*'([^']+)'\.html\(false\)", html)
    if m:
        return m.group(1).strip()
    # 旧版: var msg_title = "xxx"
    m = re.search(r'var msg_title\s*=\s*"([^"]+)"', html)
    if m:
        return m.group(1).replace('\\', '').strip()
    # 后备: window.msg_title ||
    m = re.search(r'msg_title\s*\|\|\s*"([^"]*)"', html)
    if m:
        return m.group(1).replace('\\', '').strip()
    # <title> 标签
    m = re.search(r'<title>([^<]+)</title>', html)
    if m:
        return m.group(1).strip()
    return "未知标题"

def extract_author(html):
    # var nickname = htmlDecode("xxx");
    m = re.search(r'var nickname\s*=\s*htmlDecode\("([^"]+)"\)', html)
    if m:
        return m.group(1).replace('\\', '').strip()
    m = re.search(r'var msg_author\s*=\s*"([^"]*)"', html)
    if m and m.group(1):
        return m.group(1).replace('\\', '').strip()
    m = re.search(r'msg_title\s*\|\|\s*"([^"]*)"', html)
    return "晟贤堂风水研究院"

def extract_date(html):
    m = re.search(r'var create_time\s*=\s*"(\d+)"', html)
    if m:
        ts = int(m.group(1))
        return datetime.datetime.fromtimestamp(ts).strftime('%Y-%m-%d %H:%M')
    m = re.search(r'(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2})', html)
    if m:
        return m.group(1)
    return "未知时间"

def extract_content(html):
    """提取文章正文，适应新旧两种微信文章格式"""
    m = re.search(
        r'id="js_content"[^>]*>(.*?)</div>\s*<script[^>]*nonce',
        html, re.DOTALL
    )
    if not m:
        m = re.search(
            r'id="js_content"[^>]*>(.*?)</div>',
            html, re.DOTALL
        )
    if not m:
        return ""
    
    raw = m.group(1)
    # 清理HTML
    raw = re.sub(r'<br\s*/?>', '\n', raw)
    raw = re.sub(r'<p[^>]*>', '\n', raw)
    raw = re.sub(r'</p>', '\n', raw)
    raw = re.sub(r'<section[^>]*>', '', raw)
    raw = re.sub(r'</section>', '\n', raw)
    raw = re.sub(r'<[^>]+>', '', raw)
    raw = re.sub(r'&nbsp;', ' ', raw)
    raw = re.sub(r'&amp;', '&', raw)
    raw = re.sub(r'&lt;', '<', raw)
    raw = re.sub(r'&gt;', '>', raw)
    raw = re.sub(r'&quot;', '"', raw)
    raw = re.sub(r'\n{3,}', '\n\n', raw)
    return raw.strip()

def get_sogou_article_url(session, sogou_url, referer):
    """从Sogou链接获取真实WeChat URL"""
    r = session.get(sogou_url, headers={**HEADERS, "Referer": referer}, timeout=15)
    html = r.text
    
    # 先看是不是直接重定向到了微信
    if 'mp.weixin.qq.com' in r.url:
        return r.url
    
    # approve流程
    uuid = re.search(r"uuid=' \+ '([^']+)'", html)
    token = re.search(r"token=' \+ '([^']+)'", html)
    
    if uuid and token:
        session.get(f"https://weixin.sogou.com/approve?uuid={uuid.group(1)}&token={token.group(1)}&from=inner",
                    headers=HEADERS, timeout=10)
        time.sleep(0.5)
        
        r2 = session.get(sogou_url, headers={**HEADERS, "Referer": referer},
                         timeout=15, allow_redirects=True)
        if 'mp.weixin.qq.com' in r2.url:
            return r2.url
    
    # 从JS解析URL
    parts = re.findall(r"url \+= '([^']+)'", html)
    if parts:
        url = ''.join(parts).replace('"', '').replace('@', '')
        if 'mp.weixin.qq.com' in url:
            return url
    return None

def download_article(wechat_url):
    """下载微信文章"""
    r = requests.get(wechat_url, headers=HEADERS, timeout=30)
    html = r.text
    
    article = {
        "title": extract_title(html),
        "author": extract_author(html),
        "date": extract_date(html),
        "url": wechat_url,
        "content": extract_content(html),
    }
    return article

def save_article(article):
    safe = re.sub(r'[\\/:*?"<>|]', '_', article['title'].strip()[:60])
    filepath = os.path.join(TARGET_DIR, f"{safe}.md")
    if os.path.exists(filepath):
        return False
    md = f"""---
title: {article['title']}
author: {article['author']}
source: 晟贤堂风水研究院
date: {article['date']}
url: {article['url']}
---

# {article['title']}

> 来源：{article['author']}（晟贤堂风水研究院）
> 发布时间：{article['date']}

{article['content']}
"""
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(md)
    return True

# ===== 主流程 =====
s = requests.Session()
s.get("https://www.sogou.com/", headers=HEADERS, timeout=10)
print("✅ 搜狗cookie获取成功")

# 搜索
r = s.get("https://weixin.sogou.com/weixin?type=2&query=晟贤堂&ie=utf8",
          headers=HEADERS, timeout=15)
search_url = r.url

# 收集所有文章链接
all_links = []
for page in range(1, 6):
    r = s.get(f"https://weixin.sogou.com/weixin?type=2&query=晟贤堂&page={page}&ie=utf8",
              headers=HEADERS, timeout=15)
    boxes = re.findall(r'<div class="txt-box">(.*?)</div>\s*</div>', r.text, re.DOTALL)
    for box in boxes:
        m = re.search(r'<h3>.*?<a[^>]*href="(/link[^"]+)"[^>]*>', box, re.DOTALL)
        tm = re.search(r'<h3>.*?<a[^>]*>(.*?)</a>', box, re.DOTALL)
        if m:
            title = re.sub(r'<[^>]+>', '', tm.group(1)).strip() if tm else "未知"
            title = title.replace('&mdash;', '—').replace('&amp;', '&')
            all_links.append({"title": title, "path": m.group(1).split('&amp;')[0]})
    print(f"  第{page}页: {len(boxes)} 篇")
    time.sleep(2)

# 去重
seen = set()
unique = []
for a in all_links:
    if a["title"] not in seen:
        seen.add(a["title"])
        unique.append(a)
print(f"\n共 {len(unique)} 篇去重后文章")

# 已下载的跳过
ALREADY = {"客厅风水_兰志勇风格", "文章改写_萧何祖坟风水", "萧何祖坟风水_头条版",
           "前面收反弓煞气反倒发财的店铺", "适合做生基旺修道旺医疗之人的葫芦穴"}

downloaded, failed = 0, 0
for i, meta in enumerate(unique):
    title = meta["title"]
    if title in ALREADY:
        print(f"[{i+1}/{len(unique)}] ⏭️  {title[:30]}")
        continue
    
    print(f"[{i+1}/{len(unique)}] 📥 {title[:40]}...")
    
    sogou_url = f"https://weixin.sogou.com{meta['path']}"
    wechat_url = get_sogou_article_url(s, sogou_url, search_url)
    
    if not wechat_url:
        print(f"   ❌ 无法获取微信URL")
        failed += 1
        continue
    
    print(f"   → 微信URL获取成功")
    
    try:
        article = download_article(wechat_url)
        if article.get("content"):
            if save_article(article):
                downloaded += 1
                print(f"   ✅ {article['date']} | {article['title'][:30]}")
            else:
                print(f"   ⏭️  已存在")
        else:
            print(f"   ⚠️ 内容为空，可能被反爬拦截")
            failed += 1
    except Exception as e:
        print(f"   ❌ 错误: {e}")
        failed += 1
    
    time.sleep(2)

print(f"\n{'='*40}")
print(f"✅ 新下载: {downloaded} 篇")
print(f"❌ 失败: {failed} 篇")
print(f"📂 目录: {TARGET_DIR}")
