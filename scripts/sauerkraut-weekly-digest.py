#!/usr/bin/env python3
"""
酸菜知识库周报提炼 — Cron 每周一 07:30
汇总当周所有积累，提炼精华，更新知识库索引
"""
import os, re, glob
from datetime import datetime, timedelta
from collections import Counter

kb_dir = "E:/课程/知识库"
today = datetime.now().strftime("%Y-%m-%d")
# 上周一到今天
monday = (datetime.now() - timedelta(days=datetime.now().weekday()))
last_week = monday.strftime("%Y-%m-%d")

print(f"📊 周报提炼: {last_week} ~ {today}")

# ── 收集本周文件 ──
all_files = []
for root, dirs, files in os.walk(kb_dir):
    for f in files:
        if f.endswith('.md') and '模板' not in f:
            filepath = os.path.join(root, f)
            mtime = datetime.fromtimestamp(os.path.getmtime(filepath))
            if mtime >= monday:
                all_files.append(filepath)

print(f"  本周新增/更新: {len(all_files)}个文件")

# ── 关键词统计 ──
keyword_counter = Counter()
total_chars = 0
sections = {
    "竞品动态": [],
    "视频灵感": [],
    "行业资讯": [],
    "热搜热点": [],
    "其他资料": [],
}

for fp in all_files:
    try:
        with open(fp, 'r', encoding='utf-8') as f:
            content = f.read()
        total_chars += len(content)
        
        # 文件名分类
        fname = os.path.basename(fp)
        rel = os.path.relpath(fp, kb_dir)
        
        if '竞品' in fname or '电商' in rel or '06_' in rel:
            sections["竞品动态"].append(rel)
        elif '视频' in fname or '灵感' in fname or '07_' in rel:
            sections["视频灵感"].append(rel)
        elif '热搜' in fname or '热点' in fname:
            sections["热搜热点"].append(rel)
        elif '网络' in fname or '食品' in fname or '行业' in fname or '04_' in rel:
            sections["行业资讯"].append(rel)
        else:
            sections["其他资料"].append(rel)
        
        # 提取 H2/H3 标题作为关键词
        headers = re.findall(r'^#{2,3}\s+(.+)$', content, re.MULTILINE)
        for h in headers:
            # 分词（简单按长度分词）
            words = re.findall(r'[\u4e00-\u9fff]{2,6}', h)
            for w in words:
                if w not in ['每日内容', '知识库', '自动生成', '本日', '今日', '一', '二', '三']:
                    keyword_counter[w] += 1
    except:
        pass

# ── 生成周报 ──
md = f"""# 酸菜知识库周报 · {last_week} ~ {today}

> 📊 本周共积累 {len(all_files)} 个文件，约 {total_chars:,} 字

---

## 📈 本周关键词
"""

# Top 20 keywords
top_keywords = keyword_counter.most_common(20)
for kw, count in top_keywords:
    md += f"- **{kw}** ×{count}  "

md += "\n\n---\n\n## 📂 本周内容分布\n\n"

for section, files in sections.items():
    if files:
        md += f"### {section}（{len(files)}个）\n\n"
        for f in files[:15]:
            md += f"- {f}\n"
        if len(files) > 15:
            md += f"- ... 还有 {len(files)-15} 个\n"
        md += "\n"

# ── 竞品动态精华 ──
md += """---
## 🔍 竞品动态精华

> 本周竞品关键动向

"""
try:
    jp_files = glob.glob(f"{kb_dir}/06_电商竞品/酸菜竞品_*.md")
    if jp_files:
        latest_jp = max(jp_files, key=os.path.getmtime)
        with open(latest_jp, 'r', encoding='utf-8') as f:
            content = f.read()
        # 提取排名表
        table = re.findall(r'\| 排名.*?(?=\n\n)', content, re.DOTALL)
        if table:
            md += table[0] + "\n\n"
except:
    pass

# ── 热搜趋势 ──
md += """---
## 🔥 本周热搜趋势

"""
try:
    hot_files = sorted(glob.glob(f"{kb_dir}/04_自动抓取/热搜_*.md"), 
                       key=os.path.getmtime, reverse=True)[:7]
    if hot_files:
        md += "| 日期 | 食品相关热搜条数 |\n|------|:---:|\n"
        for hf in hot_files:
            date = re.search(r'(\d{4}-\d{2}-\d{2})', hf).group(1)
            with open(hf, 'r', encoding='utf-8') as f:
                count = len(re.findall(r'^\| \d+ \|', f.read(), re.MULTILINE))
            md += f"| {date} | {count} |\n"
except:
    md += "本周暂无热搜数据\n"

# ── 下周关注 ──
md += f"""
---
## 📌 下周关注

1. ✅ 继续监控竞品动态（六必居/吉香居/榆园）
2. ✅ 每日七平台内容生成（抖音/快手/视频号/小红书/公众号/头条/知乎）
3. ✅ 知识库每周自动积累
4. ⚠️ 关注食品行业新政策/标准变化

---
*自动生成于 {datetime.now().strftime('%Y-%m-%d %H:%M')}*
"""

# 保存
output_path = f"{kb_dir}/04_自动抓取/周报_{today}.md"
with open(output_path, 'w', encoding='utf-8') as f:
    f.write(md)

# 同时保存到每日内容
daily_dir = f"E:/课程/每日内容/{today}"
os.makedirs(daily_dir, exist_ok=True)
with open(f"{daily_dir}/酸菜_知识库周报_{today}.md", 'w', encoding='utf-8') as f:
    f.write(md)

print(f"✅ 周报已保存")
print(f"   知识库: {output_path}")
print(f"   每日内容: {daily_dir}/酸菜_知识库周报_{today}.md")
print(f"===OUTPUT==={output_path}")

# 微信推送（推送失败不影响周报本身，超时放宽到 120s：hermes send 内部可能有 35s 级重试）
import subprocess as _sp
try:
    _r = _sp.run(["python3", "C:/Users/P15/AppData/Local/hermes/scripts/sauerkraut-wechat-push.py",
                  "--subject", f"📊 酸菜知识库周报 · {today}",
                  f"本周积累: {len(all_files)}个文件, 约{total_chars:,}字"],
                 timeout=120, capture_output=True)
    print(f"📤 微信推送退出码: {_r.returncode}")
    if _r.stdout:
        print(_r.stdout.decode("utf-8", "ignore")[-800:])
    if _r.stderr:
        print("stderr:", _r.stderr.decode("utf-8", "ignore")[-400:])
except subprocess.TimeoutExpired:
    print("⚠️ 微信推送超时（可能微信会话过期），周报文件已正常生成")
except Exception as _e:
    print(f"⚠️ 微信推送异常（不影响周报）: {_e}")
