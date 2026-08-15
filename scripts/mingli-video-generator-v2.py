#!/usr/bin/env python3
"""
曾国藩短视频生成器 v2 · 字幕优化版
改进：底部字幕条 + 逐字渐显 + 标准中文字幕规格
"""

import json, time, os, subprocess, tempfile, base64
try:
    from moviepy import *
    HAS_MOVIEPY = True
except ImportError:
    HAS_MOVIEPY = False; exit("需要安装 moviepy")

W, H = 720, 1280
FPS = 24
FONT_BOLD = "C:/Windows/Fonts/msyhbd.ttc"
FONT = "C:/Windows/Fonts/msyh.ttc"

# 配色方案
C_GOLD = "#F5A623"
C_WHITE = "#FFFFFF"
C_GRAY = "#AAAAAA"
C_DARK = (26,26,46)
C_BG = (13,13,26)

def gen_images():
    """Seedream 5.0 Pro (火山引擎) 生图"""
    KEY = "ark-0cb603fe-1016-49f6-99c0-42e184042243-dcf13"
    MODEL = "doubao-seedream-5-0-pro-260628"
    prompts = [
        "中国古代军营帐篷，晨雾蒙蒙，篝火余烬，朴素的布阵，历史纪录片感，实景摄影风格",
        "中国传统书房，书架上摆满古籍线装书，书桌上笔墨纸砚，温暖烛光，文化气息浓郁，实景摄影风格",
        "毛笔在宣纸上书写古文的特写镜头，墨迹未干，自然光，传统文化艺术美感，实景摄影风格"
    ]
    img_dir = tempfile.mkdtemp(); images = []
    for i, prompt in enumerate(prompts):
        payload = json.dumps({"model":MODEL,"prompt":prompt,"size":"1024x1024","n":1,"response_format":"b64_json"})
        r = subprocess.run(["curl","-s","--max-time","120",
            "https://ark.cn-beijing.volces.com/api/v3/images/generations",
            "-H","Content-Type: application/json",
            "-H",f"Authorization: Bearer {KEY}",
            "-d",payload], capture_output=True, text=True, timeout=130)
        data = json.loads(r.stdout)
        if "data" in data and data["data"]:
            path = os.path.join(img_dir,f"bg_{i+1}.png")
            with open(path,"wb") as f: f.write(base64.b64decode(data["data"][0]["b64_json"]))
            images.append(path); print(f"图{i+1} ✅",end=" ",flush=True)
        else: print(f"图{i+1} ❌",end=" ",flush=True)
    print()
    return images

def gen_tts(output_path):
    text = "曾国藩考了七次才中秀才。后来成了清朝最有权势的人。他怎么做到的？就靠三个字。耐烦。一件事做不好就做十遍。结硬寨，打呆仗。识人。看小事，吃饭的样子里藏着品性。自省。写日记写了三十年，只给自己看。不是天才，就走自己的路。关注我，每天一个传统文化视角。"
    subprocess.run(["edge-tts","--voice","zh-CN-YunxiNeural","--text",text,
                    "--write-media",output_path], capture_output=True, timeout=30)
    return os.path.exists(output_path)

