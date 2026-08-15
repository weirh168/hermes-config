#!/usr/bin/env python3
"""
酸菜公众号文章采集 — Cron 16:00
从搜狗微信搜索采集食品/营销/酸菜相关公众号文章
"""
import json, os, re, subprocess, time
from datetime import datetime
from urllib.parse import quote

KB_DIR = "E:/课程/知识库/04_自动抓取/公众号"
INDEX_FILE = f"{KB_DIR}/文章索引.json"
today = datetime.now().strftime("%Y-%m-%d")
os.makedirs(KB_DIR, exist_ok=True)

# 搜索关键词（食品+营销+AI+酸菜）
QUERIES = [
    "酸菜美食", "酸菜做法", "家常菜食谱",
    "食品安全 零添加", "传统发酵食品",
    "食品营销 案例", "餐饮营销 干货",
    "AI营销 工具", "AI文案 短视频",
    "预制菜 行业", "调味品 市场",
]

HEADERS = [
    "-H", "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "-H", "Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "-H", "Accept-Language: zh-CN,zh;q=0.9",
]

log = lambda m: print(f"  {m}", flush=True)

def load_index():
    if os.path.exists(INDEX_FILE):
        with open(INDEX_FILE) as f: return json.load(f)
    return {}

def save_index(idx):
    with open(INDEX_FILE, "w") as f: json.dump(idx, f, ensure_ascii=False, indent=2)

def sogou_wechat_search(keyword, page=1):
    """搜狗微信搜索"""
    encoded = quote(keyword)
    url = f"https://weixin.sogou.com/weixin?type=2&query={encoded}&page={page}"
    tmp = f"/tmp/sogou_wx_{keyword[:4]}_{page}.html"
    
    r = subprocess.run(["curl","-s","-o",tmp,"--max-time","20"] + HEADERS + [url],
                       capture_output=True, text=True, timeout=25)
    if r.returncode != 0 or not os.path.exists(tmp) or os.path.getsize(tmp) < 200:
        return []
    
    with open(tmp, "r", encoding="utf-8", errors="ignore") as f:
        html = f.read()
    try: os.remove(tmp)
    except: pass
    return parse_articles(html)

def parse_articles(html):
    """从搜狗微信搜索结果HTML提取文章"""
    articles = []
    blocks = re.split(r'<div class="txt-box">', html)
    
    for block in blocks[1:]:
        art = {}
        
        # 标题+链接
        m = re.search(r'<a[^>]*target="_blank"[^>]*href="([^"]*)"[^>]*>(.*?)</a>', block, re.DOTALL)
        if not m:
            m = re.search(r'<a[^>]*href="([^"]*)"[^>]*target="_blank"[^>]*>(.*?)</a>', block, re.DOTALL)
        if m:
            link = m.group(1)
            title = re.sub(r'<[^>]+>', '', m.group(2)).strip()
            import html as html_mod
            title = html_mod.unescape(title)
            if link.startswith("/link"):
                link = "https://weixin.sogou.com" + link
            art["link"] = link
            art["title"] = title
        
        # 摘要
        dm = re.search(r'class="txt-info"[^>]*>(.*?)</div>', block, re.DOTALL)
        if dm:
            art["desc"] = re.sub(r'<[^>]+>', '', dm.group(1)).strip()[:200]
        
        # 日期
        tm = re.search(r"timeConvert\('(\d+)'\)", block)
        if tm:
            import datetime as dt
            art["date"] = dt.datetime.fromtimestamp(int(tm.group(1))).strftime("%Y-%m-%d")
        else:
            dm2 = re.search(r'(\d{4}-\d{2}-\d{2})', block)
            art["date"] = dm2.group(1) if dm2 else today
        
        if art.get("title") and art.get("link"):
            articles.append(art)
    
    return articles

def collect():
    print(f"📰 公众号文章采集 | {today}")
    index = load_index()
    existing = set(index.keys())
    all_new = []
    
    for kw in QUERIES:
        log(f"搜索: {kw}")
        articles = sogou_wechat_search(kw, 1)
        time.sleep(6)  # 搜狗反爬间隔
        
        for art in articles:
            link = art["link"]
            if link in existing:
                continue
            existing.add(link)
            art["keyword"] = kw
            all_new.append(art)
            log(f"  + {art['title'][:30]}...")
    
    # 更新索引
    for art in all_new:
        key = art["link"]
        index[key] = {
            "title": art["title"],
            "desc": art.get("desc", ""),
            "date": art.get("date", today),
            "keyword": art.get("keyword", ""),
            "collected": today,
        }
    save_index(index)
    
    # 生成日报
    md = f"# 公众号文章日报 · {today}\n\n"
    md += f"> 采集：{len(all_new)}篇新文章 | 累计：{len(index)}篇\n\n"
    
    if all_new:
        md += "## 📰 今日新文章\n\n"
        for art in all_new[:30]:
            md += f"- **{art['title']}**\n"
            if art.get("desc"):
                md += f"  > {art['desc'][:100]}\n"
            md += f"  来源: {art.get('keyword','')} | {art.get('date','')}\n\n"
    
    md += "---\n*自动生成于 " + datetime.now().strftime('%Y-%m-%d %H:%M') + "*"
    
    fp = f"{KB_DIR}/公众号日报_{today}.md"
    with open(fp, "w") as f: f.write(md)
    
    print(f"\n✅ 公众号日报: {fp}")
    print(f"   新增: {len(all_new)}篇 | 累计: {len(index)}篇")
    print(f"===OUTPUT==={fp}")
    
    # 微信推送
    subprocess.run(["python3","C:/Users/P15/AppData/Local/hermes/scripts/sauerkraut-wechat-push.py",
        "--subject",f"📰 公众号文章 · {today}",
        f"新增{len(all_new)}篇, 累计{len(index)}篇食品/营销文章"],
        timeout=120, capture_output=True)

if __name__ == "__main__":
    collect()
