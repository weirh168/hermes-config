#!/usr/bin/env python3
"""重试下载失败的晟贤堂文章"""
import json, os, re, requests, time, datetime

TARGET_DIR = "E:/课程/命理知识库/06_外部收集/兰志勇_公众号文章"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

def extract_title(html):
    m = re.search(r"var msg_title\s*=\s*'([^']+)'\.html\(false\)", html)
    if m: return m.group(1).strip()
    m = re.search(r'var msg_title\s*=\s*"([^"]+)"', html)
    if m: return m.group(1).replace('\\', '').strip()
    m = re.search(r'<title>([^<]+)</title>', html)
    if m: return m.group(1).strip()
    return None

def extract_content(html):
    m = re.search(r'id="js_content"[^>]*>(.*?)</div>\s*<script[^>]*nonce', html, re.DOTALL)
    if not m:
        m = re.search(r'id="js_content"[^>]*>(.*?)</div>', html, re.DOTALL)
    if not m: return ""
    raw = m.group(1)
    raw = re.sub(r'<br\s*/?>', '\n', raw)
    raw = re.sub(r'<[^>]+>', '', raw)
    raw = re.sub(r'&nbsp;', ' ', raw)
    raw = re.sub(r'\n{3,}', '\n\n', raw)
    return raw.strip()

def save(article, content):
    safe = re.sub(r'[\\/:*?"<>|]', '_', article['title'].strip()[:60])
    fp = os.path.join(TARGET_DIR, f"{safe}.md")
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

{content}
"""
    with open(fp, 'w', encoding='utf-8') as f:
        f.write(md)
    return True

# 重试失败的文章
s = requests.Session()
s.get("https://www.sogou.com/", headers=HEADERS, timeout=10)
r = s.get("https://weixin.sogou.com/weixin?type=2&query=晟贤堂&ie=utf8", headers=HEADERS, timeout=15)
search_url = r.url

# 从第3页开始（前2页已成功）
all_pages = []
for page in range(3, 6):
    r = s.get(f"https://weixin.sogou.com/weixin?type=2&query=晟贤堂&page={page}&ie=utf8",
              headers=HEADERS, timeout=15)
    boxes = re.findall(r'<div class="txt-box">(.*?)</div>\s*</div>', r.text, re.DOTALL)
    for box in boxes:
        m = re.search(r'<h3>.*?<a[^>]*href="(/link[^"]+)"[^>]*>', box, re.DOTALL)
        tm = re.search(r'<h3>.*?<a[^>]*>(.*?)</a>', box, re.DOTALL)
        if m:
            title = re.sub(r'<[^>]+>', '', tm.group(1)).strip() if tm else "未知"
            title = title.replace('&mdash;', '—').replace('&amp;', '&')
            all_pages.append({"title": title, "path": m.group(1).split('&amp;')[0]})
    print(f"第{page}页: {len(boxes)} 篇")
    time.sleep(3)

# 去重
seen = set()
unique = []
for a in all_pages:
    if a["title"] not in seen:
        seen.add(a["title"])
        unique.append(a)

# 跳过已下载的
downloaded_titles = set()
for f in os.listdir(TARGET_DIR):
    if f.endswith('.md'):
        t = f.replace('.md', '').replace('_', '')
        downloaded_titles.add(t)

retry, fail = 0, 0
for i, meta in enumerate(unique):
    title = meta["title"]
    # 检查是否已存在
    safe = re.sub(r'[\\/:*?"<>|]', '_', title.strip()[:60])
    if os.path.exists(os.path.join(TARGET_DIR, f"{safe}.md")) or os.path.exists(os.path.join(TARGET_DIR, f"{title[:30]}.md")):
        print(f"[{i+1}/{len(unique)}] ⏭️  {title[:30]}")
        continue
    
    print(f"[{i+1}/{len(unique)}] 📥 {title[:40]}...")
    
    # 通过搜狗获取微信URL
    sogou_url = f"https://weixin.sogou.com{meta['path']}"
    r2 = s.get(sogou_url, headers={**HEADERS, "Referer": search_url}, timeout=15)
    html = r2.text
    
    wechat_url = None
    if 'mp.weixin.qq.com' in r2.url:
        wechat_url = r2.url
    else:
        uuid = re.search(r"uuid=' \+ '([^']+)'", html)
        token = re.search(r"token=' \+ '([^']+)'", html)
        if uuid and token:
            s.get(f"https://weixin.sogou.com/approve?uuid={uuid.group(1)}&token={token.group(1)}&from=inner",
                  headers=HEADERS, timeout=10)
            time.sleep(1)
            r3 = s.get(sogou_url, headers={**HEADERS, "Referer": search_url}, timeout=15, allow_redirects=True)
            if 'mp.weixin.qq.com' in r3.url:
                wechat_url = r3.url
            else:
                parts = re.findall(r"url \+= '([^']+)'", html)
                if parts:
                    wechat_url = ''.join(parts).replace('"', '').replace('@', '')
    
    if not wechat_url or 'mp.weixin.qq.com' not in str(wechat_url):
        print(f"   ❌ 无法获取微信URL")
        fail += 1
        continue
    
    print(f"   → 微信URL获取成功")
    
    try:
        r4 = requests.get(wechat_url, headers=HEADERS, timeout=30)
        page_html = r4.text
        
        title_text = extract_title(page_html) or title
        content = extract_content(page_html)
        
        if not content:
            # 尝试不同的正文提取
            m = re.search(r'class="rich_media_content[^"]*"[^>]*>(.*?)</div>', page_html, re.DOTALL)
            if m:
                content = re.sub(r'<[^>]+>', '', m.group(1)).strip()[:2000]
        
        author_m = re.search(r'var nickname\s*=\s*htmlDecode\("([^"]+)"\)', page_html)
        author = author_m.group(1).replace('\\', '').strip() if author_m else "晟贤堂风水研究院"
        
        date = "未知时间"
        dm = re.search(r'var create_time\s*=\s*"(\d+)"', page_html)
        if dm:
            ts = int(dm.group(1))
            date = datetime.datetime.fromtimestamp(ts).strftime('%Y-%m-%d %H:%M')
        
        article = {"title": title_text, "author": author, "date": date, "url": wechat_url}
        
        if content:
            save(article, content)
            retry += 1
            print(f"   ✅ {date} | {title_text[:30]}")
        else:
            print(f"   ⚠️ 内容为空")
            fail += 1
    except Exception as e:
        print(f"   ❌ {e}")
        fail += 1
    
    time.sleep(3)

print(f"\n✅ 重试成功: {retry} | ❌ 失败: {fail}")
