#!/usr/bin/env python3
"""AI营销知识采集 v5 — 知乎搜索→Edge正文（过滤导航）"""
import json, websocket, time, subprocess, os, re
from datetime import datetime
from urllib.parse import quote

KB_DIR = "E:/课程/知识库/02_行业知识/AI营销技巧"
today = datetime.now().strftime("%Y-%m-%d")
os.makedirs(KB_DIR, exist_ok=True)
log = lambda m: print(f"  {m}", flush=True)

def get_ws():
    WIN_IP = open("/etc/resolv.conf").read().split("nameserver ")[1].split("\n")[0]
    for port in [19226, 19224, 19222]:
        try:
            tabs = json.loads(subprocess.run(
                ["curl","-s","--max-time","3",f"http://{WIN_IP}:{port}/json/list"],
                capture_output=True,text=True,timeout=5).stdout)
            if tabs: return tabs[0]["webSocketDebuggerUrl"].replace("172.31.16.1", WIN_IP)
        except: continue
    return None

def edge(actions):
    ws = websocket.create_connection(WS_URL, timeout=20)
    ws.send(json.dumps({"id":1,"method":"Page.bringToFront"})); ws.recv()
    res = []
    for a in actions:
        if a[0]=="n": ws.send(json.dumps({"id":2,"method":"Page.navigate","params":{"url":a[1]}})); ws.recv()
        elif a[0]=="w": time.sleep(a[1])
        elif a[0]=="s": ws.send(json.dumps({"id":3,"method":"Runtime.evaluate","params":{"expression":"window.scrollBy(0,"+str(a[1])+")"}})); ws.recv()
        elif a[0]=="e":
            ws.send(json.dumps({"id":4,"method":"Runtime.evaluate","params":{"expression":a[1],"awaitPromise":True}}))
            time.sleep(1)
            r = json.loads(ws.recv()); res.append(r.get("result",{}).get("result",{}).get("value",""))
    ws.close(); return res

WS_URL = get_ws()
if not WS_URL: log("❌ Edge未连接"); exit(1)
log("✅ Edge已连接")

EXTRACT = "(()=>{var s=document.querySelector('.RichText,.ContentItem,article');if(s&&s.innerText.length>200)return s.innerText.substring(0,2000);var l=document.body.innerText.split('\\n').filter(function(x){return x.length>15&&x.indexOf('\u5173\u6ce8')<0&&x.indexOf('\u70ed\u699c')<0&&x.indexOf('\u4e13\u680f')<0&&x.indexOf('\u79c1\u4fe1')<0&&x.indexOf('\u6d88\u606f')<0&&x.indexOf('\u767b\u5f55')<0&&x.indexOf('\u9996\u9875')<0&&x.indexOf('\u53d1\u73b0')<0});return l.slice(0,30).join('\\n');})()"

QUERIES = ["AI营销工具 推荐","AI文案 短视频 技巧","AI营销 食品 餐饮 案例","AI视频 制作 教程","AI运营 自媒体 涨粉","AI获客 转化 营销"]

log("采集知乎AI营销文章...")
full = []
seen = set()
for q in QUERIES:
    url = "https://www.zhihu.com/search?type=content&q=" + quote(q)
    r = edge([("n",url),("w",5),("s",500),("w",2),("e",EXTRACT)])
    if r and r[0] and len(r[0]) > 200:
        text = re.sub(r'\s+',' ',r[0]).strip()
        tr = edge([("e","document.title")])
        title = tr[0] if tr and tr[0] else q
        if title[:40] not in seen:
            seen.add(title[:40]); full.append((title,text))
            log("  ✅ "+q[:12]+": "+str(len(text))+"字")
    else: log("  📄 "+q[:12]+": 无")
    time.sleep(2)

fp = KB_DIR + "/AI营销知识_" + today + ".md"
with open(fp,"w") as f:
    f.write("# AI营销知识 · "+today+"\n\n> 知乎→Edge全文 | 共"+str(len(full))+"篇\n\n---\n\n")
    for i,(t,b) in enumerate(full,1):
        f.write("## "+str(i)+". "+t+"\n\n"+b+"\n\n---\n\n")

print("\n✅ 已保存: "+fp)
for t,b in full: print("  ✅ "+t[:50]+" ("+str(len(b))+"字)")

subprocess.run(["python3","C:/Users/P15/AppData/Local/hermes/scripts/sauerkraut-wechat-push.py",
    "--subject","🤖 AI营销知识 · "+today,
    "知乎采集"+str(len(full))+"篇"],
    timeout=120, capture_output=True)
