#!/usr/bin/env python3
"""
fengshui-wechat-collect.py — 风水公众号文章自动收集
功能: 从搜狗微信搜索采集晟贤堂风水研究院文章，去重后存入知识库

流程:
1. 搜狗微信搜索 "晟贤堂风水" 关键词
2. 提取标题、摘要、日期、搜狗链接
3. 与 文章索引.json 对比去重
4. 新文章写入 日报_{date}.md + 更新 文章索引.json + 知识库全文.md

输出: E:\课程\国学风水知识库\公众号收集\
"""

import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime
import html as html_mod

# ============ 配置 ============
KB_DIR = "E:/课程/国学风水知识库/公众号收集"
INDEX_FILE = os.path.join(KB_DIR, "文章索引.json")
FULLTEXT_FILE = os.path.join(KB_DIR, "知识库全文.md")
SEARCH_URL = "https://weixin.sogou.com/weixin"
QUERY = "晟贤堂风水"
MAX_PAGES = 3
DELAY = 6  # 搜狗反爬，间隔6秒

HEADERS = [
    "-H", "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "-H", "Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "-H", "Accept-Language: zh-CN,zh;q=0.9",
]


def load_index():
    """加载文章索引"""
    if os.path.exists(INDEX_FILE):
        with open(INDEX_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_index(index):
    """保存文章索引"""
    os.makedirs(os.path.dirname(INDEX_FILE), exist_ok=True)
    with open(INDEX_FILE, "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=2)


def search_sogou(page=1):
    """搜狗微信搜索，返回HTML内容"""
    url = f"{SEARCH_URL}?type=2&query={QUERY}&page={page}"
    tmp_file = f"/tmp/sogou_fengshui_p{page}.html"
    
    cmd = [
        "curl", "-s", "-o", tmp_file, "--max-time", "20",
    ] + HEADERS + [url]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"  ⚠️ 搜索第{page}页失败: curl返回码={result.returncode}")
        return None
    
    if not os.path.exists(tmp_file) or os.path.getsize(tmp_file) < 100:
        print(f"  ⚠️ 搜索第{page}页返回内容过小")
        return None
    
    with open(tmp_file, "r", encoding="utf-8", errors="ignore") as f:
        html = f.read()
    
    return html


def parse_articles(html):
    """从搜狗搜索结果HTML中提取文章信息"""
    articles = []
    
    # 搜狗微信搜索结果中的文章通常在 <div class="txt-box"> 中
    # 提取标题 (h3 标签)
    title_pattern = r'<h3[^>]*>.*?<a[^>]*href="([^"]*)"[^>]*target="_blank">(.*?)</a>'
    # 先按文章块分割
    blocks = re.split(r'<div class="txt-box">', html)
    
    for block in blocks[1:]:  # 跳过第一个分割片段（非文章块）
        article = {}
        
        # 提取标题和链接（target和href顺序不定）
        title_match = re.search(r'<a[^>]*target="_blank"[^>]*href="([^"]*)"[^>]*>(.*?)</a>', block, re.DOTALL)
        if not title_match:
            title_match = re.search(r'<a[^>]*href="([^"]*)"[^>]*target="_blank"[^>]*>(.*?)</a>', block, re.DOTALL)
        if title_match:
            link = title_match.group(1)
            # 清理标题中的HTML标签和实体
            title = re.sub(r'<[^>]+>', '', title_match.group(2)).strip()
            title = html_mod.unescape(title)  # 转换 &ldquo; &rdquo; &hellip; 等
            # 处理搜狗相对路径
            if link.startswith("/link"):
                link = "https://weixin.sogou.com" + link
            article["link"] = link
            article["title"] = title
        
        # 提取摘要 (class=txt-info 或 class=zhong)
        desc_match = re.search(r'class="txt-info"[^>]*>(.*?)</div>', block, re.DOTALL)
        if not desc_match:
            desc_match = re.search(r'class="zhong"[^>]*>(.*?)</div>', block, re.DOTALL)
        if desc_match:
            desc = re.sub(r'<[^>]+>', '', desc_match.group(1)).strip()
            article["desc"] = desc[:200]  # 摘要最多200字
        
        # 提取日期（Unix时间戳格式: timeConvert('1686480872')）
        date_match = re.search(r"timeConvert\('(\d+)'\)", block)
        if date_match:
            import datetime
            ts = int(date_match.group(1))
            dt = datetime.datetime.fromtimestamp(ts)
            article["date"] = dt.strftime("%Y-%m-%d")
        else:
            # 回退：直接匹配日期字符串
            date_match2 = re.search(r'(\d{4}-\d{2}-\d{2})', block)
            if date_match2:
                article["date"] = date_match2.group(1)
            else:
                article["date"] = ""
        
        # 提取公众号名称（优先all-time-y2，其次data-sourcename）
        source_match = re.search(r'class="all-time-y2"[^>]*>(.*?)</span>', block)
        if not source_match:
            source_match = re.search(r'data-sourcename="([^"]*)"', block)
        if not source_match:
            source_match = re.search(r'class="account"[^>]*>(.*?)</', block, re.DOTALL)
        if source_match:
            article["source"] = re.sub(r'<[^>]+>', '', source_match.group(1) if source_match.lastindex == 1 else source_match.group(0)).strip()
        else:
            article["source"] = ""
        
        if article.get("title"):
            articles.append(article)
    
    return articles


def update_fulltext(index):
    """更新知识库全文.md"""
    lines = ["# 晟贤堂风水研究院 · 知识库全文索引\n"]
    lines.append(f"> 📚 共 {len(index)} 篇 | 自动更新于 {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
    lines.append("---\n")
    
    for title, info in sorted(index.items()):
        lines.append(f"## {title}\n")
        if info.get("desc"):
            lines.append(f"{info['desc']}\n")
        lines.append(f"📅 {info.get('date', '未知')}\n")
        if info.get("link"):
            lines.append(f"🔗 {info['link']}\n")
        elif info.get("sogou_link"):
            lines.append(f"🔗 {info['sogou_link']}\n")
        lines.append("---\n")
    
    with open(FULLTEXT_FILE, "w", encoding="utf-8") as f:
        f.writelines(lines)
    
    print(f"  📝 知识库全文已更新 ({len(index)}篇)")


def write_daily_report(new_articles, index, page):
    """写入日报文件"""
    today = datetime.now().strftime("%Y-%m-%d")
    report_file = os.path.join(KB_DIR, f"日报_{today}.md")
    
    lines = [
        f"# 晟贤堂风水研究院 · 文章收集日报\n",
        f"> 📅 {today} 自动采集\n",
        f"> 📡 数据源：搜狗微信搜索 (关键词: {QUERY})\n",
        f"> 📚 累计已收录：{len(index)}篇\n",
        "\n---\n",
    ]
    
    if new_articles:
        lines.append(f"\n## 今日新增（{len(new_articles)}篇）\n")
        for i, article in enumerate(new_articles, 1):
            lines.append(f"### {i}. {article.get('title', '未知')}\n")
            if article.get("desc"):
                lines.append(f"> {article['desc']}\n")
            lines.append(f"📅 {article.get('date', '未知')}\n")
            link = article.get("link") or article.get("sogou_link", "")
            if link:
                lines.append(f"🔗 [在搜狗查看]({link})\n")
            lines.append("\n")
    else:
        lines.append("\n## 今日新增（0篇）\n")
        lines.append("今日无新增文章。\n")
    
    # 显示前20篇完整列表
    lines.append("\n## 完整文章列表（前20篇）\n")
    for i, title in enumerate(sorted(index.keys(), key=lambda k: index[k].get("date", ""), reverse=True)[:20], 1):
        date_str = index[title].get("date", "")
        lines.append(f"{i}. **{title}** — {date_str}\n")
    
    with open(report_file, "w", encoding="utf-8") as f:
        f.writelines(lines)
    
    print(f"  📄 日报已保存: {report_file}")


def main():
    print(f"🔍 晟贤堂风水文章收集 — {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"📡 搜索关键词: {QUERY}")
    
    index = load_index()
    print(f"📚 已有文章: {len(index)}篇")
    
    all_new = []
    
    for page in range(1, MAX_PAGES + 1):
        print(f"\n📄 搜索第{page}页...")
        html = search_sogou(page)
        if not html:
            print(f"  ⚠️ 第{page}页获取失败")
            break
        
        articles = parse_articles(html)
        print(f"  解析到 {len(articles)} 篇文章")
        
        for article in articles:
            title = article.get("title", "")
            if not title:
                continue
            
            # 检查是否已存在（用title做key）
            if title in index:
                continue
            
            # 过滤非晟贤堂文章（优先source名称，备用标题关键词）
            source = article.get("source", "")
            if source and "晟贤堂" not in source and "风水研究院" not in source:
                print(f"  ⏭️ 跳过非目标公众号: {source} — {title[:30]}")
                continue
            
            # 无source时用标题关键词二次过滤
            if not source or "晟贤堂" not in source:
                fengshui_keywords = ["风水", "寻龙", "点穴", "阳宅", "阴宅", "形家", "八卦", 
                                    "罗盘", "龙脉", "峦头", "理气", "砂水", "纳气", 
                                    "文昌", "财位", "煞", "吉凶", "化煞", "丁财", 
                                    "格局", "朝向", "旺", "葬", "坟", "祖山", "宅"]
                if not any(kw in title for kw in fengshui_keywords):
                    print(f"  ⏭️ 跳过似非风水文章: {title[:40]}...")
                    continue
            
            # 新文章
            index[title] = {
                "title": title,
                "desc": article.get("desc", ""),
                "date": article.get("date", ""),
                "link": article.get("link", ""),
                "source": source or "晟贤堂风水研究院",
            }
            all_new.append(article)
            print(f"  🆕 新增: {title[:40]}...")
        
        if page < MAX_PAGES:
            print(f"  ⏳ 等待{DELAY}秒避反爬...")
            time.sleep(DELAY)
    
    # 保存索引
    save_index(index)
    print(f"\n💾 文章索引已更新: {len(index)}篇")
    
    # 更新知识库全文
    update_fulltext(index)
    
    # 写入日报
    write_daily_report(all_new, index, MAX_PAGES)
    
    # 清理临时文件
    for page in range(1, MAX_PAGES + 1):
        tmp = f"/tmp/sogou_fengshui_p{page}.html"
        if os.path.exists(tmp):
            os.remove(tmp)
    
    print(f"\n✅ 采集完成! 今日新增: {len(all_new)}篇, 总计: {len(index)}篇")
    
    if all_new:
        print(f"\n📋 新增文章列表:")
        for a in all_new:
            print(f"  - {a.get('title', '')}")


if __name__ == "__main__":
    main()
