#!/usr/bin/env python3
"""
小红书+知乎内容采集 — Cron 11:00
通过Windows Edge已登录会话采集酸菜相关内容
依赖: Edge调试端口(9222)→TCP代理(19222), websocket-client
"""
import json, websocket, time, os, re
from datetime import datetime
import subprocess

KB_DIR = "E:/课程/知识库/04_自动抓取/小红书知乎"
today = datetime.now().strftime("%Y-%m-%d")
os.makedirs(KB_DIR, exist_ok=True)

# ── 连接Edge ──
def get_edge_ws():
    """获取已登录标签页的WebSocket连接"""
    WIN_IP = open("/etc/resolv.conf").read().split("nameserver ")[1].split("\n")[0]
    tabs = json.loads(subprocess.run(
        ["curl", "-s", "--max-time", "5", f"http://{WIN_IP}:19222/json/list"],
        capture_output=True, text=True, timeout=10).stdout)
    
    # 优先找已登录的标签
    for t in tabs:
        url = t.get("url", "")
        if "xiaohongshu" in url and "search_result" in url:
            return t["webSocketDebuggerUrl"].replace("172.31.16.1", WIN_IP), "xhs"
        if "zhihu" in url and ("search" in url or "www.zhihu.com" == url.split("?")[0]):
            return t["webSocketDebuggerUrl"].replace("172.31.16.1", WIN_IP), "zhihu"
    
    # 没有找到，用第一个标签
    if tabs:
        return tabs[0]["webSocketDebuggerUrl"].replace("172.31.16.1", WIN_IP), "first"
    return None, None

def edge_eval(ws_url, js_expr):
    """在Edge标签中执行JS并返回结果"""
    ws = websocket.create_connection(ws_url, timeout=15)
    ws.send(json.dumps({"id":1,"method":"Page.bringToFront"})); ws.recv()
    ws.send(json.dumps({"id":2,"method":"Runtime.evaluate","params":{
        "expression": js_expr, "awaitPromise": True}}))
    resp = json.loads(ws.recv())
    ws.close()
    return resp.get("result",{}).get("result",{}).get("value","")

def edge_navigate(ws_url, url):
    """导航到新页面"""
    ws = websocket.create_connection(ws_url, timeout=15)
    ws.send(json.dumps({"id":1,"method":"Page.bringToFront"})); ws.recv()
    ws.send(json.dumps({"id":2,"method":"Page.navigate","params":{"url": url}}))
    resp = json.loads(ws.recv())
    ws.close()
    return resp.get("result",{}).get("errorText","")

# ── 采集 ──
def collect_zhihu(ws_url):
    """通过知乎内部API采集（比HTML解析更稳定）"""
    print("  📘 知乎采集...")
    
    expr = '''
    (async () => {
        const r = await fetch('https://www.zhihu.com/api/v4/search_v3?t=general&q=%E9%85%B8%E8%8F%9C&correction=1&offset=0&limit=10');
        const d = await r.json();
        return JSON.stringify(d.data?.map(item => ({
            title: (item.object?.title || item.highlight?.title || '').replace(/<[^>]+>/g,''),
            excerpt: (item.object?.excerpt || '').replace(/<[^>]+>/g,'').substring(0,120),
            answer_count: item.object?.answer_count || 0
        })) || []);
    })()
    '''
    raw = edge_eval(ws_url, expr)
    try:
        items = json.loads(raw) if raw.startswith("[") else []
        print(f"    {len(items)}条")
        return items
    except:
        print(f"    解析失败: {raw[:100]}")
        return []

def collect_xiaohongshu(ws_url):
    print("  📕 小红书采集...")
    err = edge_navigate(ws_url, "https://www.xiaohongshu.com/search_result?keyword=酸菜美食&source=web_search_result_notes")
    if err: print(f"  导航失败: {err}"); return []
    time.sleep(5)
    
    js = '''
    (() => {
        const items = document.querySelectorAll('[class*=note], .feeds-page > div > section');
        if (items.length === 0) {
            // 备用：取所有可见文本块
            const text = document.body.innerText;
            const lines = text.split('\\n').filter(l => l.length > 10 && l.length < 80);
            return JSON.stringify(lines.slice(0,20));
        }
        return Array.from(items).slice(0,15).map(el => el.innerText?.substring(0,100)).filter(Boolean).join('\\n---\\n');
    })()
    '''
    raw = edge_eval(ws_url, js)
    if raw.startswith("[") or raw.startswith('"'):
        try: return json.loads(raw)
        except: return [raw[:1000]]
    return raw.split("\n---\n") if "---" in raw else [raw[:1000]]

# ── 主流程 ──
print(f"📱 小红书+知乎采集 | {today}")

ws_url, source = get_edge_ws()
if not ws_url:
    print("❌ 无法连接Edge，请确保:")
    print("   1. msedge.exe --remote-debugging-port=9222 已启动")
    print("   2. TCP代理运行中")
    exit(1)

print(f"  Edge标签: {source}")

# 采集知乎
zhihu_items = []
try:
    zhihu_items = collect_zhihu(ws_url)
    print(f"  知乎: {len(zhihu_items)}条")
except Exception as e:
    print(f"  知乎失败: {e}")

# 重新获取ws（标签可能变了）
time.sleep(2)
ws_url2, _ = get_edge_ws()
ws_url2 = ws_url2 or ws_url

# 采集小红书
xhs_items = []
try:
    xhs_items = collect_xiaohongshu(ws_url2)
    print(f"  小红书: {len(xhs_items) if isinstance(xhs_items, list) else '文本'}条")
except Exception as e:
    print(f"  小红书失败: {e}")

# 生成日报
md = f"# 小红书+知乎日报 · {today}\n\n"
md += f"> 采集时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n---\n\n"

if zhihu_items:
    md += "## 📘 知乎酸菜问答\n\n"
    for item in zhihu_items:
        md += f"- **{item.get('title','')}**\n"
        if item.get('excerpt'): md += f"  > {item['excerpt'][:100]}\n"
        if item.get('stats'): md += f"  {item['stats']}\n"
        md += "\n"
else:
    md += "## 📘 知乎\n\n> 本次未采集到内容\n\n"

if xhs_items:
    md += "## 📕 小红书酸菜笔记\n\n"
    if isinstance(xhs_items, list):
        for item in xhs_items[:15]:
            item_text = item[:80] if isinstance(item, str) else str(item)[:80]
            md += f"- {item_text}\n"
    else:
        md += f"{xhs_items[:1000]}\n"

md += "\n---\n*自动生成于 " + datetime.now().strftime('%Y-%m-%d %H:%M') + "*"

fp = f"{KB_DIR}/社交采集日报_{today}.md"
with open(fp, "w") as f: f.write(md)

print(f"\n✅ 已保存: {fp}")
print(f"   📘 知乎: {len(zhihu_items)}条")
print(f"   📕 小红书: {len(xhs_items) if isinstance(xhs_items, list) else '文本'}条")
print(f"===OUTPUT==={fp}")

# 微信推送
subprocess.run(["python3","C:/Users/P15/AppData/Local/hermes/scripts/sauerkraut-wechat-push.py",
    "--subject",f"📱 社交采集 · {today}",
    f"知乎{len(zhihu_items)}条+小红书{len(xhs_items) if isinstance(xhs_items, list) else '多条'}条"],
    timeout=120, capture_output=True)