def make_subtitle_bar(text, duration, y_offset=0, font_size=40, color=(255,255,255)):
    """底部字幕条：半透明黑底 + 白色文字 + 描边"""
    bar_h = 120
    bar = ColorClip(size=(W, bar_h), color=(0,0,0)).with_opacity(0.55).with_duration(duration)
    bar = bar.with_position(("center", H - bar_h - 60 + y_offset))
    
    txt = TextClip(
        text=text, font=FONT_BOLD, font_size=font_size, color=color,
        text_align="center", stroke_color="black", stroke_width=3
    ).with_position(("center", H - bar_h - 60 + y_offset + (bar_h - font_size)//2)).with_duration(duration)
    
    return [bar, txt]

def make_title_center(text, duration, font_size=56, color=(245,166,35)):
    """居中大字标题"""
    return TextClip(
        text=text, font=FONT_BOLD, font_size=font_size, color=color,
        text_align="center", stroke_color="black", stroke_width=4
    ).with_position(("center", H//2 - 40)).with_duration(duration)

def compose_video_v2(images, audio_path, output_path):
    clips = []
    
    # ── 1. 免责片头 (0-3s) ──
    bg = ColorClip(size=(W,H), color=(26,26,46)).with_duration(3)
    txt = TextClip(
        text="传统文化爱好者的观察分享\n非科学结论",
        font=FONT, font_size=24, color=(102,102,102), text_align="center"
    ).with_position(("center","center")).with_duration(3)
    clips.append(CompositeVideoClip([bg, txt]).with_duration(3))
    
    # ── 2. 钩子标题 (3-10s) ──
    bg = ColorClip(size=(W,H), color=(13,13,26)).with_duration(7)
    t1 = TextClip(text="考了七次才中秀才", font=FONT_BOLD, font_size=56, color=(245,166,35),
                  text_align="center", stroke_color="black", stroke_width=4
                  ).with_position(("center", H//2 - 100)).with_duration(7)
    t2 = TextClip(text="后来成了清朝最有权势的人", font=FONT, font_size=34, color=(255,255,255),
                  text_align="center", stroke_color="black", stroke_width=2
                  ).with_position(("center", H//2 + 20)).with_duration(7)
    sub = make_subtitle_bar("曾国藩考了七次才中秀才。后来成了清朝最有权势的人。", 7)
    clips.append(CompositeVideoClip([bg, t1, t2] + sub).with_duration(7).with_effects([vfx.FadeIn(0.5)]))
    
    # ── 3. "就靠三个字" (10-12s) ──
    bg = ColorClip(size=(W,H), color=(13,13,26)).with_duration(2)
    t = make_title_center("就靠三个字", 2, 48, C_GOLD)
    sub = make_subtitle_bar("他怎么做到的？就靠三个字。", 2)
    clips.append(CompositeVideoClip([bg, t] + sub).with_duration(2))
    
    # ── 4. 三个金句 (12-24s, 每个4s) ──
    golden = [
        ("耐烦", "一件事做不好就做十遍", "结硬寨 · 打呆仗",
         "耐烦。一件事做不好就做十遍。结硬寨，打呆仗。"),
        ("识人", "看小事，不看大话", "饮食之节 可以观人",
         "识人。看小事，吃饭的样子里藏着品性。"),
        ("自省", "三十年，只给自己看", "不是写给谁看 是真面对自己",
         "自省。写日记写了三十年，只给自己看。"),
    ]
    
    for i, (title, sub_title, note, voice_text) in enumerate(golden):
        if i < len(images):
            img = (ImageClip(images[i]).resized(height=H)
                   .with_position(("center","center"))
                   .cropped(x1=0, y1=0, width=W, height=H).with_duration(4))
        else:
            img = ColorClip(size=(W,H), color=(30,20,15)).with_duration(4)
        overlay = ColorClip(size=(W,H), color=(0,0,0)).with_opacity(0.3).with_duration(4)
        
        # 大字（居中靠上）
        t1 = TextClip(text=title, font=FONT_BOLD, font_size=72, color=(245,166,35),
                      text_align="center", stroke_color="black", stroke_width=5
                      ).with_position(("center", H//2 - 120)).with_duration(4)
        # 副标题
        t2 = TextClip(text=sub_title, font=FONT, font_size=30, color=(255,255,255),
                      text_align="center", stroke_color="black", stroke_width=2
                      ).with_position(("center", H//2 + 10)).with_duration(4)
        # 注释
        t3 = TextClip(text=note, font=FONT, font_size=20, color=(170,170,170),
                      text_align="center").with_position(("center", H//2 + 80)).with_duration(4)
        # 底部字幕条
        sub = make_subtitle_bar(voice_text, 4)
        
        clip = CompositeVideoClip([img, overlay, t1, t2, t3] + sub).with_duration(4)
        clip = clip.with_effects([vfx.FadeIn(0.3)])
        clips.append(clip)
    
    # ── 5. 收尾 (24-27s) ──
    bg = ColorClip(size=(W,H), color=(13,13,26)).with_duration(3)
    t1 = make_title_center("不是天才就走自己的路", 3, 48, C_GOLD)
    t2 = TextClip(text="关注我 · 每天一个传统文化视角", font=FONT, font_size=22, color=(170,170,170),
                  text_align="center").with_position(("center", H//2 + 60)).with_duration(3)
    sub = make_subtitle_bar("不是天才，就走自己的路。关注我，每天一个传统文化视角。", 3)
    clips.append(CompositeVideoClip([bg, t1, t2] + sub).with_duration(3).with_effects([vfx.FadeIn(0.5)]))
    
    # ── 合成 ──
    final = concatenate_videoclips(clips, method="compose")
    if os.path.exists(audio_path):
        final = final.with_audio(AudioFileClip(audio_path))
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    final.write_videofile(output_path, fps=FPS, codec="libx264", audio_codec="aac",
                          bitrate="3000k", threads=2, preset="fast")
    print(f"\n✅ 视频已生成：{output_path}")
    return output_path


if __name__ == "__main__":
    print("="*50)
    print("曾国藩短视频生成器 v2 · 字幕优化版")
    print("="*50)
    
    print("\n📸 生成3张配图...")
    images = gen_images()
    
    print("\n🔊 生成配音...")
    audio_path = "/tmp/zeng_guofan_audio_v2.mp3"
    gen_tts(audio_path)
    
    print("\n🎬 MoviePy合成...")
    output = "E:/课程/视频输出/曾国藩_短视频_v2.mp4"
    compose_video_v2(images, audio_path, output)
