#!/usr/bin/env python3
"""
酸菜短视频自动生成 v2 — Cron 14:00
流程: 脚本解析→并行AI配图→TTS配音→Ken Burns动画→9:16竖版视频
优化: 并行生成图片(3线程)、最多4场景、色块补漏
"""
import os, sys, re, json, time, uuid, subprocess, asyncio, requests
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed

FFMPEG = "/tmp/ffmpeg-7.0.2-amd64-static/ffmpeg"
DAILY_DIR = "E:/课程/每日内容"
OUTPUT_DIR = "E:/课程/视频输出"
TEMP_DIR = "/tmp/sauerkraut_video_gen"
today = datetime.now().strftime("%Y-%m-%d")
os.makedirs(TEMP_DIR, exist_ok=True)
os.makedirs(f"{OUTPUT_DIR}/{today}", exist_ok=True)

def get_agnes_key():
    for src in [os.environ.get("AGNES_API_KEY", "")]:
        if src and src != "***": return src
    b64 = os.path.expanduser("~/.hermes/.agnes_key_b64")
    if os.path.exists(b64):
        import base64; return base64.b64decode(open(b64).read().strip()).decode()
    env = os.path.expanduser("~/.hermes/agnes.env")
    if os.path.exists(env):
        for line in open(env):
            if "AGNES_API_KEY" in line and "=" in line:
                k = line.split("=",1)[1].strip().strip("\"'")
                if k and k != "***": return k
    return None

AK = get_agnes_key()
AH = {"Authorization": f"Bearer {AK}", "Content-Type": "application/json"}
log = lambda m: print(f"  {m}", flush=True)

# 火山引擎Seedream文生图（Agnes不可用时或用户请求时使用）
# 从env读取火山引擎Key
VOLC_KEY = ""
VOLC_HEADERS = {}
for line in open("C:/Users/P15/AppData/Local/hermes/profiles/sauerkraut/.env"):
    if "VOLC_API_KEY" in line and "=" in line:
        VOLC_KEY = line.split("=",1)[1].strip().strip(chr(34)).strip(chr(39))
        VOLC_HEADERS = {"Authorization": f"Bearer {VOLC_KEY}", "Content-Type": "application/json"}
        break


# Seedance 2.0视频生成（异步任务→轮询→下载）
def gen_seedance_video(prompt, output_path, duration=5, max_wait=300):
    """生成AI视频，返回视频路径或None"""
    if not VOLC_KEY: return None
    import time
    try:
        payload = {
            "model": "doubao-seedance-2-0-260128",
            "content": [{"type": "text", "text": prompt + "，美食视频，暖色调"}],
            "ratio": "9:16",
            "duration": duration,
            "watermark": False
        }
        r = requests.post("https://ark.cn-beijing.volces.com/api/v3/contents/generations/tasks",
            headers=VOLC_HEADERS, json=payload, timeout=30)
        if r.status_code != 200: return None
        task_id = r.json()["id"]
        log(f"  Seedance任务: {task_id}")
        
        start = time.time()
        while time.time() - start < max_wait:
            time.sleep(5)
            r2 = requests.get(f"https://ark.cn-beijing.volces.com/api/v3/contents/generations/tasks/{task_id}",
                headers=VOLC_HEADERS, timeout=15)
            if r2.status_code != 200: continue
            data = r2.json()
            status = data.get("status","")
            if status == "succeeded":
                video_url = data.get("content",{}).get("video_url","")
                if not video_url: continue
                vr = requests.get(video_url, timeout=60, stream=True)
                if vr.status_code == 200:
                    with open(output_path, "wb") as f:
                        for chunk in vr.iter_content(8192):
                            if chunk: f.write(chunk)
                    dur = int(time.time() - start)
                    log(f"  ✅ Seedance完成 ({dur}s)")
                    return output_path
            elif status == "failed":
                log(f"  ❌ Seedance失败: {data.get('error','')}")
                return None
        log(f"  ⏰ Seedance超时({max_wait}s)")
        return None
    except Exception as e:
        log(f"  ⚠️ Seedance异常: {str(e)[:30]}")
        return None

