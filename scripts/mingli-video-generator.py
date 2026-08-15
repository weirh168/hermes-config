#!/usr/bin/env python3
"""
曾国藩短视频生成器
基于 sauerkraut golden-sentence-video.py 模板改造
结构：3s免责 → 7s钩子 → 4s×3金句(耐烦/识人/自省) → 5s收尾 = 27s
"""

import json, time, os, subprocess, tempfile

# 把 MoviePy 导入放顶层
try:
    from moviepy import *
    HAS_MOVIEPY = True
except ImportError:
    HAS_MOVIEPY = False

W, H = 720, 1280  # 9:16竖屏
FPS = 24
FONT_BOLD = "C:/Windows/Fonts/msyhbd.ttc"
FONT = "C:/Windows/Fonts/msyh.ttc"

# === 1. 用通义万相生成3张配图 ===
def gen_images():
    KEY = "sk-ws-H.REHYMEE.lS6h.MEYCIQCyz-YkIxMAcmZKehxKziYOT2WSW2rMtMkkeA0br3_BIgIhAIYjGeGGmNAPAiPOcsR4FgsvpgJ2NNx93_Cj4z3o7CRh"
    prompts = [
        "Realistic ancient Chinese military camp with simple tents and soldiers, foggy morning, cinematic lighting, historical documentary style, 9:16 vertical. No text.",
        "Traditional Chinese study room with scroll paintings, ink brush and tea set on wooden desk, warm candlelight, scholarly atmosphere, 9:16 vertical. No text.",
        "Close-up of ancient Chinese calligraphy brush writing on rice paper, ink drops, warm natural light, elegant and artistic, 9:16 vertical. No text."
    ]
    img_dir = tempfile.mkdtemp()
    images = []
    for i, prompt in enumerate(prompts):
        payload = json.dumps({
            "model": "wanx2.1-t2i-turbo",
            "input": {"prompt": prompt},
            "parameters": {"size": "720*1280", "n": 1}
        })
        r = subprocess.run(["curl", "-s", "-X", "POST",
            "https://dashscope.aliyuncs.com/api/v1/services/aigc/text2image/image-synthesis",
            "-H", "Content-Type: application/json",
            "-H", f"Authorization: Bearer {KEY}",
            "-H", "X-DashScope-Async: enable",
            "-d", payload], capture_output=True, text=True, timeout=15)
        data = json.loads(r.stdout)
        task_id = data.get("output", {}).get("task_id", "")
        if not task_id:
            print(f"图{i+1} 生成失败：{json.dumps(data, ensure_ascii=False)[:100]}")
            continue
        print(f"图{i+1} 任务: {task_id}", end=" ", flush=True)
        for _ in range(20):
            time.sleep(3)
            r2 = subprocess.run(["curl", "-s", f"https://dashscope.aliyuncs.com/api/v1/tasks/{task_id}",
                "-H", f"Authorization: Bearer {KEY}"], capture_output=True, text=True, timeout=10)
            d2 = json.loads(r2.stdout)
            if d2.get("output", {}).get("task_status") == "SUCCEEDED":
                url = d2["output"]["results"][0]["url"]
                path = os.path.join(img_dir, f"bg_{i+1}.png")
                subprocess.run(["curl", "-s", "-o", path, url], timeout=30)
                images.append(path)
                print(f"✅ {os.path.getsize(path)} bytes")
                break
            elif d2.get("output", {}).get("task_status") == "FAILED":
                print("❌")
                break
            print(".", end="", flush=True)
    return images

# === 2. 用通义千问生成配音文本（TTS）===
def gen_voiceover():
    """生成配音文本，后续可接TTS"""
    script = [
        (3, "曾国藩考了七次才中秀才。后来成了清朝最有权势的人。他怎么做到的？"),
        (9, "就靠三个字。"),
        (13, "耐烦。一件事做不好就做十遍。结硬寨，打呆仗。"),
        (17, "识人。看小事，吃饭的样子里藏着品性。"),
        (21, "自省。写日记写了三十年，只给自己看。"),
        (25, "不是天才，就走自己的路。关注我，每天一个传统文化视角。"),
    ]
    return script

# === 3. 生成配音文件（edge-tts）===
def gen_tts(script, output_path):
    """使用edge-tts生成配音"""
    text = " ".join([s[1] for s in script])
    subprocess.run(["edge-tts", "--voice", "zh-CN-YunxiNeural", 
                    "--text", text, "--write-media", output_path],
                   capture_output=True, timeout=30)
    return os.path.exists(output_path)

