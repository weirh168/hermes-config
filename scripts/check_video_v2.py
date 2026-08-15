#!/usr/bin/env python3
"""检查视频任务状态（支持real_video_id格式）"""
import sys, os, json, requests

OUT_DIR = "F:/风水/采集图片/ai_generated"

def check_file(task_file):
    task = json.load(open(task_file))
    real_vid = task.get("real_video_id", "")
    vid = task.get("video_id", "")
    out = task.get("output_path", "")
    prompt = task.get("prompt", "?")[:40]

    print(f"📋 {os.path.basename(task_file)}")
    print(f"   提示词: {prompt}...")

    if out and os.path.exists(out) and os.path.getsize(out) > 1024:
        print(f"   ✅ 已存在: {out} ({os.path.getsize(out)//1024//1024}MB)")
        return True

    # 优先用real_video_id，回退原版
    candidates = [real_vid, vid]
    for cid in candidates:
        if not cid: continue
        url = f"https://platform-outputs.agnes-ai.space/videos/{cid}.mp4"
        try:
            r = requests.get(url, timeout=15)
            if r.status_code == 200 and len(r.content) > 1024:
                if out:
                    with open(out, "wb") as f:
                        f.write(r.content)
                    print(f"   ✅ 下载成功! ({(len(r.content)/1024/1024):.1f}MB)")
                    print(f"   📄 {out}")
                    os.remove(task_file)
                return True
        except:
            pass
    print(f"   ⏳ 未就绪")
    return False

if __name__ == "__main__":
    import glob
    tasks = glob.glob(f"{OUT_DIR}/.video_task_*.json")
    if not tasks:
        print("没有待处理的视频任务")
        sys.exit(0)
    ok = 0
    for t in tasks:
        if check_file(t): ok += 1
        print()
    print(f"共 {len(tasks)} 个任务, {ok} 个完成")
