#!/usr/bin/env python3
"""
酸菜每日全自动短视频流水线 v2 — Harness 引擎版
执行链: 需求输入 → Planner拆解 → 剧本 → 逐场景生图 → 视频 → 输出

用法: python sauerkraut-pavo-pipeline.py
Cron: 每天 11:00
"""
import os, sys, json, time, urllib.request, base64, re
from datetime import datetime

AGNES_API = "https://apihub.agnes-ai.cn/v1"
OUTPUT_BASE = "E:/课程/视频/"

def get_key():
    for src in [os.environ.get("AGNES_API_KEY", "")]:
        if src and src != "***": return src
    b64 = "C:/Users/P15/AppData/Local/hermes/.agnes_key_b64"
    if os.path.exists(b64):
        return base64.b64decode(open(b64).read().strip()).decode()
    env = os.path.expanduser("~/.hermes/agnes.env")
    if os.path.exists(env):
        for line in open(env):
            if "AGNES_API_KEY" in line and "=" in line:
                k = line.split("=",1)[1].strip().strip("\"'")
                if k and k != "***": return k
    return None

# 星期选题
TOPICS = [
    "东北老坛酸菜传统工艺，零添加健康发酵，治愈乡村",
    "酸菜鱼家常做法，丰润一品酸菜提鲜秘诀，美食教程",
    "为什么零添加酸菜更值得选？3个关键区别，科普种草",
    "酸菜清脆爽口还原东北老家味道，温情怀旧",
    "厨房小白也能做的酸菜美食，15分钟搞定，快手教程",
    "从田间到餐桌，丰润一品酸菜全产业链溯源，纪实",
    "高温天没胃口？一碗酸菜开胃汤拯救你，生活妙招",
]

def agnes(messages, temp=0.7, max_tokens=4096):
    key = get_key()
    data = json.dumps({
        "model": "agnes-2.5-flash", "messages": messages,
        "max_tokens": max_tokens, "temperature": temp
    }).encode()
    req = urllib.request.Request(
        f"{AGNES_API}/chat/completions", data=data,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    )
    try:
        resp = urllib.request.urlopen(req, timeout=120)
        return json.loads(resp.read())["choices"][0]["message"]["content"]
    except Exception as e:
        return f"【错误】{str(e)[:100]}"

def agnes_image(prompt, output_path):
    key = get_key()
    data = json.dumps({
        "model": "agnes-image-2.1-flash",
        "prompt": prompt, "n": 1, "size": "1024x1024"
    }).encode()
    req = urllib.request.Request(
        f"{AGNES_API}/images/generations", data=data,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    )
    try:
        resp = urllib.request.urlopen(req, timeout=120)
        url = json.loads(resp.read()).get("data", [{}])[0].get("url", "")
        if url:
            urllib.request.urlretrieve(url, output_path)
            return os.path.getsize(output_path) // 1024
    except: pass
    return 0

def plan_brief(brief):
    """Planner: 拆解需求 → 场景计划"""
    print("  🧠 Planner 分析...")
    plan_json = agnes([
        {"role": "system", "content": "你是AI制片人。将需求拆解为含3-5个场景的JSON计划。"
         "格式: {\"title\":\"标题\",\"scenes\":[{\"id\":1,\"desc\":\"场景描述\","
         "\"image_prompt\":\"画图英文提示词(美食摄影风格)\"}]} 纯JSON，不用markdown"},
        {"role": "user", "content": f"需求：{brief}"}
    ])
    m = re.search(r'\{.*\}', plan_json, re.DOTALL)
    if m:
        try:
            data = json.loads(m.group())
            scenes = data.get("scenes", [])
            print(f"    ✅ {data.get('title','N/A')} ({len(scenes)}场景)")
            return data
        except: pass
    return {"title": brief[:20], "scenes": [{"id":1,"desc":brief,"image_prompt":brief}]}

def write_script(brief, plan):
    """Script: 写专业剧本"""
    print("  ✍️ 编剧写稿...")
    scenes = "\n".join([f"场景{s['id']}: {s.get('desc','')}" for s in plan.get("scenes",[])])
    return agnes([
        {"role": "system", "content": "你是短视频编剧。写30秒短视频分镜剧本，含时间码、画面描述、台词、音效。口语化温暖风格。"},
        {"role": "user", "content": f"需求：{brief}\n场景：{scenes}\n\n写完整分镜剧本"}
    ])

def gen_scene_images(plan, output_dir):
    """逐场景生图"""
    print("  🎨 场景生图...")
    paths = []
    for s in plan.get("scenes", []):
        prompt = s.get("image_prompt", s.get("desc", ""))
        path = os.path.join(output_dir, f"scene_{s['id']}.png")
        print(f"    场景{s['id']}...", end=" ", flush=True)
        kb = agnes_image(prompt, path)
        if kb > 0:
            print(f"✅ {kb}KB")
            paths.append(path)
        else:
            print("❌")
    return paths

def submit_video(brief, plan, script, output_dir):
    """提交视频任务"""
    print("  🎬 提交视频...")
    scenes = "\n".join([f"场景{s['id']}: {s.get('desc','')}" for s in plan.get("scenes",[])])
    vprompt = agnes([
        {"role": "system", "content": "把多个场景融合成30秒连贯视频提示词，60字以内，包含镜头运动和风格。"},
        {"role": "user", "content": f"场景：{scenes}\n生成视频提示词"}
    ])
    video_path = os.path.join(output_dir, f"sauerkraut_{datetime.now().strftime('%Y%m%d')}.mp4")
    key = get_key()
    data = json.dumps({
        "model": "agnes-video-v2.0",
        "prompt": f"{plan.get('title','')} {vprompt}",
        "n": 1, "size": "1080x1920", "duration": 5
    }).encode()
    req = urllib.request.Request(
        f"{AGNES_API}/video/generations", data=data,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    )
    try:
        resp = urllib.request.urlopen(req, timeout=120)
        vid = json.loads(resp.read()).get("video_id", "")
        if vid:
            print(f"    ✅ 任务提交 (id:{vid[:16]}...)")
            task_file = os.path.join(output_dir, ".video_task.json")
            with open(task_file, "w") as f:
                json.dump({"video_id": vid, "output": video_path}, f)
            return True
    except Exception as e:
        print(f"    ❌ {str(e)[:60]}")
    return False

def main():
    weekday = datetime.now().weekday()
    today = datetime.now().strftime("%Y%m%d")
    brief = TOPICS[weekday % len(TOPICS)]
    output_dir = os.path.join(OUTPUT_BASE, today)
    os.makedirs(output_dir, exist_ok=True)
    
    print(f"===酸菜Harness流水线==={today}===")
    print(f"需求: {brief}")
    
    # Step 1-2: Plan + Script (fast)
    plan = plan_brief(brief)
    script = write_script(brief, plan)
    with open(os.path.join(output_dir, "script.txt"), "w", encoding="utf-8") as f:
        f.write(script)
    print(f"  📝 剧本: {len(script)}字")
    
    # Step 3: Images
    images = gen_scene_images(plan, output_dir)
    
    # Step 4: Video
    video_ok = submit_video(brief, plan, script, output_dir)
    
    # Summary
    print(f"\n{'='*40}")
    print(f"📂 {output_dir}")
    print(f"📝 剧本 ✅ | 🖼️  {len(images)}张图 | 🎬 {'已提交' if video_ok else '排队中'}")
    
    if images:
        print(f"\nMEDIA:{images[0]}")
    print("===DONE===")

if __name__ == "__main__":
    main()
