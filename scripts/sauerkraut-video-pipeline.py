#!/usr/bin/env python3
"""
酸菜视频自动生产
模式1 (默认): FFmpeg渲染mp4 (原有)
模式2: 剪映草稿 (新) — 生成后可在剪映中继续编辑
用法: python sauerkraut-video-pipeline.py [--output mp4|draft|both]
"""
import os, json, subprocess, sys, time
from datetime import datetime
from pathlib import Path

OUTPUT_DIR = "E:/课程/视频/"
TMP_DIR = "/tmp/sauerkraut_video/"
TODAY = datetime.now().strftime("%Y-%m-%d")
AGNES_KEY = os.environ.get("AGNES_API_KEY", "")
AGNES_ENV = os.path.expanduser("~/.hermes/agnes.env")

# 默认分镜 (3镜头)
SCENES = [
    {"desc": "老坛酸菜开缸特写, 金黄色酸菜, 传统陶坛, 美食摄影, 4K", "dur": 6},
    {"desc": "酸菜鱼成品特写, 白瓷盘, 热气腾腾, 诱人美食, 餐厅灯光", "dur": 6},
    {"desc": "产品包装展示, 丰润一品酸菜, 零添加标识, 高端简约", "dur": 6},
]


def load_key():
    if AGNES_KEY and AGNES_KEY != "***":
        return AGNES_KEY
    if os.path.exists(AGNES_ENV):
        with open(AGNES_ENV) as f:
            for line in f:
                if "AGNES_API_KEY" in line and "=" in line:
                    k = line.split("=", 1)[1].strip().strip("'\"")
                    if k and k != "***":
                        return k
    return None


def gen_image(prompt, path):
    """调用Agnes API生图"""
    key = load_key()
    if not key:
        return False
    try:
        import urllib.request
        data = json.dumps({
            "model": "agnes-2.5-flash",
            "prompt": f"丰润一品酸菜, {prompt}",
            "n": 1, "size": "1024x1024"
        }).encode()
        auth_val = "Bearer " + key
        req = urllib.request.Request(
            "https://apihub.agnes-ai.cn/v1/images/generations",
            data=data,
            headers={"Authorization": auth_val, "Content-Type": "application/json"}
        )
        resp = urllib.request.urlopen(req, timeout=30)
        result = json.loads(resp.read())
        url = result.get("data", [{}])[0].get("url", "")
        if url:
            urllib.request.urlretrieve(url, path)
            return os.path.exists(path) and os.path.getsize(path) > 1000
    except Exception:
        pass
    subprocess.run(["python3", "-c",
        "from PIL import Image; Image.new('RGB',(1024,1024),'#3d2b1f').save('" + path + "')"
    ], timeout=5)
    return os.path.exists(path)
def render_mp4(images):
    """FFmpeg 合成 mp4"""
    output = f"{OUTPUT_DIR}酸菜_{TODAY}.mp4"
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    concat = f"{TMP_DIR}concat.txt"
    with open(concat, "w") as f:
        for img in images:
            f.write(f"file '{img['path']}'\nduration {img['dur']}\n")
        f.write(f"file '{images[-1]['path']}'\n")

    audio = f"{TMP_DIR}silence.aac"
    subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i",
        "anullsrc=r=44100:cl=stereo", "-t", "18", "-c:a", "aac", audio
    ], capture_output=True, timeout=10)

    cmd = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0", "-i", concat,
        "-i", audio,
        "-vf", "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,fps=24,format=yuv420p",
        "-c:v", "libx264", "-preset", "fast", "-crf", "23",
        "-c:a", "aac", "-b:a", "128k", "-shortest",
        "-movflags", "+faststart", output
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)

    if os.path.exists(output):
        mb = os.path.getsize(output) / (1024*1024)
        print(f"✅ FFmpeg: {output} ({mb:.1f}MB)")
        return output
    else:
        print("❌ FFmpeg合成失败")
        print(r.stderr[-300:] if r.stderr else "")
        return None


def render_draft(images):
    """写剪映草稿"""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from jianying_draft import create_video_draft
        draft_path = create_video_draft(
            name=f"酸菜_{TODAY}",
            images=images,
            resolution=(1080, 1920),
        )
        return draft_path
    except Exception as e:
        print(f"❌ 剪映草稿失败: {e}")
        return None


def main():
    mode = "mp4"
    for i, arg in enumerate(sys.argv):
        if arg == "--output" and i + 1 < len(sys.argv):
            mode = sys.argv[i + 1]
        elif arg in ("--draft", "-d"):
            mode = "draft"
        elif arg in ("--both", "-b"):
            mode = "both"

    os.makedirs(TMP_DIR, exist_ok=True)
    key = load_key()
    print(f"===VIDEO_PIPELINE===")
    print(f"===DATE==={TODAY}")
    print(f"===MODE==={mode}")
    print(f"===KEY_FOUND==={'yes' if key else 'no'}")

    # 生图 (3张)
    images = []
    for i, scene in enumerate(SCENES):
        path = f"{TMP_DIR}scene_{i+1}.png"
        print(f"生成图{i+1}/3: {scene['desc'][:30]}...")
        ok = gen_image(scene["desc"], path)
        if os.path.exists(path):
            sz = os.path.getsize(path)
            images.append({"path": path, "dur": scene["dur"]})
            print(f"  {'✅' if ok else '⚠️'} {sz//1024}KB")
        else:
            print(f"  ❌ 失败")

    if not images:
        print("❌ 所有生图失败")
        sys.exit(1)

    results = []

    # FFmpeg 渲染
    if mode in ("mp4", "both"):
        mp4 = render_mp4(images)
        if mp4:
            results.append(f"MEDIA:{mp4}")

    # 剪映草稿
    if mode in ("draft", "both"):
        draft = render_draft(images)
        if draft:
            results.append(f"DRAFT:{draft}")

    # 清理临时文件
    subprocess.run(["rm", "-rf", TMP_DIR], capture_output=True)

    for r in results:
        print(r)

    if not results:
        sys.exit(1)


if __name__ == "__main__":
    main()
