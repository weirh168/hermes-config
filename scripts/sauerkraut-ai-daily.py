#!/usr/bin/env python3
"""
酸菜AI知识库日报 — Cron 17:00
汇总当日知识库变化，提炼精华
"""
import os, re, glob
from datetime import datetime

KB_DIR = "E:/课程/知识库"
DAILY_DIR = "E:/课程/每日内容"
today = datetime.now().strftime("%Y-%m-%d")
now = datetime.now().strftime("%Y-%m-%d %H:%M")

output_path = f"E:/课程/AI知识库/日报_{today}.md"
os.makedirs("E:/课程/AI知识库", exist_ok=True)

# ── 收集今日新增/修改文件 ──
today_files = []
for root, dirs, files in os.walk(KB_DIR):
    for f in files:
        if not f.endswith('.md'):
            continue
        fp = os.path.join(root, f)
        mtime = datetime.fromtimestamp(os.path.getmtime(fp))
        if mtime.strftime("%Y-%m-%d") == today:
            rel = os.path.relpath(fp, KB_DIR)
            size = os.path.getsize(fp)
            today_files.append((rel, size, mtime))

# 按修改时间排序
today_files.sort(key=lambda x: x[1], reverse=True)

# ── 从每日内容目录收集今日生成内容 ──
daily_dir = f"{DAILY_DIR}/{today}"
daily_files = []
if os.path.isdir(daily_dir):
    for f in os.listdir(daily_dir):
        if f.endswith('.md'):
            fp = os.path.join(daily_dir, f)
            daily_files.append((f, os.path.getsize(fp)))

# ── 统计 ──
total_kb_size = sum(s for _, s, _ in today_files)
total_daily_size = sum(s for _, s in daily_files)

# ── 生成日报 ──
md = f"# AI知识库日报 · {today}\n\n"
md += f"> 生成时间：{now}\n\n---\n\n"

md += "## 📊 本日统计\n\n"
md += f"| 指标 | 数值 |\n|------|:----:|\n"
md += f"| 知识库新增/更新 | {len(today_files)} 个文件 |\n"
md += f"| 知识库新增数据 | {total_kb_size:,} 字节 |\n"
md += f"| 每日内容生成 | {len(daily_files)} 个文件 |\n"
md += f"| 每日内容数据量 | {total_daily_size:,} 字节 |\n\n"

md += "---\n\n"

# 知识库变化
if today_files:
    md += "## 📝 知识库今日变化\n\n"
    md += "| 文件 | 大小 | 最后修改 |\n|------|:----:|:--------:|\n"
    for rel, size, mtime in today_files[:20]:
        md += f"| {rel} | {size:,}B | {mtime.strftime('%H:%M')} |\n"
    if len(today_files) > 20:
        md += f"| ... 还有 {len(today_files)-20} 个文件 | | |\n"
    md += "\n"

# 每日内容
if daily_files:
    md += "## 🎯 今日生成内容\n\n"
    md += "| 文件名 | 大小 |\n|--------|:----:|\n"
    for fname, size in sorted(daily_files):
        md += f"| [{fname}]({daily_dir}/{fname}) | {size:,}B |\n"
    md += "\n"

# 竞品更新提醒
if any("竞品" in rel for rel, _, _ in today_files):
    md += "## 🔍 竞品数据已更新\n\n"
    md += "今日有新的竞品分析数据入库，建议关注。\n\n"

md += "---\n*自动生成于 " + now + "*"

with open(output_path, "w", encoding="utf-8") as f:
    f.write(md)

print(f"✅ AI知识库日报已生成: {output_path}")
print(f"   知识库: {len(today_files)}个文件, {total_kb_size:,}B")
print(f"   每日内容: {len(daily_files)}个文件, {total_daily_size:,}B")
print(f"===OUTPUT==={output_path}")

# 微信推送
import subprocess as _sp
_sp.run(["python3", "C:/Users/P15/AppData/Local/hermes/scripts/sauerkraut-wechat-push.py",
         "--subject", f"🤖 AI知识库日报 · {today}",
         f"知识库: {len(today_files)}个文件, {total_kb_size:,}B\n每日内容: {len(daily_files)}个文件, {total_daily_size:,}B"],
        timeout=120, capture_output=True)
