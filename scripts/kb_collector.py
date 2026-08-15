#!/usr/bin/env python3
"""
每日知识采集聚合脚本 v3 — 采集具体内容
整合：Firecrawl搜索+全文 + 天涯神贴(GitHub API) + B站内容
"""
import os, json, subprocess, sys, re, time, urllib.request
from datetime import datetime

today = datetime.now().strftime("%Y-%m-%d")
KB = "E:/课程/知识库/04_自动抓取"
LOG = f"/tmp/kb_collect_{today}.log"

def log(msg):
    t = datetime.now().strftime("%H:%M:%S")
    print(f"[{t}] {msg}")
    with open(LOG, "a") as f:
        f.write(f"[{t}] {msg}\n")

def run(cmd, timeout=30):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.stdout
    except subprocess.TimeoutExpired:
        return "TIMEOUT"
    except Exception as e:
        return f"ERROR: {e}"

def safe_filename(s):
    s = re.sub(r'[\\/:*?"<>|]', '_', s)[:60]
    return s

def scrape_full(url):
    out = run(["firecrawl-cli", "scrape", url], timeout=25)
    if not out or out.startswith("ERROR") or out == "TIMEOUT":
        return None, None
    lines = out.split("\n")
    title = ""
    for l in lines:
        if l.startswith("# ") and not title:
            title = l.replace("# ", "").strip()
            break
    if not title:
        title = url.split("/")[-1][:40]
    return title, out

# ====== 阶段1: Firecrawl搜索+抓取全文 ======
log("=" * 50)
log("阶段1: Firecrawl 搜索 + 抓取全文")
log("=" * 50)

topics = [
    "国学 风水 知识", "八字 命理 入门", "阳宅 风水 布局", "2026 流年 运势",
    "形势派 风水", "形家 风水 峦头", "八宅 风水", "玄空 飞星",
    "龙脉 风水 寻龙", "阳宅 三要 门主灶", "阴宅 风水 点穴", "九宫 飞星 2026",
    "面相 手相  astrology", "易经 八卦 六爻",
]
saved = []

for topic in topics:
    log(f"\n搜索: {topic}")
    out = run(["firecrawl-cli", "search", topic], timeout=20)
    urls = []
    cur_title = ""
    for l in out.strip().split("\n"):
        l = l.strip()
        if l and not l.startswith("http"):
            cur_title = l
        elif l.startswith("http"):
            urls.append((cur_title, l))
            cur_title = ""
    log(f"  结果 {len(urls)} 条，抓取前3篇全文...")
    for idx, (title, url) in enumerate(urls[:3]):
        log(f"  抓取 [{idx+1}/3]: {url[:50]}...")
        scraped_title, content = scrape_full(url)
        if content:
            fn = safe_filename(scraped_title or title or url)
            fp = f"{KB}/{today}_fc_{fn}.md"
            with open(fp, "w", encoding="utf-8") as f:
                f.write(f"# {scraped_title or title}\n\n来源: {url}\n采集: {today}\n\n")
                f.write(content[:6000])
            log(f"    ✅ 已保存 ({len(content)}字)")
            saved.append(fp)
        else:
            log(f"    ❌ 抓取失败")
        time.sleep(1)

# ====== 阶段2: 天涯神贴(GitHub API) ======
log("\n" + "=" * 50)
log("阶段2: 天涯神贴(GitHub API)")
log("=" * 50)

GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")
if not GITHUB_TOKEN:
    # 从Agent-Reach配置读
    import yaml
    cfg_path = os.path.expanduser("~/.agent-reach/config.yaml")
    if os.path.exists(cfg_path):
        with open(cfg_path) as f:
            cfg = yaml.safe_load(f) or {}
        GITHUB_TOKEN = cfg.get("github_token", "")

