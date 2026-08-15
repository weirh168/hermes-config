#!/usr/bin/env python3
"""视频合成：配图+TTS → 30秒风水短视频"""
import subprocess, os, json
from PIL import Image, ImageDraw, ImageFont

INPUT_DIR = "/tmp/fengshui_video"
OUTPUT = "/tmp/fengshui_30s.mp4"

# 配图时长分配（秒）
TIMELINE = {
    "hook": 3,
    "title_card": 3,
    "explain": 5,
    "compare_bad": 4,
    "compare_good": 4,
    "solution": 7,
    "ending": 4,
}
TOTAL = sum(TIMELINE.values())  # 30s

def add_watermark(img_path):
    """右下角加 @荣浩说易"""
    img = Image.open(img_path).convert("RGBA")
    w, h = img.size
    ov = Image.new("RGBA", img.size, (0,0,0,0))
    d = ImageDraw.Draw(ov)
    # 字体
    for fp in [
        os.path.expanduser("~/.fonts/msyh.ttc"),
        os.path.expanduser("~/.fonts/simhei.ttf"),
    ]:
        if os.path.exists(fp):
            f = ImageFont.truetype(fp, int(w*0.045))
            break
    else:
        f = ImageFont.load_default()
    text = "@荣浩说易"
    bb = d.textbbox((0,0), text, font=f)
    tw, th = bb[2]-bb[0], bb[3]-bb[1]
    m = int(w*0.04)
    x, y = w - tw - m, h - th - m
    d.text((x+2, y+2), text, font=f, fill=(0,0,0,160))
    d.text((x, y), text, font=f, fill=(255,255,255,230))
    Image.alpha_composite(img, ov).convert("RGB").save(img_path, quality=95)

# 给所有图片加水印
print("🏷️ 添加水印...")
for name in TIMELINE:
    path = f"{INPUT_DIR}/{name}.jpg"
    if os.path.exists(path):
        add_watermark(path)

# 生成 ffmpeg 拼接命令
# 方案：每张图按指定时长展示，最后合成一条视频
print("🎬 合成视频...")
ffmpeg_cmd = ["ffmpeg", "-y"]

# 为每个片段生成对应的视频段
concat_file = f"{INPUT_DIR}/concat_list.txt"
with open(concat_file, "w") as f:
    for name, duration in TIMELINE.items():
        img_path = f"{INPUT_DIR}/{name}.jpg"
        if os.path.exists(img_path):
            # 每张图转成指定时长的视频段
            seg_path = f"{INPUT_DIR}/{name}.ts"
            subprocess.run([
                "ffmpeg", "-y",
                "-loop", "1",
                "-i", img_path,
                "-c:v", "libx264",
                "-t", str(duration),
                "-pix_fmt", "yuv420p",
                "-vf", f"scale=1080:1080,setsar=1,fps=30",
                "-b:v", "2M",
                seg_path
            ], capture_output=True)
            f.write(f"file '{name}.ts'\n")

# 拼接所有视频段
subprocess.run([
    "ffmpeg", "-y",
    "-f", "concat",
    "-safe", "0",
    "-i", concat_file,
    "-c:v", "libx264",
    "-pix_fmt", "yuv420p",
    "-b:v", "2M",
    OUTPUT
], capture_output=True)

# 如果有TTS音频，合成到视频
audio_path = f"{INPUT_DIR}/narration.mp3"
if os.path.exists(audio_path) and os.path.getsize(audio_path) > 1000:
    final = OUTPUT.replace(".mp4", "_with_audio.mp4")
    subprocess.run([
        "ffmpeg", "-y",
        "-i", OUTPUT,
        "-i", audio_path,
        "-c:v", "copy",
        "-c:a", "aac",
        "-shortest",
        final
    ], capture_output=True)
    os.rename(final, OUTPUT)

print(f"✅ 视频生成完成: {OUTPUT}")
print(f"   时长: {TOTAL}s | 大小: {os.path.getsize(OUTPUT)//1024}KB")