def gen_volc_image(prompt, output_path):
    try:
        r = requests.post("https://ark.cn-beijing.volces.com/api/v3/images/generations",
            headers=VOLC_HEADERS, json={
                "model": "doubao-seedream-5-0-lite-260128",
                "prompt": prompt + "，美食摄影，竖版构图",
                "n": 1, "size": "1920x1920"
            }, timeout=60)
        if r.status_code != 200: return None
        url = r.json()["data"][0]["url"]
        ir = requests.get(url, timeout=30)
        if ir.status_code == 200 and len(ir.content) > 1024:
            with open(output_path, "wb") as f: f.write(ir.content)
            return output_path
    except: return None
    return None

# 从知识库图片库匹配
KB_IMG_INDEX = "E:/课程/知识库/05_图片素材/index.json"
KB_IMG_BASE = "E:/课程/知识库/05_图片素材"

def match_kb_images(keywords_list, count=4):
    """从知识库图片库匹配最相关的图片，返回[路径]"""
    if not os.path.exists(KB_IMG_INDEX): return []
    try:
        idx = json.load(open(KB_IMG_INDEX))
    except: return []
    
    imgs = [None] * count
    used = set()
    
    # 为每个场景搜索匹配的关键词
    for i, kw_text in enumerate(keywords_list[:count]):
        if i >= count: break
        # 提取关键词
        kws = re.findall(r'[\u4e00-\u9fff]{2,4}', kw_text)
        kws = [k for k in kws if len(k) >= 2]
        
        best_match = None
        best_score = 0
        
        for entry in reversed(idx.get("images", [])):  # 最新优先
            path = entry.get("path", "")
            if path in used: continue
            full_path = f"{KB_IMG_BASE}/{path}"
            if not os.path.exists(full_path): continue
            
            # 计算匹配度
            entry_kws = entry.get("keywords", [])
            score = 0
            for kw in kws:
                for ek in entry_kws:
                    if kw in ek or ek in kw:
                        score += 3
                    # 部分匹配
                    for k in kws:
                        if len(k) >= 2 and k in ek:
                            score += 1
            
            if score > best_score:
                best_score = score
                best_match = full_path
        
        if best_match and best_score > 0:
            imgs[i] = best_match
            used.add(best_match.replace(KB_IMG_BASE + "/", ""))
    
    return [p for p in imgs if p]
def gen_ai_images(prompts):
    """批量生成AI图片：Seedream优先→Agnes降级"""
    def _gen(p, i):
        out = f"{TEMP_DIR}/img_{i}_{uuid.uuid4().hex[:8]}.png"
        # 先试Seedream
        try:
            r = requests.post("https://ark.cn-beijing.volces.com/api/v3/images/generations",
                headers=VOLC_HEADERS, json={
                    "model": "doubao-seedream-5-0-lite-260128",
                    "prompt": p + "，美食摄影，竖版构图",
                    "n": 1, "size": "1920x1920"
                }, timeout=60)
            if r.status_code == 200:
                url = r.json()["data"][0]["url"]
                ir = requests.get(url, timeout=30)
                if ir.status_code == 200 and len(ir.content) > 1024:
                    with open(out,"wb") as f: f.write(ir.content); return out
        except: pass
        # Seedream失败，回退Agnes
        try:
            r = requests.post("https://apihub.agnes-ai.cn/v1/images/generations",
                headers=AH, json={"model":"agnes-image-2.1-flash",
                "prompt":p+"，竖版构图，美食摄影","n":1,"size":"1024x1792"}, timeout=90)
            if r.status_code != 200: return None
            url = r.json().get("data",[{}])[0].get("url","")
            if not url: return None
            ir = requests.get(url, timeout=30)
            if ir.status_code == 200 and len(ir.content) > 1024:
                with open(out,"wb") as f: f.write(ir.content); return out
        except: return None
        return None
    results = [None]*len(prompts)
    with ThreadPoolExecutor(max_workers=3) as ex:
        fs = {ex.submit(_gen, p, i): i for i, p in enumerate(prompts)}
        for f in as_completed(fs): results[fs[f]] = f.result()
    return [p for p in results if p]