# === 4. MoviePy合成视频 ===
def compose_video(images, audio_path, output_path):
    
    clips = []
    
    # 免责片头 (0-3s)
    disclaimer_bg = ColorClip(size=(W, H), color=(20, 20, 20)).with_duration(3)
    disclaimer_txt = TextClip(
        text="传统文化爱好者的观察分享\n非科学结论",
        font=FONT, font_size=22, color="#888888", text_align="center"
    ).with_position(("center", "center")).with_duration(3)
    disclaimer = CompositeVideoClip([disclaimer_bg, disclaimer_txt]).with_duration(3)
    clips.append(disclaimer)
    
    # 钩子片段 (3-12s)
    hook_bg = ColorClip(size=(W, H), color=(10, 10, 15)).with_duration(9)
    hook_title = TextClip(
        text="考了七次才中秀才",
        font=FONT_BOLD, font_size=52, color="#F5A623", text_align="center"
    ).with_position(("center", H//2 - 80)).with_duration(9)
    hook_sub = TextClip(
        text="后来成了清朝最有权势的人",
        font=FONT, font_size=32, color="#FFFFFF", text_align="center"
    ).with_position(("center", H//2 + 30)).with_duration(9)
    hook = CompositeVideoClip([hook_bg, hook_title, hook_sub]).with_duration(9).with_effects([vfx.FadeIn(0.5)])
    clips.append(hook)
    
    # 三个金句片段 (12-24s, 每个4s)
    golden = [
        ("耐烦", "一件事做不好就做十遍", "结硬寨 · 打呆仗"),
        ("识人", "看小事，不看大话", "饮食之节 可以观人"),
        ("自省", "三十年，只给自己看", "不是写给谁看 是真面对自己"),
    ]
    
    for i, (title, sub, note) in enumerate(golden):
        if i < len(images):
            bg = (ImageClip(images[i]).resized(height=H)
                  .with_position(("center", "center"))
                  .cropped(x1=0, y1=0, width=W, height=H).with_duration(4))
        else:
            bg = ColorClip(size=(W, H), color=(30, 20, 15)).with_duration(4)
        overlay = ColorClip(size=(W, H), color=(0, 0, 0)).with_opacity(0.35).with_duration(4)
        t1 = TextClip(text=title, font=FONT_BOLD, font_size=64, color="#F5A623",
                      text_align="center", stroke_color="black", stroke_width=3
                      ).with_position(("center", H//2 - 100)).with_duration(4)
        t2 = TextClip(text=sub, font=FONT, font_size=30, color="#FFFFFF",
                      text_align="center", stroke_color="black", stroke_width=2
                      ).with_position(("center", H//2 + 20)).with_duration(4)
        t3 = TextClip(text=note, font=FONT, font_size=20, color="#AAAAAA",
                      text_align="center").with_position(("center", H//2 + 100)).with_duration(4)
        clip = CompositeVideoClip([bg, overlay, t1, t2, t3]).with_duration(4).with_effects([vfx.FadeIn(0.3)])
        clips.append(clip)
    
    # 收尾 (24-27s)
    end_bg = ColorClip(size=(W, H), color=(10, 10, 15)).with_duration(3)
    end_text = TextClip(
        text="不是天才就走自己的路",
        font=FONT_BOLD, font_size=44, color="#F5A623", text_align="center"
    ).with_position(("center", H//2 - 30)).with_duration(3)
    end_sub = TextClip(
        text="关注我 · 每天一个传统文化视角",
        font=FONT, font_size=22, color="#CCCCCC", text_align="center"
    ).with_position(("center", H//2 + 60)).with_duration(3)
    end = CompositeVideoClip([end_bg, end_text, end_sub]).with_duration(3).with_effects([vfx.FadeIn(0.5)])
    clips.append(end)
    
    # 合成
    final = concatenate_videoclips(clips, method="compose")
    
    # 添加配音
    if os.path.exists(audio_path):
        audio = AudioFileClip(audio_path)
        final = final.with_audio(audio)
    
    # 输出
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    final.write_videofile(output_path, fps=FPS, codec="libx264", audio_codec="aac",
                          bitrate="2500k", threads=2, preset="fast")
    print(f"\n✅ 视频已生成：{output_path}")
    return output_path


# === 主流程 ===
if __name__ == "__main__":
    print("=" * 50)
    print("曾国藩短视频生成器")
    print("=" * 50)
    
    # 1. 生成配图
    print("\n📸 生成3张配图...")
    images = gen_images()
    print(f"   共{len(images)}张配图\n")
    
    # 2. 生成配音
    print("🔊 生成配音...")
    audio_path = "/tmp/zeng_guofan_audio.mp3"
    script = gen_voiceover()
    tts_ok = gen_tts(script, audio_path)
    if tts_ok:
        print(f"   配音已生成：{audio_path}\n")
    else:
        print("   ⚠️ 配音生成失败，生成无声版本\n")
        audio_path = None
    
    # 3. MoviePy合成
    print("🎬 MoviePy合成视频...")
    output = "E:/课程/视频输出/曾国藩_短视频_测试.mp4"
    compose_video(images, audio_path, output)
