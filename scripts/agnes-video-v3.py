#!/usr/bin/env python3
"""
Agnes 视频生成 v3 — 正确解析litellm封装的video_id
CDN URL: https://platform-outputs.agnes-ai.space/videos/{real_video_id}.mp4
"""
import sys, os, json, time, requests, base64, uuid, re
from pathlib import Path

API_BASE = "https://apihub.agnes-ai.cn/v1"
OUT_DIR = "F:/风水/采集图片/ai_generated"
os.makedirs(OUT_DIR, exist_ok=True)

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

def extract_real_video_id(video_id):
    """从litellm封装格式提取真实video_id"""
    # 格式: video_{base64编码}
    # base64解码后: litellm:...;video_id:REAL_ID
    if video_id.startswith("video_"):
        b64part = video_id[6:]
        try:
            decoded = base64.b64decode(b64part + "==").decode()
            # 查找 video_id:xxx
            m = re.search(r'video_id:([a-zA-Z0-9_]+)', decoded)
            if m:
                return m.group(1)
            # 如果没有video_id字段，直接用解码后的字符串试试
            return decoded
        except:
            pass
    return video_id

def generate_video(prompt, output_path=None, duration=5, size="1024x1024", max_wait=600):
    key = get_key()
    if not key:
        print("❌ 无API Key"); return None
    if not output_path:
        output_path = f"{OUT_DIR}/video_{uuid.uuid4().hex[:8]}.mp4"

    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}

    # 1. 提交任务
    print(f"🎬 提交视频任务...", flush=True)
    payload = {
        "model": "agnes-video-v2.0",
        "prompt": prompt,
        "n": 1,
        "size": size,
        "duration": duration,
    }
    resp = requests.post(f"{API_BASE}/video/generations",
        headers=headers, json=payload, timeout=60)

    if resp.status_code != 200:
        print(f"❌ 提交失败: {resp.text[:300]}"); return None

    data = resp.json()
    video_id = data.get("video_id", "")
    task_id = data.get("task_id", "")
    if not video_id:
        print(f"❌ 无video_id"); return None

    # 2. 提取真实video_id
    real_vid = extract_real_video_id(video_id)
    print(f"   📝 原始ID: {video_id[:40]}...", flush=True)
    print(f"   📝 真实ID: {real_vid}", flush=True)
    print(f"   📝 TaskID: {task_id}", flush=True)

    # 3. 保存任务信息
    task_info = {
        "video_id": video_id,
        "real_video_id": real_vid,
        "task_id": task_id,
        "prompt": prompt,
        "created_at": time.time(),
        "output_path": output_path,
    }
    task_file = f"{OUT_DIR}/.video_task_{os.path.basename(output_path).replace('.mp4','')}.json"
    json.dump(task_info, open(task_file, "w"), ensure_ascii=False)
    print(f"   📝 保存: {task_file}", flush=True)

    # 4. 轮询CDN（用真实video_id）
    cdn_url = f"https://platform-outputs.agnes-ai.space/videos/{real_vid}.mp4"
    print(f"   ⏳ 等待视频生成（最长{max_wait//60}分钟）...", flush=True)
    print(f"   🔗 CDN: {cdn_url}", flush=True)
    
    start = time.time()
    last_report = 0

    while time.time() - start < max_wait:
        elapsed = int(time.time() - start)

        if elapsed - last_report >= 30:
            print(f"   ⏳ 已等待{elapsed}s...", flush=True)
            last_report = elapsed

        try:
            r = requests.get(cdn_url, timeout=15)
            if r.status_code == 200 and len(r.content) > 1024:
                with open(output_path, "wb") as f:
                    f.write(r.content)
                size_mb = len(r.content) / 1024 / 1024
                print(f"   ✅ 完成! ({elapsed}s, {size_mb:.1f}MB)", flush=True)
                print(f"   📄 {output_path}", flush=True)
                os.remove(task_file)
                return output_path
        except:
            pass

        time.sleep(10)

    print(f"   ⏰ 等待超时({max_wait//60}分钟)")
    print(f"   稍后运行: python check_video_v2.py {task_file}")
    return task_file


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python agnes-video-v3.py \"提示词\" [输出路径] [时长秒] [尺寸]")
        sys.exit(1)
    prompt = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else None
    duration = int(sys.argv[3]) if len(sys.argv) > 3 else 5
    size = sys.argv[4] if len(sys.argv) > 4 else "1024x1024"
    result = generate_video(prompt, out, duration, size)
    if result:
        print(f"📄 {result}")