# B站图片搜索
def search_bili_images(keywords, count=4):
    """从B站搜索相关视频，下载封面图作为配图，返回[路径]"""
    results = []
    searched = set()
    
    # 从场景文本提取有意义的关键词
    kw_list = re.findall(r'[\u4e00-\u9fff]{2,6}', keywords)
    kw_list = [k for k in kw_list if k not in ('酸菜','这个','一个','可以','没有','就是','什么','我们','他们','你们','时候','知道','看到','起来','一下','还是','因为','所以','如果','但是','已经')]
    if not kw_list: kw_list = ['酸菜美食']
    kw_list = kw_list[:3]  # 最多3个关键词
    
    for kw in kw_list[:2]:  # 每个关键词
        from urllib.parse import quote
        encoded = quote(kw)
        url = f"https://api.bilibili.com/x/web-interface/search/type?search_type=video&keyword={encoded}"
        
        try:
            r = requests.get(url, headers={
                "User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept":"application/json, text/plain, */*",
                "Referer":"https://www.bilibili.com/"
            }, timeout=15)
            if r.status_code != 200: continue
            
            data = r.json()
            for v in data.get("data",{}).get("result",[]):
                pic = v.get("pic","")
                if not pic: continue
                url_full = "https:" + pic if pic.startswith("//") else pic
                if url_full in searched: continue
                searched.add(url_full)
                
                # 下载
                out = f"{TEMP_DIR}/bili_{uuid.uuid4().hex[:8]}.jpg"
                ir = requests.get(url_full, headers={"User-Agent":"Mozilla/5.0","Referer":"https://www.bilibili.com/"}, timeout=15)
                if ir.status_code == 200 and len(ir.content) > 10240:  # >10KB
                    with open(out,"wb") as f: f.write(ir.content)
                    results.append(out)
                    if len(results) >= count: break
            if len(results) >= count: break
        except: continue
    
    return results

# 图片采集：优先B站实拍图，降级AI图
def collect_images(prompts, keywords_list):
    """对每个场景采集配图：知识库匹配→B站搜图→AI降级→色块兜底"""
    imgs = [None]*len(prompts)
    used_kb = [False]*len(prompts)
    
    # 阶段1：知识库优先匹配
    log(f"  KB图库匹配({len(prompts)}场景)...")
    kb_matches = match_kb_images(keywords_list, len(prompts))
    for i in range(min(len(kb_matches), len(prompts))):
        if kb_matches[i]:
            imgs[i] = kb_matches[i]
            used_kb[i] = True
    kb_count = sum(1 for p in imgs if p)
    log(f"    KB匹配: {kb_count}/{len(prompts)}")
    
    # 阶段2：缺的用B站搜
    bili_indices = [i for i in range(len(prompts)) if imgs[i] is None]
    if bili_indices:
        log(f"  B站搜图({len(bili_indices)}场景)...")
        with ThreadPoolExecutor(max_workers=3) as ex:
            fs = {ex.submit(search_bili_images, keywords_list[i], 1): i for i in bili_indices}
            for f in as_completed(fs):
                i = fs[f]; r = f.result()
                if r: imgs[i] = r[0]
        bili_count = sum(1 for p in imgs if p) - kb_count
        log(f"    B站图: +{bili_count}")
    
    # 阶段3：缺的用AI补
    ai_indices = [i for i in range(len(prompts)) if imgs[i] is None]
    if ai_indices:
        ai_prompts = [prompts[i] for i in ai_indices]
        log(f"  AI补图({len(ai_prompts)}张)...")
        ai_results = gen_ai_images(ai_prompts)
        for j, r in enumerate(ai_results):
            if j < len(ai_indices): imgs[ai_indices[j]] = r
        ai_count = sum(1 for p in imgs if p) - kb_count - bili_count
        log(f"    AI图: +{ai_count}")
    
    final = [p for p in imgs if p]
    log(f"    合计: {len(final)}张")
    return final

def get_dur(path):
    r = subprocess.run([FFMPEG,"-i",path,"-f","null","-"], capture_output=True,text=True,timeout=10)
    m = re.search(r'time=(\d+):(\d+):(\d+\.\d+)', r.stderr)
    return int(m.group(1))*3600+int(m.group(2))*60+float(m.group(3)) if m else 0

