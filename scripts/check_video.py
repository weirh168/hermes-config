#!/usr/bin/env python3
"""
检查之前提交的视频任务是否已完成
用法: python check_video.py <task_file.json>
      python check_video.py --all  (检查所有待处理任务)
"""
import sys, os, json, time, requests, base64, glob
from pathlib import Path

OUT_DIR = "F:/风水/采集图片/ai_generated"

def check_task(task_file):
    """检查单个视频任务"""
    if not os.path.exists(task_file):
        print(f"❌ 任务文件不存在: {task_file}")
        return False

    task = json.load(open(task_file))
    video_id = task.get("video_id", "")
    output_path = task.get("output_path", "")
    prompt = task.get("prompt", "?")
    created = task.get("created_at", 0)
    elapsed = int(time.time() - created)

    print(f"📋 任务: {os.path.basename(task_file)}")
    print(f"   提示词: {prompt[:40]}...")
    print(f"   提交时间: {elapsed//60}分{elapsed%60}秒前")

    if output_path and os.path.exists(output_path):
        size = os.path.getsize(output_path) / 1024 / 1024
        print(f"   ✅ 已下载: {output_path} ({size:.1f}MB)")
        return True

    # 尝试下载
    key = ""
    b64 = "C:/Users/P15/AppData/Local/hermes/.agnes_key_b64"
    if os.path.exists(b64):
        import base64 as b64mod
        key = b64mod.b64decode(open(b64).read().strip()).decode()

    url = f"https://platform-outputs.agnes-ai.space/videos/{video_id}.mp4"
    try:
        r = requests.get(url, timeout=15)
        if r.status_code == 200 and len(r.content) > 1024:
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, "wb") as f:
                f.write(r.content)
            size = len(r.content) / 1024 / 1024
            print(f"   ✅ 下载成功! ({size:.1f}MB)")
            print(f"   📄 {output_path}")
            return True
        else:
            print(f"   ⏳ 未就绪 (HTTP {r.status_code})")
    except Exception as e:
        print(f"   ⏳ 暂时无法下载: {str(e)[:40]}")

    return False

if __name__ == "__main__":
    if len(sys.argv) < 2 or "--all" in sys.argv:
        tasks = glob.glob(f"{OUT_DIR}/.video_task_*.json")
        if not tasks:
            print("没有待处理的视频任务")
            sys.exit(0)
        for t in tasks:
            print()
            check_task(t)
        print()
        print(f"共 {len(tasks)} 个任务")
    else:
        check_task(sys.argv[1])
