#!/usr/bin/env python3
"""
全量视频文字提取 - F:\风水\益风\ 全部MP4
已提取的跳过，未提取的追加
"""
import av, os, sys, base64, json, urllib.request, time, io, re
from pathlib import Path

VDIR = "F:/风水/益风"
KBOUT = "E:/课程/国学风水知识库/课程文字"
INTERVAL = 20
MAX_F = 25

os.makedirs(KBOUT, exist_ok=True)

def kk():
    import base64 as b64mod
    key = os.environ.get("KIMI_CN_API_KEY", "")
    if key and key != "***":
        return key
    for env_path in ["C:/Users/P15/AppData/Local/hermes/kimi.env", "C:/Users/P15/AppData/Local/hermes/profiles/fengshui/.env"]:
        if os.path.exists(env_path):
            with open(env_path) as f:
                for l in f:
                    if "KIMI_CN_API_KEY" in l and not l.strip().startswith("#"):
                        key = l.strip().split("=",1)[1].strip().strip('"').strip("'")
                        break
        if key and key != "***":
            return key
    if os.path.exists("C:/Users/P15/AppData/Local/hermes/.kimi_key_b64"):
        with open("C:/Users/P15/AppData/Local/hermes/.kimi_key_b64") as f:
            key = b64mod.b64decode(f.read().strip()).decode()
            return key
    print("错误: 无法读取KIMI_CN_API_KEY")
    sys.exit(1)

def kimi(b64, ctx=""):
    p = {"model":"moonshot-v1-8k-vision-preview","messages":[{"role":"user","content":[{"type":"image_url","image_url":{"url":f"data:image/jpeg;base64,{b64}"}},{"type":"text","text":"识别截图中文内容(标题+正文+字幕)，只输出文字。上文:"+ctx[-200:]}]}],"max_tokens":500}
    r = urllib.request.Request("https://api.moonshot.cn/v1/chat/completions",data=json.dumps(p).encode(),headers={"Content-Type":"application/json","Authorization":"Bearer "+kk()},method="POST")
    with urllib.request.urlopen(r, timeout=30) as resp:
        return json.loads(resp.read())["choices"][0]["message"]["content"].strip()

def get_course_name(video_path, course_dir):
    """从路径提取课程名称"""
    course = os.path.basename(course_dir)
    # 清理名称
    course = re.sub(r'^【\d+】[.．]?', '', course)
    course = re.sub(r'^\（新\）', '', course)
    return course.strip()

def proc(mp4, out_dir, i, t):
    nm = Path(mp4).stem
    tp = os.path.join(out_dir, f"{i:03d}_{nm}.txt")
    if os.path.exists(tp) and os.path.getsize(tp)>100:
        return  # 已提取，跳过
    
    print(f"  [{i}/{t}] {nm[:60]}")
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
                    except: pass
                    time.sleep(1.5); break
        except: pass
    
    c.close()
    with open(tp, 'w', encoding='utf-8') as f: f.write('\n'.join(lines))

def main():
    # 收集所有MP4，按课程分组
    courses = {}
    for root, dirs, files in os.walk(VDIR):
        for f in files:
            if f.lower().endswith('.mp4'):
                # 确定课程目录（取最近的有编号的父目录）
                course_dir = root
                parts = root.replace(VDIR, '').strip('/').split('/')
                for p in parts:
                    if re.match(r'【\d+】|（新）', p):
                        course_dir = os.path.join(VDIR, p)
                        break
                
                if course_dir not in courses:
                    courses[course_dir] = []
                courses[course_dir].append(os.path.join(root, f))

    total = sum(len(v) for v in courses.values())
    done = 0
    
    print(f"共 {len(courses)} 个课程, {total} 个视频\n")

    for course_dir, videos in sorted(courses.items()):
        course_name = get_course_name(videos[0], course_dir)
        out_dir = os.path.join(KBOUT, course_name)
        os.makedirs(out_dir, exist_ok=True)
        
        already = len([f for f in os.listdir(out_dir) if f.endswith('.txt') and os.path.getsize(os.path.join(out_dir,f))>100]) if os.path.exists(out_dir) else 0
        
        if already >= len(videos):
            print(f"⏭ {course_name}: {already}/{len(videos)} (已完成)")
            done += len(videos)
            continue
        
        print(f"\n🎬 {course_name}: {already}/{len(videos)} 已提取")
        for i, v in enumerate(sorted(videos), 1):
            proc(v, out_dir, i, len(videos))
            done += 1
        
        print(f"   ✅ {course_name} 完成")

    print(f"\n总计: {done}/{total} 个视频处理完毕")

if __name__ == "__main__":
    main()
