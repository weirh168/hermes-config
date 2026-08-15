#!/usr/bin/env python3
"""视频PPT提取 - seek跳帧 + Kimi识别"""
import av, os, base64, json, urllib.request, time, io
from pathlib import Path

VDIR = "F:/风水/益风/【25】许联斌益风形势系统精讲课-58节"
OUT = "E:/课程/国学风水知识库/课程文字/许联斌形势精讲"
INTERVAL = 20  # 每20秒一帧
MAX_F = 30     # 每视频最多30帧
os.makedirs(OUT, exist_ok=True)

def kk():
    with open("C:/Users/P15/AppData/Local/hermes/profiles/fengshui/.env") as f:
        for l in f:
            if "KIMI_CN_API_KEY" in l and not l.strip().startswith("#"):
                return l.strip().split("=", 1)[1]

def kimi(b64, ctx=""):
    p = {"model":"moonshot-v1-8k-vision-preview","messages":[{"role":"user","content":[{"type":"image_url","image_url":{"url":f"data:image/jpeg;base64,{b64}"}},{"type":"text","text":"识别截图中文内容(标题+正文+字幕)，只输出文字。上文:"+ctx[-200:]}]}],"max_tokens":500}
    r = urllib.request.Request("https://api.moonshot.cn/v1/chat/completions",data=json.dumps(p).encode(),headers={"Content-Type":"application/json","Authorization":"Bearer "+kk()},method="POST")
    with urllib.request.urlopen(r, timeout=30) as resp:
        return json.loads(resp.read())["choices"][0]["message"]["content"].strip()

def proc(mp4, i, t):
    nm = Path(mp4).stem; tp = os.path.join(OUT, f"{i:03d}_{nm}.txt")
    if os.path.exists(tp) and os.path.getsize(tp)>100:
        print(f"[{i}/{t}] SKIP {nm}"); return
    print(f"[{i}/{t}] {nm}")
    c = av.open(mp4); vs = c.streams.video[0]
    dur = float(vs.duration * vs.time_base) if vs.duration else 1800
    lines = [f"# {nm}\n"]; ctx = ""; fn = 0
    for sec in range(INTERVAL, int(dur), INTERVAL):
        if fn >= MAX_F: break
        try:
            c.seek(int(sec / vs.time_base), stream=vs)
            for f in c.decode(vs):
                if f.key_frame:
                    img = f.to_image()
                    if img.width > 1024: img = img.resize((1024, int(img.height*1024/img.width)))
                    bf = io.BytesIO(); img.save(bf, format='JPEG', quality=65)
                    b64 = base64.b64encode(bf.getvalue()).decode()
                    try:
                        txt = kimi(b64, ctx)
                        if txt and len(txt)>3 and txt not in ctx[-200:]:
                            lines.append(f"[{sec//60:02d}:{sec%60:02d}] {txt}\n")
                            ctx += txt + "\n"; fn += 1
                            if fn%10==0: print(f"   {fn}/{MAX_F} ({sec//60}min)")
                    except Exception as e: print(f"   E{fn}:{e}")
                    time.sleep(1.5); break
        except Exception as e: pass
    c.close()
    with open(tp, 'w', encoding='utf-8') as f: f.write('\n'.join(lines))
    print(f"   OK:{fn}f/{len(ctx)}c")

vs = sorted(Path(VDIR).glob("*.mp4"))
print(f"Total:{len(vs)}\n")
for i, v in enumerate(vs, 1): proc(str(v), i, len(vs))
print(f"\nDone! {OUT}")
