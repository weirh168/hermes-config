#!/usr/bin/env python3
"""
Harness Agent — Pavo 级多步创作编排引擎
模拟 Pavo Harness 的智能任务拆解 + 逐步执行 + 上下文传递

原理：
  1. Planner: 用 Agnes-2.0-flash 拆解需求 → 多步骤计划
  2. Executor: 按计划逐步执行，步骤间传递上下文
  3. 每步输出作为下一步输入（类似 Harness 的编排管道）

用法:
  python harness-agent.py "生成30秒酸菜美食短剧，治愈系风格"
  python harness-agent.py --auto "做一条酸菜鱼教程视频"
"""
import os, sys, json, time, urllib.request, base64, re
from datetime import datetime

AGNES_API = "https://apihub.agnes-ai.cn/v1"
OUTPUT_BASE = "E:/课程/视频/harness"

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

def agnes(messages, model="agnes-2.5-flash", temp=0.7, max_tokens=4096):
    """通用 Agnes API 调用"""
    key = get_key()
    data = json.dumps({
        "model": model, "messages": messages,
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
    """调用 Agnes-Image-2.1-flash 生图"""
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
    except Exception as e:
        print(f"    ❌ 生图失败: {str(e)[:60]}")
    return 0

def step_plan(brief):
    """Step 1: Planner — 拆解需求为多步骤计划"""
    print(f"\n{'='*50}")
    print(f"🧠 [Planner] 分析需求: {brief}")
    plan = agnes([
        {"role": "system", "content": "你是一个AI短剧制片人。将用户的创作需求拆解为JSON步骤计划。"
         "格式: {\"title\":\"标题\",\"style\":\"风格描述\",\"scenes\":[{\"id\":1,\"desc\":\"场景描述\","
         "\"dialogue\":\"台词\",\"image_prompt\":\"画图提示词\",\"video_prompt\":\"视频提示词\"}]}"
         "输出纯JSON，不要markdown包裹。"},
        {"role": "user", "content": f"需求：{brief}\n\n生成3-5个场景的计划"}
    ])
    # 提取 JSON
    json_match = re.search(r'\{.*\}', plan, re.DOTALL)
    if json_match:
        try:
            data = json.loads(json_match.group())
            print(f"  ✅ 计划: {data.get('title','N/A')} ({len(data.get('scenes',[]))}场)")
            return data
        except:
            pass
    print(f"  ⚠️ Planner输出非JSON，用文本模式")
    return {"title": brief[:30], "style": "自动", "scenes": [{"id":1,"desc":brief,"dialogue":"","image_prompt":brief,"video_prompt":brief}]}

def step_script(plan, brief):
    """Step 2: 写详细剧本"""
    print(f"\n✍️  [Script] 写剧本...")
    scenes_desc = "\n".join([f"场景{s['id']}: {s.get('desc','')}" for s in plan.get("scenes",[])])
    script = agnes([
        {"role": "system", "content": "你是短视频编剧。写30秒短视频口播稿，含分镜说明。口语化，有节奏感。"},
        {"role": "user", "content": f"需求：{brief}\n场景：{scenes_desc}\n写完整剧本（对白+动作描述）"}
    ])
    return script

def step_images(plan, output_dir):
    """Step 3: 生图 — 每个场景生成1张"""
    print(f"\n🎨  [Images] 生成场景图...")
    results = []
    for s in plan.get("scenes", []):
        prompt = s.get("image_prompt", s.get("desc", ""))
        img_path = os.path.join(output_dir, f"scene_{s['id']}.png")
        print(f"  图{s['id']}: {prompt[:40]}...", end=" ", flush=True)
        kb = agnes_image(prompt, img_path)
        if kb > 0:
            print(f"✅ {kb}KB")
            results.append(img_path)
        else:
            print("❌")
    return results

def step_video_plan(plan, script, output_dir):
    """Step 4: 根据剧本和场景生成视频提示词 + 提交视频任务"""
    print(f"\n🎬 [Video] 规划视频生成...")
    
    # 用Agnes生成组合视频提示词
    scenes_text = "\n".join([f"场景{s['id']}: {s.get('desc','')} | 提示: {s.get('video_prompt',s.get('image_prompt',''))}" for s in plan.get("scenes",[])])
    video_prompt = agnes([
        {"role": "system", "content": "把多个场景描述融合成一个连贯的30秒视频提示词。包含镜头运动、转场、氛围。60字以内。"},
        {"role": "user", "content": f"剧本：{script[:500]}\n场景：{scenes_text}\n\n生成一个完整的视频提示词"}
    ])
    
    # 提交视频
    print(f"\n  视频提示词: {video_prompt[:80]}...")
    video_path = os.path.join(output_dir, "final.mp4")
    
    key = get_key()
    data = json.dumps({
        "model": "agnes-video-v2.0",
        "prompt": f"{plan.get('style','')} {video_prompt}",
        "n": 1, "size": "1080x1920",
        "duration": 5
    }).encode()
    req = urllib.request.Request(
        f"{AGNES_API}/video/generations", data=data,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    )
    try:
        resp = urllib.request.urlopen(req, timeout=120)
        video_id = json.loads(resp.read()).get("video_id", "")
        if video_id:
            print(f"  ✅ 视频任务已提交 (id: {video_id[:16]}...)")
            return {"video_id": video_id, "prompt": video_prompt, "output": video_path}
        else:
            print(f"  ❌ 无video_id")
    except Exception as e:
        print(f"  ❌ {str(e)[:60]}")
    return None

def main():
    brief = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "生成30秒酸菜美食短剧，治愈系乡村风格"
    today = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = os.path.join(OUTPUT_BASE, today)
    os.makedirs(output_dir, exist_ok=True)
    
    print(f"🎬 Harness Agent v1.0")
    print(f"📋 需求: {brief}")
    print(f"📂 输出: {output_dir}")
    
    # Step 1: Plan
    plan = step_plan(brief)
    
    # Step 2: Script
    script = step_script(plan, brief)
    with open(os.path.join(output_dir, "script.txt"), "w", encoding="utf-8") as f:
        f.write(script)
    
    # Step 3: Images
    images = step_images(plan, output_dir)
    
    # Step 4: Video
    video = step_video_plan(plan, script, output_dir)
    
    # 汇总
    print(f"\n{'='*50}")
    print("📊 Harness Agent 产出")
    print(f"  📝 剧本: script.txt ({len(script)}字)")
    print(f"  🖼️  场景图: {len(images)}张")
    print(f"  🎬 视频: {'已提交' if video else '失败'}")
    print(f"  📂 {output_dir}")
    
    if video:
        print(f"\nMEDIA:{output_dir}/scene_1.png")
    
    print("===HARNESS_DONE===")

if __name__ == "__main__":
    main()
