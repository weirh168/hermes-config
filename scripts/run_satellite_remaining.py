#!/usr/bin/env python3
"""顺序执行卫星图寻龙剩余的转录"""
import subprocess, os, time

SCRIPT = "C:/Users/P15/AppData/Local/hermes/scripts/video_transcribe.py"
BASE = "F:/风水/益风/（新)许联斌卫星图寻龙点穴10大技巧"

os.environ["PATH"] = f"C:/Users/P15/AppData/Local/hermes/profiles/fengshui/home/bin:{os.environ.get('PATH','')}"

# 按文件名排序
videos = sorted([f for f in os.listdir(BASE) if f.endswith(".mp4")])
total = len(videos)
done = 0

for i, v in enumerate(videos, 1):
    txt = v.replace(".mp4", ".txt")
    txt_path = os.path.join(BASE, txt)
    
    if os.path.exists(txt_path) and os.path.getsize(txt_path) > 1000:
        print(f"[{i}/{total}] ⏭ 已有: {v}")
        done += 1
        continue
    
    video_path = os.path.join(BASE, v)
    print(f"[{i}/{total}] 🎬 开始: {v}")
    t0 = time.time()
    
    r = subprocess.run(
        ["python3", SCRIPT, video_path],
        capture_output=True, text=True, timeout=3600
    )
    
    elapsed = time.time() - t0
    result = r.stdout.strip().split("\n")[-1] if r.stdout else "?"
    print(f"[{i}/{total}] ✅ 完成 ({elapsed/60:.1f}分): {result}")
    
    if i < total:
        print(f"  休息30秒...")
        time.sleep(30)

print(f"\n🎉 完成！{done}/{total} 已有 + {total-done} 新增")
