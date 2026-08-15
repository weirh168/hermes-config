#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
competitor_monitor.py — 竞品内容监测
监测平台：头条/知乎/公众号 竞品账号最新内容
用法: python competitor_monitor.py
输出: 简报文本（cron定时投递）
"""
import json
import re
import subprocess
import time
from datetime import datetime
from pathlib import Path

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0"
OUT = Path(r"E:/课程/福运堂知识库/02_竞品监测")
OUT.mkdir(parents=True, exist_ok=True)

# 竞品监测清单（按业务分组）
COMPETITORS = {
    "命理风水": [
        "命理 八字 公众号 2026",
        "风水 运势 今日头条 2026",
        "易经 国学 知乎 2026",
    ],
    "知识付费": [
        "知识付费 课程 小程序 2026",
        "付费社群 变现 2026",
    ],
    "施工行业": [
        "建筑施工 小程序 工具 2026",
        "施工方案 生成 AI 2026",
    ],
    "心理学": [
        "心理学 人生 头条 2026",
        "情感 心理 公众号 2026",
    ],
}

HISTORY = OUT / "history.json"


def firecrawl_search(query, n=5):
    """Firecrawl搜索"""
    import requests
    url = "https://api.firecrawl.dev/v1/search"
    payload = {"query": query, "limit": n}
    try:
        r = requests.post(url, json=payload, headers={"Content-Type": "application/json"}, timeout=30)
        if r.status_code == 200:
            data = r.json()
            return [
                {"title": item.get("title", ""), "url": item.get("url", ""),
                 "desc": item.get("description", "")[:120]}
                for item in data.get("data", [])
            ]
    except Exception as e:
        print(f"  Firecrawl错误: {e}")
    return []


def load_history():
    if HISTORY.exists():
        try:
            return json.loads(HISTORY.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def save_history(hist):
    HISTORY.write_text(json.dumps(hist, ensure_ascii=False, indent=2), encoding="utf-8")


def main():
    hist = load_history()
    today = datetime.now().strftime("%Y-%m-%d")
    report = []
    total_new = 0

    for group, queries in COMPETITORS.items():
        report.append(f"\n## 📊 {group} 竞品监测")
        for q in queries:
            results = firecrawl_search(q, 3)
            new_items = []
            for item in results:
                url = item["url"]
                key = f"{group}:{url}"
                if key not in hist or hist[key] != today:
                    new_items.append(item)
                    hist[key] = today
            if new_items:
                report.append(f"\n**关键词: {q}**")
                for it in new_items[:3]:
                    report.append(f"- 🔗 {it['title']}\n  {it['url']}")
                    if it.get('desc'):
                        report.append(f"  {it['desc']}")
                total_new += len(new_items)
            time.sleep(0.8)

    save_history(hist)

    header = f"📡 竞品监测日报 {today}"
    if total_new == 0:
        body = f"{header}\n\n今日无新竞品内容变化（已监测 {len(COMPETITORS)} 个领域）"
    else:
        body = f"{header}\n\n发现 {total_new} 条新竞品内容：" + "\n".join(report)

    print(body)
    # 同时存文件
    (OUT / f"monitor_{today}.md").write_text(body, encoding="utf-8")


if __name__ == '__main__':
    main()