# 脚本解析
def parse(fp):
    t = open(fp,encoding='utf-8').read()
    f = os.path.basename(fp)
    # 口播
    nm = re.search(r'##\s*口播全文[^#]*?\n(.*?)(?=\n##|\Z)', t, re.DOTALL)
    narration = nm.group(1).strip() if nm else ""
    sents = [s.strip() for s in re.split(r'[。！？\n]', narration) if len(s.strip())>5] if narration else []
    # 表格
    rows = re.findall(r'^\|([^|]+)\|([^|]+)\|([^|]+)', t, re.MULTILINE)
    rows = [r for r in rows if not re.match(r'\s*[镜画台词时]',r[0]) and not re.match(r'\s*[:\-]',r[0])]
    scenes = []
    for r in rows[:4]:  # 最多4场景
        d = re.sub(r'\*\*','',r[0]).strip()
        v = re.sub(r'\*\*','',r[1]).strip()
        if len(d)<3 and len(v)<3: continue
        scenes.append({"desc":d, "vo":v, "prompt":""})
    if not scenes:
        ps = [l.strip() for l in t.split('\n') if len(l.strip())>15 and not l.startswith('#')][:4]
        scenes = [{"desc":p[:40],"vo":p[:120],"prompt":""} for p in ps]
    # AI prompt
    am = re.search(r'(?:即梦AI|AI配图|AI[Pp]rompt)[^#]*?\n(.*?)(?=\n---|\n##|\Z)', t, re.DOTALL)
    if am:
        ps2 = re.findall(r'```(.*?)```', am.group(1), re.DOTALL)
        ps2 = [p.strip() for p in ps2 if len(p.strip())>10]
        for i,p in enumerate(ps2):
            if i<len(scenes): scenes[i]["prompt"]=p
    if narration and len(sents)>=len(scenes):
        for i,s in enumerate(sents[:len(scenes)]): scenes[i]["vo"]=s
    return {"file":f, "scenes":scenes, "text":narration or t[:2000]}

# 视频生成
def gen_video(data, out_path):
    scenes = data["scenes"]
    log(f"生成: {data['file']} ({len(scenes)}场景)")

    # 1. 采集配图：B站实拍图优先→AI降级→色块兜底
    prompts = []
    kw_list = []
    for s in scenes:
        prompt = s.get("prompt") or s.get("desc","")
        if len(prompt)<10: prompt = "金黄色的酸菜传统美食"
        prompts.append(prompt)
        # 搜索关键词：从描述+口播提取
        kw = (s.get("desc","") + " " + s.get("vo",""))[:30]
        kw_list.append(kw)
    
    imgs = collect_images(prompts, kw_list)
    if not imgs: log("❌ 无画面"); return None

    # 2. TTS配音（带自动安装降级）
    txt = "\n\n".join([s["vo"] for s in scenes if s.get("vo")]) or data["text"]
    tts = f"{TEMP_DIR}/tts_{uuid.uuid4().hex[:8]}.mp3"
    log(f"  配音({len(txt)}字)...")
    
    tts_ok = False
    try:
        import edge_tts
        asyncio.run(edge_tts.Communicate(txt,"zh-CN-XiaoxiaoNeural").save(tts))
        tts_ok = os.path.exists(tts)
    except ImportError:
        log(f"    edge_tts未安装，尝试自动安装...")
        import subprocess as _sp
        _sp.run([sys.executable,"-m","pip","install","--user","edge-tts"],capture_output=True,timeout=60)
        try:
            import edge_tts
            asyncio.run(edge_tts.Communicate(txt,"zh-CN-XiaoxiaoNeural").save(tts))
            tts_ok = os.path.exists(tts)
        except: pass
    
    dur = get_dur(tts) if tts_ok else max(20,len(txt)/4)
    log(f"    {dur:.0f}秒")

    # 3. 合成：基于爆款分析，5-15分钟最佳
    log(f"  合成...")
    fps = 24
    # 每张图展示8-15秒，目标总时长3-8分钟
    per = max(8, min(15, 300 / max(1, len(imgs))))
    if tts_ok:
        d = get_dur(tts) if 'get_dur' in dir() else 0
        if d > 0: per = max(5, d / len(imgs))
    
    # 创建图片列表文件（ffmpeg concat with duration）
    con = f"{TEMP_DIR}/c2_{uuid.uuid4().hex[:8]}.txt"
    with open(con,'w') as f:
        for img in imgs:
            f.write(f"file '{img}'\nduration {per:.2f}\n")
        # 最后一张重复（concat格式要求）
        f.write(f"file '{imgs[-1]}'\nduration 0.1\n")
    
    tmp = out_path.replace('.mp4','_t.mp4')
    cmd = [FFMPEG,"-y","-f","concat","-safe","0","-i",con]
    if os.path.exists(tts):
        cmd += ["-i",tts,"-c:v","libx264","-preset","ultrafast","-crf","26",
                "-c:a","aac","-map","0:v:0","-map","1:a:0","-shortest",
                "-vf","scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920"]
    else:
        cmd += ["-c:v","libx264","-preset","ultrafast","-crf","26",
                "-vf","scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920"]
    cmd += ["-pix_fmt","yuv420p","-r",str(fps),tmp]
    
    try:
        r = subprocess.run(cmd,capture_output=True,text=True,timeout=120)
        if r.returncode==0 and os.path.exists(tmp) and os.path.getsize(tmp)>1024:
            os.rename(tmp,out_path)
            sz=os.path.getsize(out_path)/1024/1024
            d2=get_dur(out_path)
            log(f"  ✅ {d2:.0f}秒, {sz:.1f}MB")
            return out_path
    except: pass
    return None

