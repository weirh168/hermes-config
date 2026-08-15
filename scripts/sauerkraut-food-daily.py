#!/usr/bin/env python3
"""
酸菜食品行业日报 — Cron 18:00
每日抓取食品行业综合热点，生成日报
"""
import subprocess, os, re, json
from datetime import datetime
from urllib.parse import quote
from collections import defaultdict

today = datetime.now().strftime("%Y-%m-%d")
output_dir = f"E:/课程/AI知识库/食品行业"
os.makedirs(output_dir, exist_ok=True)

def curl_fetch(url, output_file=None, headers=None):
    """两步法：curl -o 文件，再 python 读"""
    import tempfile
    if not output_file:
        output_file = tempfile.mktemp(suffix=".html")
    cmd = ["curl", "-s", "-o", output_file, "--max-time", "20", "-L"]
    if headers:
        for k, v in headers.items():
            cmd += ["-H", f"{k}: {v}"]
    cmd.append(url)
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=25)
    if result.returncode != 0:
        return None
    try:
        with open(output_file, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
        os.unlink(output_file)
        return content if len(content) > 100 else None
    except:
        return None

def clean_text(text):
    text = re.sub(r'<script[^>]*>.*?</script>', '', text, flags=re.DOTALL)
    text = re.sub(r'<style[^>]*>.*?</style>', '', text, flags=re.DOTALL)
    text = re.sub(r'<[^>]+>', ' ', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text

# ── 食品关键词（两级体系）──
FOOD_KEYWORDS_L1 = [
    '酸菜', '泡菜', '酱菜', '腌菜', '发酵', '食品',
    '餐饮', '预制菜', '调味品', '食品安全', '添加剂',
    '溯源', '老字号', '价格', '涨价', '促销', '电商',
]

FOOD_KEYWORDS_L2 = [
    '酸菜', '泡菜', '酱菜', '发酵', '腌制', '蔬菜', '白菜',
    '食品', '餐饮', '外卖', '厨房', '食谱', '烹饪',
    '超市', '生鲜', '品牌', '老字号', '消费', '健康',
    '营养', '安全', '检测', '标准', '法规', '监管',
    '添加剂', '防腐剂', '溯源', '有机', '绿色', '零添加',
]

all_food_items = []

# ── 1. 微博热搜 ──
print("🔥 抓取微博热搜...")
try:
    content = curl_fetch("https://weibo.com/ajax/side/hotSearch")
    if content:
        data = json.loads(content)
        realtime = data.get("data", {}).get("realtime", [])
        for item in realtime:
            word = item.get("word", "")
            rank = item.get("rank", 0)
            if any(kw in word for kw in FOOD_KEYWORDS_L2):
                all_food_items.append(("微博热搜", rank, word, ""))
        print(f"   ✅ 微博: {len(all_food_items)}条")
except Exception as e:
    # 无Cookie方式失败，尝试带Cookie
    try:
        content = curl_fetch("https://weibo.com/ajax/side/hotSearch",
                             headers={"Cookie": "SUB=_2AkMSpXwqf8NxqwJRmP8Rym3jbIhJzA_EieKj7SdSJRMxHRl-yT9jqhQHtRB6PZGLkMXGcBk3Jb_7qNxX"})
        if content:
            data = json.loads(content)
            realtime = data.get("data", {}).get("realtime", [])
            for item in realtime:
                word = item.get("word", "")
                rank = item.get("rank", 0)
                if any(kw in word for kw in FOOD_KEYWORDS_L2):
                    all_food_items.append(("微博热搜", rank, word, ""))
    except:
        print("   ❌ 微博不可达")

# ── 2. 百度热搜 ──
print("🔥 抓取百度热搜...")
try:
    content = curl_fetch("https://top.baidu.com/board?tab=realtime")
    if content:
        # 双模式提取
        items = re.findall(r'"word":"([^"]+)"', content)
        for item in items[:30]:
            if any(kw in item for kw in FOOD_KEYWORDS_L2):
                all_food_items.append(("百度热搜", 0, item, ""))
except:
    print("   ❌ 百度不可达")

# ── 3. 搜狗搜索食品专项 ──
print("🔍 搜狗搜索食品专项...")
food_queries = ["食品行业 今日 热点", "食品安全 新闻", "酸菜 品牌 动态",
                "餐饮行业 趋势", "预制菜 最新", "食品添加剂 标准"]
for q in food_queries:
    try:
        encoded = quote(q)
        content = curl_fetch(f"https://www.sogou.com/web?query={encoded}")
        if content:
            titles = re.findall(r'<h3[^>]*>.*?<a[^>]*>(.*?)</a>', content, re.DOTALL)
            links = re.findall(r'<h3[^>]*>.*?<a[^>]*href="([^"]+)"', content, re.DOTALL)
            for i, (t, l) in enumerate(zip(titles[:5], links[:5])):
                title_clean = clean_text(t)
                if len(title_clean) > 8:
                    all_food_items.append((f"搜狗-{q[:4]}", i, title_clean, l))
            print(f"   {q}: {len(titles[:5])}条")
    except:
        pass

# ── 4. B站食品相关视频 ──
print("📺 B站食品视频...")
bili_queries = ["美食 热门", "食品安全", "酸菜 做法", "厨房 技巧"]
for q in bili_queries:
    try:
        encoded = quote(q)
        url = f"https://api.bilibili.com/x/web-interface/search/type?search_type=video&keyword={encoded}"
        content = curl_fetch(url, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "application/json, text/plain, */*",
            "Referer": "https://www.bilibili.com/",
        })
        if content and content.strip().startswith("{"):
            data = json.loads(content)
            for v in data.get("data", {}).get("result", [])[:5]:
                title = v.get("title", "")
                play = v.get("play", 0)
                bvid = v.get("bvid", "")
                # 去HTML标签
                title = re.sub(r'<[^>]+>', '', title)
                all_food_items.append(("B站", play, title, f"https://bilibili.com/video/{bvid}"))
        print(f"   {q}: OK")
    except:
        pass

# ── 去重 ──
seen = set()
unique_items = []
for src, rank, title, url in all_food_items:
    if title not in seen:
        seen.add(title)
        unique_items.append((src, rank, title, url))

# ── 按来源排序 ──
unique_items.sort(key=lambda x: x[0])

# ── 生成日报 ──
now = datetime.now().strftime("%Y-%m-%d %H:%M")
md = f"# 食品行业日报 · {today}\n\n"
md += f"> 采集时间：{now}\n"
md += f"> 覆盖：微博热搜 + 百度热搜 + 搜狗搜索 + B站\n\n---\n\n"

# 来源分组
sources = defaultdict(list)
for src, rank, title, url in unique_items:
    sources[src].append((title, url, rank))

for src in sorted(sources.keys()):
    items = sources[src]
    md += f"## 📍 {src}\n\n"
    for title, url, rank in items[:10]:
        if rank:
            md += f"- [排名{rank}] {title}"
        else:
            md += f"- {title}"
        if url:
            md += f"  \n  🔗 {url}"
        md += "\n"
    md += "\n"

# 食品相关统计
food_related = [t for _, _, t, _ in unique_items if any(kw in t for kw in FOOD_KEYWORDS_L1)]
md += "---\n\n"
md += f"## 📊 本日统计\n\n"
md += f"- 总相关条目：{len(unique_items)}\n"
md += f"- 强相关条目（一级关键词）：{len(food_related)}\n"
md += f"- 覆盖来源：{len(sources)}\n\n"

md += "---\n*自动生成于 " + now + "*"

filepath = f"{output_dir}/{today}.md"
with open(filepath, "w", encoding="utf-8") as f:
    f.write(md)

print(f"✅ 食品行业日报已生成: {filepath}")
print(f"   总条目: {len(unique_items)}")
print(f"===OUTPUT==={filepath}")

# 微信推送
import subprocess as _sp
_sp.run(["python3", "C:/Users/P15/AppData/Local/hermes/scripts/sauerkraut-wechat-push.py",
         "--subject", f"🍜 食品行业日报 · {today}",
         f"总条目: {len(unique_items)}, 强相关: {len(food_related)}, 来源: {len(sources)}个"],
        timeout=120, capture_output=True)
