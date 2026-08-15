#!/usr/bin/env python3
"""
头条/综合采集 — Cron 11:30
通过Windows Edge + 百度搜索采集头条及食品行业文章
"""
import json, websocket, time, os, re, subprocess
from datetime import datetime

KB_DIR = "E:/课程/知识库/04_自动抓取/头条"
today = datetime.now().strftime("%Y-%m-%d")
os.makedirs(KB_DIR, exist_ok=True)

def get_ws():
    WIN_IP = open("/etc/resolv.conf").read().split("nameserver ")[1].split("\n")[0]
    tabs = json.loads(subprocess.run(
        ["curl","-s","--max-time","5",f"http://{WIN_IP}:19222/json/list"],
        capture_output=True,text=True,timeout=10).stdout)
    if tabs:
        return tabs[0]["webSocketDebuggerUrl"].replace("172.31.16.1", WIN_IP)
    return None

def edge_do(ws_url, action, params=None):
    """执行Edge CDP操作，返回结果"""
    ws = websocket.create_connection(ws_url, timeout=20)
    ws.send(json.dumps({"id":1,"method":"Page.bringToFront"})); ws.recv()
    
    if action == "nav":
        ws.send(json.dumps({"id":2,"method":"Page.navigate","params":{"url":params}}))
        ws.recv()
        ws.close()
        return True
    elif action == "eval":
        ws.send(json.dumps({"id":2,"method":"Runtime.evaluate","params":{"expression":params,"awaitPromise":True}}))
        time.sleep(1)
        resp = json.loads(ws.recv())
        ws.close()
        return resp.get("result",{}).get("result",{}).get("value","")
    elif action == "text":
        ws.send(json.dumps({"id":2,"method":"Runtime.evaluate","params":{"expression":"document.body.innerText"}}))
        resp = json.loads(ws.recv())
        ws.close()
        return resp.get("result",{}).get("result",{}).get("value","")
    ws.close()
    return None

print("📰 综合采集 | " + today)
ws_url = get_ws()
if not ws_url: print("❌ Edge未连接"); exit(1)

# 搜索: 头条 + 酸菜
print("  搜索头条酸菜...")
edge_do(ws_url, "nav", "https://www.baidu.com/s?wd=头条+酸菜+美食")
time.sleep(5)
text1 = edge_do(ws_url, "text", None)

# 过滤出相关内容段落
lines = text1.split("\n") if text1 else []
articles1 = [l.strip() for l in lines if len(l.strip()) > 20 and 
             any(k in l for k in ["酸菜","美食","食品","餐饮"]) and 
             not any(k in l for k in ["热搜","百度","登录","设置"])]
articles1 = articles1[:8]

print(f"  {len(articles1)}条")

# 搜索: 食品行业趋势
print("  搜索行业趋势...")
edge_do(ws_url, "nav", "https://www.baidu.com/s?wd=食品行业+市场+趋势+2026")
time.sleep(5)
text2 = edge_do(ws_url, "text", None)
lines2 = text2.split("\n") if text2 else []
articles2 = [l.strip() for l in lines2 if len(l.strip()) > 25 and 
             any(k in l for k in ["食品","市场","增长","行业","消费","品牌"]) and 
             not any(k in l for k in ["热搜","百度","登录"])]
articles2 = articles2[:8]

print(f"  {len(articles2)}条")

# 生成日报
md = "# 头条/综合日报 · " + today + "\n\n"
md += "> 采集时间：" + datetime.now().strftime('%Y-%m-%d %H:%M') + "\n\n---\n\n"

if articles1:
    md += "## 📰 头条酸菜相关\n\n"
    for a in articles1: md += "- " + a[:120] + "\n"
    md += "\n"

if articles2:
    md += "## 📈 食品行业趋势\n\n"
    for a in articles2: md += "- " + a[:120] + "\n"
    md += "\n"

if not articles1 and not articles2:
    md += "> 本次未采集到内容\n\n"

md += "---\n*自动生成于 " + datetime.now().strftime('%Y-%m-%d %H:%M') + "*"

fp = KB_DIR + "/头条日报_" + today + ".md"
with open(fp, "w") as f: f.write(md)

total = len(articles1) + len(articles2)
print("\n✅ 已保存: " + fp)
print("📰 总计: "+str(total)+"条")
print("===OUTPUT===" + fp)

subprocess.run(["python3","C:/Users/P15/AppData/Local/hermes/scripts/sauerkraut-wechat-push.py",
    "--subject","📰 综合采集 · " + today,
    "头条/食品 "+str(total)+"条"],
    timeout=120, capture_output=True)