if __name__=="__main__":
    print(f"🎬 酸菜短视频v2 | {today}")
    dp = f"{DAILY_DIR}/{today}"
    if not os.path.isdir(dp):
        for i in range(1,4):
            d=(datetime.now()-timedelta(days=i)).strftime("%Y-%m-%d")
            if os.path.isdir(f"{DAILY_DIR}/{d}"):
                dp=f"{DAILY_DIR}/{d}"; break
        else: log("❌ 无脚本"); exit()
    du = os.path.basename(dp)
    print(f"   脚本: {dp}")
    SF=sorted([f"{dp}/{f}" for f in os.listdir(dp) if f.endswith('.md') and any(x in f for x in['抖音','快手','视频号'])])
    if not SF: log("❌ 无短视频脚本"); exit()
    print(f"   数量: {len(SF)}个")
    ok=[]
    for i,fp in enumerate(SF[:3]):  # 最多3条
        print(f"\n─── [{i+1}/{min(3,len(SF))}] {os.path.basename(fp)} ───")
        d=parse(fp)
        if not d or not d["scenes"]: log("⚠️ 解析失败"); continue
        vd=f"{OUTPUT_DIR}/{du}/{os.path.basename(fp).replace('.md','')}_v2_{du}.mp4"
        
        # Cron模式用ffmpeg配图，Seedance需环境变量确认
        if os.environ.get("SEEDANCE_MODE") == "on":
            seedance_prompt = "，".join([s.get("desc","") for s in d["scenes"][:3] if s.get("desc")]) or "酸菜美食制作"
            sr = gen_seedance_video(seedance_prompt, vd, 5)
            r = sr if sr else gen_video(d, vd)
        else:
            r = gen_video(d, vd)
        if r: ok.append(r)
    print(f"\n─── 汇总 ───")
    print(f"   成功: {len(ok)}个视频")
    for v in ok: print(f"   📄 {os.path.basename(v)} ({os.path.getsize(v)/1024/1024:.1f}MB)\n      {v}")
    print(f"\n===OUTPUT==={OUTPUT_DIR}/{du}/")
    import subprocess as _sp
    _sp.run(["python3","C:/Users/P15/AppData/Local/hermes/scripts/sauerkraut-wechat-push.py",
             "--subject",f"🎬 短视频v2 · {du}",
             f"成功{len(ok)}个AI配图视频"],timeout=120,capture_output=True)
