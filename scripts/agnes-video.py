#!/usr/bin/env python3
"""
Agnes 视频生成 — 异步任务+轮询下载
用法: python agnes-video.py "提示词" [输出路径] [时长(秒)]

依赖: pip install requests (已安装)
"""
import sys, os, json, time, requests, base64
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

def generate_video(prompt, output_path=None, duration=5, max_wait=180):
    """提交视频任务→等待→下载（异步任务，长时间等待后检查CDN）"""
    key = get_key()
    if not key:
        print("❌ 无API Key"); return None
    if not output_path:
        import uuid
        output_path = f"{OUT_DIR}/video_{uuid.uuid4().hex[:8]}.mp4"

    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}

    # 提交任务
    print(f"🎬 提交视频任务...", flush=True)
    resp = requests.post(f"{API_BASE}/video/generations",
        headers=headers, json={
            "model": "agnes-video-v2.0",
            "prompt": prompt, "n": 1, "size": "1024x1024",
            "duration": duration
        }, timeout=60)

    if resp.status_code != 200:
        print(f"❌ 提交失败: {resp.text[:200]}"); return None

    data = resp.json()
    video_id = data.get("video_id", "")
    if not video_id:
        print(f"❌ 无video_id"); return None

    # 保存任务信息到文件（方便后续检查）
    task_info = {
        "video_id": video_id,
        "prompt": prompt,
        "created_at": time.time(),
        "output_path": output_path,
        "duration": duration,
    }
    task_file = f"{OUT_DIR}/.video_task_{os.path.basename(output_path).replace('.mp4','')}.json"
    json.dump(task_info, open(task_file, "w"), ensure_ascii=False)
    print(f"   📝 任务已保存: {task_file}", flush=True)

    print(f"   🆔 {video_id[:50]}...", flush=True)

    # 等待+重试下载
    cdn_urls = [
        f"https://platform-outputs.agnes-ai.space/videos/{video_id}.mp4",
    ]

    print(f"   ⏳ 等待视频生成（最长{max_wait}s）...", flush=True)
    start = time.time()
    while time.time() - start < max_wait:
        elapsed = int(time.time() - start)
        for url in cdn_urls:
            try:
                r = requests.get(url, timeout=15)
                if r.status_code == 200 and len(r.content) > 1024:
                    with open(output_path, "wb") as f:
                        f.write(r.content)
                    size_mb = len(r.content) / 1024 / 1024
                    print(f"   ✅ 完成! ({elapsed}s, {size_mb:.1f}MB)", flush=True)
                    print(f"   📄 {output_path}", flush=True)
                    return output_path
            except:
                continue
        time.sleep(15)

    print(f"   ⏰ 等待超时({max_wait}s)，任务仍在处理中")
    print(f"   稍后运行 check_video.py 检查: {task_file}")
    return task_file  # 返回task_file路径，方便后续检查

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python agnes-video.py \"提示词\" [输出路径] [时长秒]")
        sys.exit(1)

    prompt = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else None
    duration = int(sys.argv[3]) if len(sys.argv) > 3 else 5

    result = generate_video(prompt, out, duration)
    if result:
        print(f"📄 {result}")
