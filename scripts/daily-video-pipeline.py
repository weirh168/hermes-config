#!/usr/bin/env python3
"""
每日短视频自动生产流水线 v2 (含字幕)
用法:
  python daily-video-pipeline.py \
    --title "人生就像腌酸菜" \
    --narration "真正厉害的人..." \
    --scenes "老人开坛||酸菜特写||现代餐桌" \
    --output "命理短剧_20260721"

场景用 || 分隔，每个场景自动从 Pexels 搜图
"""
import sys, os, json, time, subprocess, textwrap, asyncio, base64, urllib.request
from datetime import datetime
from moviepy import (
    VideoClip, TextClip, CompositeVideoClip, ImageClip, 
    AudioFileClip, ColorClip, concatenate_videoclips, vfx
)
import edge_tts

# ===== 全局配置 =====
W, H = 720, 1280  # 竖屏短视频
TODAY = datetime.now().strftime("%Y-%m-%d")
OUTPUT_DIR = f"E:/课程/视频输出/{TODAY}"
FONT_PATH = "C:/Windows/Fonts/msyh.ttc"
FONT_PATH_BOLD = "C:/Windows/Fonts/msyhbd.ttc"

os.makedirs(OUTPUT_DIR, exist_ok=True)

# ===== API key 加载 =====
def _load_env_key(name):
    try:
        with open("C:/Users/P15/AppData/Local/hermes/.env") as f:
            for line in f:
                line = line.strip()
                if line.startswith(name + "="):
                    return line.split("=", 1)[1].strip().strip("\"'")
    except: pass
    return os.environ.get(name, "")

AGNES_KEY = _load_env_key("AGNES_API_KEY")
DASHSCOPE_KEY = _load_env_key("DASHSCOPE_API_KEY")


def ai_generate_image(scene_desc, index=0):
    """AI生图：优先通义万相(wan2.7-image)，备用Agnes"""
    ts = int(time.time())
    out_path = f"/tmp/aigen_{index}_{ts}.jpg"
    
    # 英文prompt（效果更好）
    prompt_map = {
        "ancient": f"Traditional Chinese painting style, {scene_desc}, ink wash, minimalist, elegant, high quality",
        "modern": f"Chinese style illustration, {scene_desc}, warm tones, cultural atmosphere, high detail",
    }
    prompt = f"Chinese culture themed illustration, {scene_desc}, traditional aesthetic, high quality, 720x1280 vertical"
    
    # — 方案A: Agnes (agnes-image-2.1-flash) 主线 —
    if AGNES_KEY:
        try:
            print(f"  🎨 Agnes生成中...")
            payload = json.dumps({
                "model": "agnes-image-2.1-flash",
                "prompt": prompt,
                "n": 1,
                "size": "720x1280",
                "quality": "standard",
            }).encode()
            req = urllib.request.Request(
                "https://apihub.agnes-ai.cn/v1/images/generations",
                data=payload, method="POST"
            )
            req.add_header("Content-Type", "application/json")
            req.add_header("Authorization", f"Bearer {AGNES_KEY}")
            
            resp = urllib.request.urlopen(req, timeout=60)
            result = json.loads(resp.read())
            img_data = result.get("data", [{}])[0]
            if "url" in img_data:
                img_url = img_data["url"]
                img_bin = urllib.request.urlopen(img_url, timeout=30).read()
                with open(out_path, "wb") as f:
                    f.write(img_bin)
                print(f"  ✅ Agnes: {len(img_bin)//1024}KB")
                return out_path
            elif "b64_json" in img_data:
                img_bin = base64.b64decode(img_data["b64_json"])
                with open(out_path, "wb") as f:
                    f.write(img_bin)
                print(f"  ✅ Agnes(base64): {len(img_bin)//1024}KB")
                return out_path
        except Exception as e:
            print(f"  ⚠️ Agnes失败: {e}")
    
    # — 方案B: 通义万相 (wan2.7-image) 备用 —
    if DASHSCOPE_KEY:
        try:
            print(f"  🎨 通义万相生成中...")
            payload = json.dumps({
                "model": "wan2.7-image",
                "input": {"prompt": prompt},
                "parameters": {"size": "720*1280", "n": 1},
            }).encode()
            req = urllib.request.Request(
                "https://dashscope.aliyuncs.com/api/v1/services/aigc/text2image/image-synthesis",
                data=payload, method="POST"
            )
            req.add_header("Content-Type", "application/json")
            req.add_header("Authorization", f"Bearer {DASHSCOPE_KEY}")
            
            resp = urllib.request.urlopen(req, timeout=60)
            result = json.loads(resp.read())
            task_id = result.get("output", {}).get("task_id", "")
            if task_id:
                for _ in range(30):
                    time.sleep(2)
                    q = urllib.request.Request(
                        f"https://dashscope.aliyuncs.com/api/v1/tasks/{task_id}",
                        headers={"Authorization": f"Bearer {DASHSCOPE_KEY}"}
                    )
                    qr = json.loads(urllib.request.urlopen(q, timeout=10).read())
                    status = qr.get("output", {}).get("task_status", "")
                    if status == "SUCCEEDED":
                        img_url = qr.get("output", {}).get("results", [{}])[0].get("url", "")
                        if img_url:
                            img_data = urllib.request.urlopen(img_url, timeout=30).read()
                            with open(out_path, "wb") as f:
                                f.write(img_data)
                            print(f"  ✅ 通义万相: {len(img_data)//1024}KB")
                            return out_path
                    elif status in ("FAILED", "CANCELED"):
                        break
        except Exception as e:
            print(f"  ⚠️ 通义万相失败: {e}")
    
    # — 方案C: 纯色兜底 —
    print(f"  ⚠️ AI生图失败，使用纯色背景")
    from PIL import Image, ImageDraw
    colors = [(20,30,50), (40,20,30), (20,40,30), (40,40,20)]
    c = colors[index % len(colors)]
    im = Image.new("RGB", (720, 1280), c)
    draw = ImageDraw.Draw(im)
    draw.text((360, 640), scene_desc[:20], fill=(180,180,180))
    im.save(out_path)
    return out_path


