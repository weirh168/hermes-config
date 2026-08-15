#!/usr/bin/env python3
"""
酸菜行业知识库自动采集 — Cron 07:30
每日采集：行业报告摘要 + 市场数据 + 政策法规 + 消费趋势
写入 02_行业知识/
"""
import os, re, subprocess, json
from datetime import datetime
log = lambda m: print(f'  {m}', flush=True)
from urllib.parse import quote
from collections import defaultdict

KB_DIR = "E:/课程/知识库/02_行业知识"
today = datetime.now().strftime("%Y-%m-%d")
now_ts = datetime.now().strftime("%Y-%m-%d %H:%M")

os.makedirs(KB_DIR, exist_ok=True)

def curl_fetch(url, output_file=None):
    """两步法：curl -o 文件，返回内容"""
    import tempfile
    if not output_file:
        output_file = tempfile.mktemp(suffix=".html")
    cmd = ["curl", "-s", "-o", output_file, "--max-time", "20", "-L",
           "-H", "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
           "-H", "Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
           "-H", "Accept-Language: zh-CN,zh;q=0.9",
           url]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=25)
    if result.returncode != 0:
        return None
    try:
        with open(output_file, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
        if os.path.exists(output_file):
            os.unlink(output_file)
        return content if len(content) > 200 else None
    except:
        return None

def clean_text(text):
    text = re.sub(r'<script[^>]*>.*?</script>', '', text, flags=re.DOTALL)
    text = re.sub(r'<style[^>]*>.*?</style>', '', text, flags=re.DOTALL)
    text = re.sub(r'<[^>]+>', ' ', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text[:200]

# ── 行业关键词矩阵 ──
INDUSTRY_QUERIES = {
    "行业报告": [
        "酸菜行业 市场规模 2026",
        "泡菜行业 发展趋势",
        "发酵食品 市场报告",
        "中国酱腌菜行业 现状",
        "食品行业 年度报告 2026",
    ],
    "市场数据": [
        "酸菜 市场份额 品牌排名",
        "泡菜 消费数据 增长率",
        "调味品 市场 2026 数据",
        "预制菜 行业 数据 2026",
        "传统食品 消费趋势 2026",
    ],
    "政策法规": [
        "食品安全 国家标准 2026",
        "酱腌菜 质量标准 最新",
        "食品添加剂 使用标准 最新",
        "食品溯源 政策 2026",
        "预包装食品 标签 法规",
    ],
    "消费趋势": [
        "零添加 食品 消费趋势",
        "健康饮食 消费者 调研",
        "传统发酵 食品 消费升级",
        "食品安全 消费者 关注 2026",
        "中高端 调味品 消费趋势",
    ],
}

# ── 采集结果 ──
results = {k: [] for k in INDUSTRY_QUERIES}

for category, queries in INDUSTRY_QUERIES.items():
    for query in queries:
        try:
            encoded = quote(query)
            content = curl_fetch(f"https://www.sogou.com/web?query={encoded}")
            if not content:
                continue
            
            # 提取标题+摘要
            titles = re.findall(r'<h3[^>]*>.*?<a[^>]*>(.*?)</a>', content, re.DOTALL)[:3]
            snippets = re.findall(r'<p class="str_info[^"]*">(.*?)</p>', content, re.DOTALL)[:3]
            links = re.findall(r'<h3[^>]*>.*?<a[^>]*href="([^"]+)"', content, re.DOTALL)[:3]
            
            for i, t in enumerate(titles[:3]):
                title = clean_text(t)
                snippet = clean_text(snippets[i]) if i < len(snippets) else ""
                link = links[i] if i < len(links) else ""
                if len(title) > 8:
                    results[category].append({
                        "query": query,
                        "title": title,
                        "snippet": snippet,
                        "link": link,
                    })
        except:
            pass

# ── 百度搜索补充（通过Playwright浏览器）──
log("  🔍 百度搜索补充...")
import subprocess as _sp_baidu
for category, queries in INDUSTRY_QUERIES.items():
    for query in queries[:2]:  # 每个类别只搜前2个关键词，控制时间
        try:
            r = _sp_baidu.run(
                ["python3", "C:/Users/P15/AppData/Local/hermes/scripts/sauerkraut-playwright-search.py", query, "4"],
                capture_output=True, text=True, timeout=25
            )
            if r.returncode == 0:
                baidu_items = json.loads(r.stdout)
                for item in baidu_items:
                    # 去重
                    title = item.get("title", "")
                    if len(title) > 8:
                        results[category].append({
                            "query": query,
                            "title": title,
                            "snippet": item.get("abstract", ""),
                            "link": item.get("link", ""),
                        })
        except:
            pass

# ── 从已有内容提取行业洞察 ──
# 扫描竞品数据中的行业信息
comp_dir = "E:/课程/知识库/06_电商竞品"
key_insights = []
if os.path.isdir(comp_dir):
    comp_files = sorted([f for f in os.listdir(comp_dir) if f.endswith('.md') and '酸菜竞品' in f],
                        reverse=True)[:3]
    for cf in comp_files:
        fp = os.path.join(comp_dir, cf)
        try:
            with open(fp, 'r', encoding='utf-8') as f:
                text = f.read()
            # 提取品牌排名信息
            brands = re.findall(r'\|[^|]*?(六必居|吉香居|榆园|翠花|饭扫光|北大荒|李记乐宝|鱼泉|老干妈|味聚特|川南)[^|]*\|', text)
            prices = re.findall(r'(\d+\.?\d*元)[^)]*', text)
            source = cf.replace('.md', '')
            key_insights.append({
                "source": source,
                "brands": list(set(brands))[:5],
                "prices": prices[:3],
            })
        except:
            pass

# ── 生成行业日报 ──
md = f"# 酸菜行业知识日报 · {today}\n\n"
md += f"> 采集时间：{now_ts}\n"
md += f"> 数据源：搜狗搜索 · 知识库交叉\n\n---\n\n"

total_items = 0

# 四大板块
section_icons = {
    "行业报告": "📊",
    "市场数据": "📈",
    "政策法规": "📋",
    "消费趋势": "👥",
}

for category, items in results.items():
    icon = section_icons.get(category, "📌")
    md += f"## {icon} {category}\n\n"
    
    if not items:
        md += "> 暂无新数据\n\n"
        continue
    
    # 按查询分组
    query_groups = defaultdict(list)
    for item in items:
        query_groups[item["query"]].append(item)
    
    for query, group_items in query_groups.items():
        md += f"**{query}**\n\n"
        for item in group_items:
            md += f"- **{item['title']}**\n"
            if item['snippet']:
                md += f"  > {item['snippet'][:150]}\n"
            if item['link']:
                md += f"  🔗 {item['link']}\n"
            md += "\n"
            total_items += 1

# 知识库交叉洞察
if key_insights:
    md += "## 🔍 知识库交叉洞察\n\n"
    md += "来自竞品数据的行业趋势：\n\n"
    for insight in key_insights:
        md += f"### {insight['source']}\n\n"
        if insight['brands']:
            md += f"- 提及品牌：{'、'.join(insight['brands'])}\n"
        if insight['prices']:
            md += f"- 价格信息：{'、'.join(insight['prices'])}\n"
        md += "\n"

md += "---\n\n"
md += f"## 📊 本日统计\n\n"
md += f"- 采集条目：{total_items} 条\n"
md += f"- 覆盖类别：{sum(1 for v in results.values() if v)}/{len(results)}\n"
md += f"- 知识库交叉：{len(key_insights)} 个来源\n\n"

md += "---\n*自动生成于 " + now_ts + "*"

# 保存
filepath = f"{KB_DIR}/行业日报_{today}.md"
with open(filepath, "w", encoding="utf-8") as f:
    f.write(md)

print(f"✅ 行业知识日报: {filepath}")
print(f"   采集: {total_items}条, {sum(1 for v in results.values() if v)}个类别")
print(f"===OUTPUT==={filepath}")

# 微信推送
import subprocess as _sp
_sp.run(["python3", "C:/Users/P15/AppData/Local/hermes/scripts/sauerkraut-wechat-push.py",
         "--subject", f"🏭 行业知识日报 · {today}",
         f"采集: {total_items}条行业数据, 覆盖{sum(1 for v in results.values() if v)}个类别"],
        timeout=120, capture_output=True)
