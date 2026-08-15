#!/usr/bin/env python3
"""顺序执行剩余的转录任务，每次只跑一个，不抢CPU"""
import subprocess, sys, os, time

SCRIPT = "C:/Users/P15/AppData/Local/hermes/scripts/video_transcribe.py"

# 剩余视频（按大小从小到大排，小的先跑）
tasks = [
    # 地理小卷 剩余3节
    "F:/风水/益风/【23】许联斌《地理小卷》 四节课/《地理小卷》 第二节课.mp4",
    "F:/风水/益风/【23】许联斌《地理小卷》 四节课/《地理小卷》 第三节课.mp4",
    "F:/风水/益风/【23】许联斌《地理小卷》 四节课/《地理小卷》 第四节课.mp4",
    # 卫星图寻龙 剩余6节（不含已完成的001,002）
    "F:/风水/益风/（新）许联斌卫星图寻龙点穴10大技巧/003、3.卫星图点穴案例教学（1）.mp4",
    "F:/风水/益风/（新）许联斌卫星图寻龙点穴10大技巧/004、4.卫星地图点穴教学（2）.mp4",
    "F:/风水/益风/（新）许联斌卫星图寻龙点穴10大技巧/005、5.卫星图点穴案例教学（3）.mp4",
    "F:/风水/益风/（新）许联斌卫星图寻龙点穴10大技巧/006、6.卫星图点穴案例教学（4）.mp4",
    "F:/风水/益风/（新）许联斌卫星图寻龙点穴10大技巧/007、7.学员交流答疑课.mp4",
]

os.environ["PATH"] = f"C:/Users/P15/AppData/Local/hermes/profiles/fengshui/home/bin:{os.environ.get('PATH','')}"
total = len(tasks)

for i, video in enumerate(tasks, 1):
    if not os.path.exists(video):
        print(f"[{i}/{total}] ⏭ 跳过（不存在）: {os.path.basename(video)}")
        continue
    
    # 检查是否已处理
    txt = video.rsplit(".", 1)[0] + ".txt"
    if os.path.exists(txt) and os.path.getsize(txt) > 1000:
        print(f"[{i}/{total}] ⏭ 已存在: {os.path.basename(video)}")
        continue
    
    print(f"[{i}/{total}] 🎬 开始: {os.path.basename(video)}")
    t0 = time.time()
    
    r = subprocess.run(
        ["python3", SCRIPT, video],
        capture_output=True, text=True, timeout=3600
    )
    
    elapsed = time.time() - t0
    result = r.stdout.strip().split("\n")[-1] if r.stdout else "?"
    print(f"[{i}/{total}] ✅ 完成 ({elapsed/60:.1f}分): {result}")
    
    # 每完成一个休息30秒让CPU降温
    if i < total:
        print(f"  休息30秒...")
        time.sleep(30)

print("\n🎉 全部完成！")