def verify_image_with_vision(image_path, scene_desc):
    """用视觉模型校验AI生图是否匹配场景描述"""
    if not DASHSCOPE_KEY:
        return True  # 无视觉API则跳过校验
    
    try:
        with open(image_path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode()
        
        vision_prompt = f"这张图片是否与以下描述相符？描述：{scene_desc}。请只回答'是'或'否'，并给出简短理由。"
        
        payload = json.dumps({
            "model": "qwen-vl-plus",
            "messages": [{"role": "user", "content": [
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
                {"type": "text", "text": vision_prompt}
            ]}],
            "max_tokens": 100,
        }).encode()
        
        req = urllib.request.Request(
            "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
            data=payload, method="POST"
        )
        req.add_header("Content-Type", "application/json")
        req.add_header("Authorization", f"Bearer {DASHSCOPE_KEY}")
        
        resp = urllib.request.urlopen(req, timeout=30)
        result = json.loads(resp.read())
        reply = result["choices"][0]["message"]["content"]
        
        # 解析结果
        is_match = reply.strip().startswith("是")
        print(f"  👁️ 视觉校验: {'✅ 匹配' if is_match else '❌ 不匹配'} | 模型: {reply[:80]}")
        return is_match
    except Exception as e:
        print(f"  ⚠️ 视觉校验异常: {e}（跳过校验）")
        return True


def parse_args():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--title", default="每日一悟", help="视频标题")
    ap.add_argument("--narration", default="", help="配音文案")
    ap.add_argument("--scenes", default="", help="场景描述, 用 || 分隔")
    ap.add_argument("--output", default=f"每日视频_{TODAY}", help="输出文件名(不含扩展名)")
    ap.add_argument("--lang", default="zh-CN-XiaoxiaoNeural", help="TTS 语音")
    ap.add_argument("--no-subs", action="store_true", help="跳过字幕")
    return ap.parse_args()



def gen_tts_with_subs(text, voice, audio_path, srt_path):
    """Edge TTS 生成配音 + 人工生成字幕"""
    print(f"  🎤 生成配音 ({len(text)}字)...")
    try:
        async def _do():
            communicate = edge_tts.Communicate(text, voice)
            with open(audio_path, "wb") as af:
                async for chunk in communicate.stream():
                    if chunk["type"] == "audio":
                        af.write(chunk["data"])
        asyncio.run(_do())
        
        audio_ok = os.path.exists(audio_path) and os.path.getsize(audio_path) > 1000
        if audio_ok:
            print(f"  ✅ 配音: {os.path.getsize(audio_path)//1024}KB")
        
        # 手动生成字幕 (不管TTS是否成功)
        import re
        dur = 0
        sentences = re.split(r'[。！？，、；：\n]', text)
        sentences = [s.strip() for s in sentences if len(s.strip()) > 2]
        if not sentences:
            sentences = [text]
        
        # 获取配音时长
        dur = 0
        try:
            from moviepy import AudioFileClip
            dur = AudioFileClip(audio_path).duration
        except:
            dur = len(text) * 0.2  # 约0.2秒/字
        
        chunk_dur = dur / max(len(sentences), 1)
        
        with open(srt_path, "w", encoding="utf-8") as f:
            for i, sent in enumerate(sentences):
                start = i * chunk_dur
                end = min((i + 1) * chunk_dur, dur)
                if start >= dur:
                    break
                f.write(f"{i+1}\n")
                f.write(f"{_srt_time(start)} --> {_srt_time(end)}\n")
                f.write(f"{sent}\n\n")
        
        srt_ok = os.path.exists(srt_path) and os.path.getsize(srt_path) > 50
        if srt_ok:
            subs_count = len(open(srt_path).read().strip().split("\n\n"))
            print(f"  ✅ 字幕: {subs_count}条")
        
        return audio_ok, srt_ok
    except Exception as e:
        print(f"  ❌ TTS/字幕失败: {e}")
        import traceback; traceback.print_exc()
        return False, False


def _srt_time(seconds):
    """秒 -> SRT 时间格式 HH:MM:SS,mmm"""
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds - int(seconds)) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def make_clip_from_image(img_path, duration, text_overlay=""):
    """单张图片 -> 视频片段 (带文字叠加)"""
    bg = (ImageClip(img_path)
          .resized(height=H)
          .with_position(("center", "center"))
          .cropped(x1=0, y1=0, width=W, height=H)
          .with_duration(duration))
    
    overlay = ColorClip(size=(W, H), color=(0, 0, 0)).with_opacity(0.2).with_duration(duration)
    clip = CompositeVideoClip([bg, overlay]).with_duration(duration)
    
    if text_overlay:
        txt = (TextClip(
            text=text_overlay,
            font=FONT_PATH,
            font_size=32,
            color="#FFFFFF",
            text_align="center",
            method="caption",
            size=(W - 80, None)
        ).with_position(("center", H - 250)).with_duration(duration))
        txt_bg = (ColorClip(
            size=(W, 100), color=(0, 0, 0)
        ).with_opacity(0.5)
          .with_position(("center", H - 300))
          .with_duration(duration))
        clip = CompositeVideoClip([clip, txt_bg, txt])
    
    return clip.with_effects([vfx.FadeIn(0.5), vfx.FadeOut(0.3)])