if GITHUB_TOKEN:
    repo_url = "https://api.github.com/repos/ixinzhi/tianya/contents"
    req = urllib.request.Request(repo_url)
    req.add_header("Authorization", f"Bearer {GITHUB_TOKEN}")
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            repo_files = json.loads(resp.read())
        keywords = ['风水','周易','玄学','命理','相术','面相','手相','八字','五术','山医','开光','灵宠','神秘']
        targets = []
        for item in repo_files:
            name = item['name']
            for k in keywords:
                if k in name:
                    targets.append((name, item['sha'], item['size']))
                    break
        log(f"  发现 {len(targets)} 个相关文件")
        for name, sha, size in targets:
            outpath = f"{KB}/{today}_tianya_{name}"
            if os.path.exists(outpath) and os.path.getsize(outpath) > 100000:
                log(f"  已存在: {name[:45]}")
                saved.append(outpath)
                continue
            blob_url = f"https://api.github.com/repos/ixinzhi/tianya/git/blobs/{sha}"
            log(f"  下载: {name[:45]} ({size//1024}KB)...", end="")
            try:
                req2 = urllib.request.Request(blob_url)
                req2.add_header("Authorization", f"Bearer {GITHUB_TOKEN}")
                req2.add_header("Accept", "application/vnd.github.v3.raw")
                with urllib.request.urlopen(req2, timeout=300) as resp2:
                    raw_data = resp2.read()
                    with open(outpath, 'wb') as f:
                        f.write(raw_data)
                got = os.path.getsize(outpath)
                log(f" ✅ ({got//1024}KB)")
                saved.append(outpath)
            except Exception as e:
                log(f" ❌ {e}")
            time.sleep(2)
    except Exception as e:
        log(f"  ❌ 获取文件列表失败: {e}")
else:
    log("  ⚠️ 无GitHub Token，跳过天涯采集")

# ====== 阶段3: 百度百科风水词条 ======
log("\n" + "=" * 50)
log("阶段3: 百度百科风水词条")
log("=" * 50)

baike_terms = [
    "风水/4482696", "形势派/10703311", "八宅/10859435", "玄空飞星/3474540",
    "阳宅三要/10801471", "九宫飞星/10722377", "龙脉/3398724", "阴宅/10835000",
    "峦头/11003346", "理气/11022303", "罗盘/10850021", "二十四山/10732235",
]
for term in baike_terms:
    url = f"https://baike.baidu.com/item/{term}"
    outpath = f"{KB}/{today}_baike_{term.split('/')[0]}.md"
    if os.path.exists(outpath) and os.path.getsize(outpath) > 5000:
        log(f"  已存在: {term.split('/')[0]}")
        saved.append(outpath)
        continue
    log(f"  抓取: {term.split('/')[0]}...")
    title, content = scrape_full(url)
    if content:
        with open(outpath, "w", encoding="utf-8") as f:
            f.write(f"# {title or term.split('/')[0]}\n\n来源: {url}\n采集: {today}\n\n")
            f.write(content[:5000])
        log(f"    ✅ ({len(content)}字)")
        saved.append(outpath)
    else:
        log(f"    ❌ 跳过")
    time.sleep(1)

# ====== 阶段4: B站内容采集 ======
log("\n" + "=" * 50)
log("阶段4: B站内容采集")
log("=" * 50)

b_topics = ["风水", "国学", "八字命理", "阳宅"]
for t in b_topics:
    log(f"\nB站搜索: {t}")
    code = fr"""
import asyncio, json
from bilibili_api import search
async def main():
    r = await search.search('{t}')
    for i in r.get('result',[])[:10]:
        print(json.dumps({{
            'title': i.get('title',''),
            'author': i.get('author',''),
            'desc': i.get('description',''),
            'url': i.get('arcurl',''),
            'play': i.get('play',''),
            'danmaku': i.get('video_review','')
        }}, ensure_ascii=False))
asyncio.run(main())
"""
    out = run(["python3", "-c", code], timeout=15)
    results = []
    for line in out.strip().split("\n"):
        line = line.strip()
        if line.startswith("{"):
            try: results.append(json.loads(line))
            except: pass
    if results:
        fp = f"{KB}/{today}_bilibili_{t}.md"
        with open(fp, "w", encoding="utf-8") as f:
            f.write(f"# B站搜索: {t}\n\n采集: {today}\n\n")
            for r in results:
                desc = re.sub(r'<[^>]+>', '', r.get('desc', ''))
                f.write(f"## [{r.get('title','?')}]({r.get('url','')})\n\n")
                f.write(f"作者: {r.get('author','')} | 播放: {r.get('play','')} | 弹幕: {r.get('danmaku','')}\n\n")
                f.write(f"简介: {desc[:300]}\n\n---\n\n")
        log(f"    ✅ 已保存 ({len(results)}条)")
        saved.append(fp)

# ====== 汇总 ======
log("\n" + "=" * 50)
log(f"采集完成: {today}")
for f in saved:
    size = os.path.getsize(f)
    log(f"  📄 {os.path.basename(f)[:55]} ({size//1024}KB)")
total_mb = sum(os.path.getsize(f) for f in saved) // 1024 // 1024
log(f"总计: {len(saved)} 篇, {total_mb}MB")
log(f"位置: {KB}")
log("=" * 50)
