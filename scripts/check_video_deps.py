#!/usr/bin/env python3
"""检查视频流水线所有依赖"""
import importlib, subprocess, sys

deps = [
    "moviepy", "edge_tts", "PIL", "requests", "json", "os", "subprocess"
]

ok, fail = 0, 0
for d in deps:
    try:
        importlib.import_module(d)
        print(f"  ✅ {d}")
        ok += 1
    except Exception as e:
        print(f"  ❌ {d}: {e}")
        fail += 1

# ffmpeg
r = subprocess.run(["ffmpeg", "-version"], capture_output=True, timeout=5)
if r.returncode == 0:
    ver = r.stdout.decode().split("\n")[0].split("Copyright")[0].strip()
    print(f"  ✅ ffmpeg ({ver})")
    ok += 1
else:
    print(f"  ❌ ffmpeg")
    fail += 1

# 输出目录
out = "E:/课程/视频输出"
if os.path.isdir(out):
    print(f"  ✅ 输出目录: {out}")
    ok += 1
else:
    print(f"  ⚠️ 输出目录不存在: {out}")
    fail += 1

# Pexels 连通性
try:
    r2 = requests.get(
        "https://api.pexels.com/v1/search?query=test&per_page=1",
        headers={"Authorization": "WUWkw9CzQmkeWLk22QFStfAsRF8Zms0mc6DQob4KNbmR7CGaL7QTllmE"},
        timeout=5
    )
    if r2.status_code == 200:
        print(f"  ✅ Pexels API 连通")
        ok += 1
    else:
        print(f"  ❌ Pexels API: {r2.status_code}")
        fail += 1
except Exception as e:
    print(f"  ❌ Pexels API: {e}")
    fail += 1

print(f"\n结果: {ok}/{ok+fail} 通过")
sys.exit(0 if fail == 0 else 1)