def burn_subtitles(video_path, srt_path):
    """用 ffmpeg 把字幕硬编码到视频"""
    tmp_path = video_path.replace(".mp4", "_subs.mp4")
    cmd = [
        "ffmpeg", "-y",
        "-i", video_path,
        "-vf", f"subtitles={srt_path}:force_style='FontName=Microsoft YaHei,FontSize=18,PrimaryColour=&H00FFFFFF,OutlineColour=&H40000000,BorderStyle=1,Outline=1,Shadow=0'",
        "-c:v", "libx264", "-b:v", "2000k", "-preset", "fast",
        "-c:a", "copy",
        tmp_path
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if r.returncode == 0 and os.path.exists(tmp_path):
        os.replace(tmp_path, video_path)
        print(f"  ✅ 字幕已嵌入: {os.path.getsize(video_path)//1024//1024}MB")
        return True
    else:
        print(f"  ⚠️ 字幕嵌入失败: {r.stderr[:200]}")
        return False


def make_video(scenes, narration, voiceover_path, srt_path, output_name, title, no_subs=False):
    """合成完整视频"""
    print(f"\n{'='*40}")
    print(f"🎬 {title}")
    print(f"{'='*40}")
    
    clips = []
    
    # === 片头 (3s) ===
    title_bg = ColorClip(size=(W, H), color=(20, 20, 30)).with_duration(3)
    title_txt = (TextClip(
        text=title,
        font=FONT_PATH_BOLD,
        font_size=48,
        color="#FFD700",
        text_align="center",
        method="caption",
        size=(W - 60, None)
    ).with_position(("center", "center")).with_duration(3))
    title_clip = CompositeVideoClip([title_bg, title_txt]).with_duration(3)
    title_clip = title_clip.with_effects([vfx.FadeIn(0.8), vfx.FadeOut(0.5)])
    clips.append(title_clip)
    
    # === 内容场景 ===
    scenes_list = [s.strip() for s in scenes.split("||") if s.strip()]
    if not scenes_list:
        scenes_list = ["inspirational quote", "Chinese wisdom", "life philosophy"]
    
    per_scene_dur = max(3, len(narration) // max(len(scenes_list), 1) // 4)
    
    for i, scene_desc in enumerate(scenes_list):
        print(f"\n  场景{i+1}: {scene_desc}")
        # 最多重试2次
        img = None
        for retry in range(2):
            if retry > 0:
                print(f"  🔄 重试生图(第{retry+1}次)...")
            img = ai_generate_image(scene_desc, i)
            if img and os.path.getsize(img) > 5000:
                # 视觉校验
                if verify_image_with_vision(img, scene_desc):
                    break
                else:
                    print(f"  🔄 图不匹配，重新生成...")
                    img = None
            else:
                img = None
        if not img:
            img_path = f"/tmp/fallback_bg_{i}.jpg"
            from PIL import Image, ImageDraw
            colors = [(30,30,50), (40,30,30), (30,40,30), (40,40,20)]
            c = colors[i % len(colors)]
            im = Image.new("RGB", (720, 1280), c)
            draw = ImageDraw.Draw(im)
            draw.text((360, 640), scene_desc, fill=(200,200,200))
            im.save(img_path)
            img = img_path
        
        clip = make_clip_from_image(img, per_scene_dur, scene_desc)
        clips.append(clip)
    
    # === 收尾 (2s) ===
    end_bg = ColorClip(size=(W, H), color=(20, 20, 30)).with_duration(2)
    end_txt = (TextClip(
        text="关注我，每天一悟",
        font=FONT_PATH,
        font_size=36,
        color="#FFD700",
        text_align="center"
    ).with_position(("center", "center")).with_duration(2))
    end_clip = CompositeVideoClip([end_bg, end_txt]).with_duration(2)
    end_clip = end_clip.with_effects([vfx.FadeIn(0.5)])
    clips.append(end_clip)
    
    # === 合成 ===
    print(f"\n  🔗 合成中 ({len(clips)}片段)...")
    final = concatenate_videoclips(clips, method="compose")
    
    if voiceover_path and os.path.exists(voiceover_path):
        audio = AudioFileClip(voiceover_path)
        final = final.with_audio(audio.with_start(3))
        print(f"  🎵 配音 {audio.duration:.1f}s")
    
    output = f"{OUTPUT_DIR}/{output_name}.mp4"
    print(f"\n  ⏳ 渲染中 (720p, 24fps)...")
    final.write_videofile(
        output, fps=24, codec="libx264", audio_codec="aac",
        bitrate="2000k", threads=2, preset="medium",
        logger=None
    )
    
    # === 压字幕 ===
    if not no_subs and srt_path and os.path.exists(srt_path):
        burn_subtitles(output, srt_path)
    
    size_mb = os.path.getsize(output) / 1024 / 1024
    print(f"\n✅ {os.path.basename(output)} ({size_mb:.1f}MB)")
    return output


def push_wechat(video_path):
    """推送到微信"""
    push_script = "C:/Users/P15/AppData/Local/hermes/scripts/sauerkraut-wechat-push.py"
    if os.path.exists(push_script):
        subprocess.run([sys.executable, push_script, "--file", video_path], timeout=30)
        print("  📱 已推送微信")


if __name__ == "__main__":
    args = parse_args()
    ts = int(time.time())
    
    # 1. 生成配音 + 字幕
    tts_path = f"/tmp/tts_{ts}.mp3"
    srt_path = f"/tmp/subs_{ts}.srt"
    tts_ok, srt_ok = gen_tts_with_subs(args.narration, args.lang, tts_path, srt_path)
    
    # 2. 合成视频
    video = make_video(
        scenes=args.scenes,
        narration=args.narration,
        voiceover_path=tts_path if tts_ok else None,
        srt_path=srt_path if srt_ok else None,
        output_name=args.output,
        title=args.title,
        no_subs=args.no_subs
    )
    
    # 3. 推微信
    push_wechat(video)
    
    print(f"\n🎉 完成: {video}")
