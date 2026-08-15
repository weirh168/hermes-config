#!/usr/bin/env python3
"""
酸菜知识库网络积累 — Cron 07:00
覆盖：RSS订阅源 + 百度/微博热搜 + 竞品舆情监控
"""
import subprocess, os, re, json
from datetime import datetime
from search_bridge import search_bing, search_site
from urllib.parse import quote

today = datetime.now().strftime("%Y-%m-%d")
kb_dir = "E:/课程/知识库"
log_file = f"/tmp/knowledge_collect_{today}.log"

def log(msg):
    timestamp = datetime.now().strftime("%H:%M:%S")
    line = f"[{timestamp}] {msg}"
    print(line)
    with open(log_file, "a") as f:
        f.write(line + "\n")

def fetch_url(url, headers=None, output_file=None):
    """安全抓取URL，两步法：curl -o 文件，再 python 读"""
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
        with open(output_file, "r", encoding="utf-8") as f:
            content = f.read()
        os.unlink(output_file)
        return content if len(content) > 100 else None
    except:
        return None

def clean_text(html_text):
    """简单去标签"""
    text = re.sub(r'<script[^>]*>.*?</script>', '', html_text, flags=re.DOTALL)
    text = re.sub(r'<style[^>]*>.*?</style>', '', text, flags=re.DOTALL)
    text = re.sub(r'<[^>]+>', ' ', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text

# ── 1. 百度热搜 ──
log("🔥 抓取百度热搜...")
try:
    content = fetch_url("https://top.baidu.com/board?tab=realtime")
    if content:
        # 提取热搜词条
        hot_items = re.findall(r'<div class="c-single-text-ellipsis">(.*?)</div>', content)
        # 筛选食品/餐饮相关
        food_keywords = ['食', '菜', '餐', '厨', '米', '面', '肉', '鱼', '茶', '酒', 
                        '奶', '蛋', '豆', '果', '蔬', '粮', '油', '盐', '酱', '醋',
                        '安全', '健康', '营养', '外卖', '预制', '品牌', '网红']
        food_hot = []
        for item in hot_items[:50]:
            item_clean = clean_text(item)
            if any(kw in item_clean for kw in food_keywords):
                food_hot.append(item_clean)
        
        if food_hot:
            hot_md = f"# 百度热搜 · 食品餐饮相关 · {today}\n\n"
            hot_md += f"> 采集时间：{datetime.now().strftime('%H:%M')}\n\n"
            hot_md += "| # | 热搜词 |\n|---|--------|\n"
            for i, h in enumerate(food_hot[:15], 1):
                hot_md += f"| {i} | {h} |\n"
            
            os.makedirs(f"{kb_dir}/04_自动抓取", exist_ok=True)
            with open(f"{kb_dir}/04_自动抓取/热搜_{today}.md", "w", encoding="utf-8") as f:
                f.write(hot_md)
            log(f"  百度热搜: {len(food_hot)}条食品相关")
        else:
            log("  百度热搜: 无食品相关条目")
except Exception as e:
    log(f"  百度热搜抓取失败: {e}")

# ── 2. 知乎热榜（替代微博热搜） ──
log("📊 抓取知乎热榜...")
try:
    content = fetch_url("https://www.zhihu.com/hot")
    if content:
        hot_items = re.findall(r'"titleArea".*?"text":"(.*?)"', content)
        if not hot_items:
            hot_items = re.findall(r'HotListCard-title.*?>(.*?)<', content, re.DOTALL)
        
        food_keywords = ['食', '菜', '餐', '厨', '吃', '喝', '味道', '外卖',
                        '健康', '安全', '营养', '品牌', '网红店', '预制菜',
                        '酸菜', '泡菜', '酱菜', '发酵']
        food_hot = [clean_text(h) for h in hot_items[:30] 
                   if any(kw in h for kw in food_keywords)]
        
        if food_hot:
            with open(f"{kb_dir}/04_自动抓取/热搜_{today}.md", "a", encoding="utf-8") as f:
                f.write(f"\n## 知乎热榜 · 食品相关\n\n")
                f.write(f"> 采集时间：{datetime.now().strftime('%H:%M')}\n\n")
                for i, h in enumerate(food_hot[:10], 1):
                    f.write(f"{i}. {h}\n")
            log(f"  知乎热榜: {len(food_hot)}条食品相关")
except Exception as e:
    log(f"  知乎热榜抓取失败: {e}")

# ── 3. 食品行业RSS订阅 ──
log("📰 抓取食品行业资讯...")
rss_sources = [
    ("食品伙伴网", "https://news.foodmate.net/"),
    ("中国食品安全网", "https://www.cfsn.cn/"),
]

articles = []
for name, url in rss_sources:
    try:
        content = fetch_url(url)
        if not content:
            log(f"  {name}: 获取失败")
            continue
        
        # 提取标题和链接
        # 食品伙伴网
        title_links = re.findall(r'<a[^>]*href=["\']([^"\']*)["\'][^>]*>([^<]{10,80})</a>', content)
        
        food_kw = ['酸菜', '泡菜', '酱菜', '发酵', '腌', '食品', '标准', '法规',
                   '添加剂', '安全', '餐饮', '调味', '传统', '工艺', '溯源',
                   '品牌', '老字号', '出口', '行业', '政策', '监管']
        
        matched = []
        for link, title in title_links[:200]:
            clean_t = clean_text(title)
            if len(clean_t) < 10:
                continue
            if any(kw in clean_t for kw in food_kw):
                if link.startswith('/'):
                    link = url.rstrip('/') + link
                matched.append((clean_t, link))
        
        if matched:
            articles.append((name, matched[:10]))
            log(f"  {name}: {len(matched)}篇相关（取前10）")
        else:
            log(f"  {name}: 无匹配文章")
    except Exception as e:
        log(f"  {name}: 失败 - {e}")

# ── 4. 竞品舆情监控 ──
log("🔍 竞品舆情监控...")
competitors = [
    ("六必居", "六必居 酱菜 新闻"),
    ("吉香居", "吉香居 泡菜 动态"),
    ("榆园", "榆园 酸菜 东北"),
    ("北大荒", "北大荒 酸菜"),
    ("饭扫光", "饭扫光 酸菜"),
]

for brand, keyword in competitors:
    try:
        # 使用 B站 搜索竞品动态（最可靠数据源）
        encoded = quote(keyword)
        url = f"https://api.bilibili.com/x/web-interface/search/type?search_type=video&keyword={encoded}"
        content = fetch_url(url, headers={"User-Agent": "Mozilla/5.0"})
        
        if content and '{' in content[:5]:
            data = json.loads(content)
            videos = data.get("data", {}).get("result", [])[:5]
            if videos:
                for v in videos:
                    title = clean_text(v.get("title", "")).replace("\\u003c", "<").replace("\\u003e", ">")
                    play = v.get("play", 0)
                    articles.append(("B站竞品", [(f"{brand} | {title} | 播放:{play}", 
                                                   f"https://bilibili.com/video/{v.get('bvid','')}")]))
    except Exception as e:
        log(f"  {brand}: 舆情抓取失败 - {e}")

# ── 5. 写入知识库 ──
log("💾 写入知识库...")
if articles:
    os.makedirs(f"{kb_dir}/04_自动抓取", exist_ok=True)
    
    md = f"# 网络知识积累日报 · {today}\n\n"
    md += f"> 自动采集时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
    md += f"> 覆盖：行业资讯 + 百度/知乎热搜 + 竞品舆情\n\n---\n\n"
    
    # 行业资讯
    md += "## 食品行业资讯\n\n"
    for source, items in articles:
        if source in ["B站竞品"]:
            continue
        md += f"### 📰 {source}\n\n"
        for title, link in items:
            md += f"- [{title}]({link})\n"
        md += "\n"
    
    # 竞品舆情
    md += "## 竞品舆情\n\n"
    for source, items in articles:
        if source == "B站竞品":
            for title, link in items:
                md += f"- {title}\n  🔗 {link}\n\n"
    
    md += f"\n---\n*自动采集于 {datetime.now().strftime('%Y-%m-%d %H:%M')}*"
    
    filepath = f"{kb_dir}/04_自动抓取/网络积累_{today}.md"
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(md)
    
    log(f"  已保存: {filepath}")
    # 输出路径供 Cron 读取
    print(f"===OUTPUT==={filepath}")
    print(f"===KB_DIR==={kb_dir}/04_自动抓取/")
else:
    log("  无新内容")

log("✅ 知识库网络积累完成")

# 微信推送
import subprocess as _sp
_sp.run(["python3", "C:/Users/P15/AppData/Local/hermes/scripts/sauerkraut-wechat-push.py",
         "--subject", f"🌐 知识库网络积累 · {today.split(' ')[0] if ' ' in today else today}",
         f"热搜: {len(hot_items) if 'hot_items' in dir() else 0}条, RSS: {len([a for a in articles if a[0] not in ['B站竞品']])}条, 竞品舆情: {len([a for a in articles if a[0] == 'B站竞品'])}条"],
        timeout=60, capture_output=True)
