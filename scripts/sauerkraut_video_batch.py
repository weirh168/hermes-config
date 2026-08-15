#!/usr/bin/env python3
"""
酸菜短视频批量生成脚本
输入：选题 + 文案脚本
输出：完整短视频 mp4（配音+字幕+素材拼接）

用法：
  python sauerkraut_video_batch.py --topic "为什么广西酸菜更好吃" --script "文案内容..." --voice zh-CN-YunxiNeural
  python sauerkraut_video_batch.py --demo  # 运行演示模式
"""

import asyncio
import argparse
import os
import sys
import tempfile
import shutil
from pathlib import Path
from datetime import datetime

# ── 配置 ──
OUTPUT_DIR = Path("E:/课程/每日内容/视频输出")
ASSETS_DIR = Path("E:/课程/每日内容/素材")
FONT_PATH = "C:/Windows/Fonts/msyh.ttc"  # 微软雅黑
DEFAULT_VOICE = "zh-CN-YunxiNeural"
DURATION_PER_SLIDE = 3  # 每张图片停留秒数
VIDEO_SIZE = (1080, 1920)  # 9:16 竖屏（抖音/快手/视频号）

# ── 声音选项 ──
VOICES = {
    "yunxi": ("zh-CN-YunxiNeural", "男声·沉稳", "科普/知识类"),
    "xiaoxiao": ("zh-CN-XiaoxiaoNeural", "女声·清脆", "种草/美食类"),
    "yunyang": ("zh-CN-YunyangNeural", "男声·活泼", "促销/引流类"),
}


async def gen_tts(script: str, output_path: str, voice: str = DEFAULT_VOICE):
    """Edge TTS 生成配音"""
    import edge_tts
    
    communicate = edge_tts.Communicate(script, voice, rate="-10%")
    await communicate.save(output_path)
    print(f"  ✅ 配音生成: {output_path}")


def gen_subtitle_script(script: str) -> list:
    """
    把文案拆成字幕片段（每段15-25字）
    返回 [(文字, 起始秒, 结束秒)]
    """
    # 按标点拆分
    segments = []
    current = ""
    for char in script:
        current += char
        if char in "，。！？、；：\n" and len(current) >= 8:
            segments.append(current.strip())
            current = ""
    if current.strip():
        segments.append(current.strip())
    
    # 每段约3秒
    result = []
    t = 0.0
    for seg in segments:
        duration = min(3.0, max(1.5, len(seg) * 0.15))
        result.append((seg, t, t + duration))
        t += duration
    
    return result


def create_placeholder_assets(count: int, output_dir: Path):
    """
    如果没有实拍素材，用纯色背景+文字生成占位图
    实际使用时替换为实拍图片
    """
    from PIL import Image, ImageDraw, ImageFont
    
    output_dir.mkdir(parents=True, exist_ok=True)
    images = []
    
    colors = [
        (30, 80, 40),    # 深绿
        (40, 100, 50),   # 森林绿
        (50, 120, 60),   # 亮绿
        (200, 160, 40),  # 金色
        (180, 120, 30),  # 琥珀
        (30, 65, 35),    # 墨绿
    ]
    
    for i in range(count):
        img = Image.new('RGB', VIDEO_SIZE, colors[i % len(colors)])
        draw = ImageDraw.Draw(img)
        
        # 尝试加载中文字体
        font = None
        for fp in [FONT_PATH, "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"]:
            try:
                font = ImageFont.truetype(fp, 48)
                break
            except:
                pass
        
        text = f"酸菜素材 {i+1}"
        bbox = draw.textbbox((0, 0), text, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        draw.text(((VIDEO_SIZE[0]-tw)//2, (VIDEO_SIZE[1]-th)//2), text, fill=(255,255,255), font=font)
        
        path = output_dir / f"slide_{i+1:02d}.jpg"
        img.save(path, 'JPEG', quality=95)
        images.append(str(path))
    
    return images


def composite_video(
    images: list,
    audio_path: str,
    subtitles: list,
    output_path: str,
    bg_music: str = None
):
    """
    MoviePy 视频合成
    """
    from moviepy import (
        ImageClip, AudioFileClip, TextClip,
        CompositeVideoClip, concatenate_videoclips,
        CompositeAudioClip
    )
    
    # 1. 创建图片幻灯片
    clips = []
    for img_path in images:
        clip = ImageClip(img_path).with_duration(DURATION_PER_SLIDE)
        clips.append(clip)
    
    total_duration = sum(c.duration for c in clips)
    
    # 2. 拼接
    final = concatenate_videoclips(clips)
    
    # 3. 添加配音
    audio = AudioFileClip(audio_path)
    final = final.with_audio(audio)
    
    # 4. 添加字幕
    subtitle_clips = []
    for text, start, end in subtitles:
        try:
            txt_clip = TextClip(
                text=text,
                font=FONT_PATH,
                font_size=40,
                color="white",
                stroke_color="black",
                stroke_width=3,
            ).with_position(('center', 0.85)).with_duration(end - start).with_start(start)
            subtitle_clips.append(txt_clip)
        except Exception as e:
            print(f"  ⚠️ 字幕生成跳过: {e}")
    
    if subtitle_clips:
        final = CompositeVideoClip([final] + subtitle_clips, size=VIDEO_SIZE)
    
    # 5. 添加背景音乐（可选）
    if bg_music:
        try:
            bg = AudioFileClip(bg_music).volumex(0.15)
            bg = bg.subclip(0, total_duration)
            final_audio = CompositeAudioClip([final.audio, bg])
            final = final.set_audio(final_audio)
        except:
            pass
    
    # 6. 导出
    final.write_videofile(
        output_path,
        fps=24,
        codec="libx264",
        audio_codec="aac",
        preset="medium",
        threads=4,
        logger="bar"
    )
    print(f"  ✅ 视频合成: {output_path}")


async def run_demo():
    """演示模式：生成一条测试视频"""
    print("=" * 60)
    print("🥬 酸菜短视频批量生成 — 演示模式")
    print("=" * 60)
    
    topic = "为什么广西酸菜更好吃"
    script = (
        "你知道吗？广西酸菜之所以好吃，"
        "秘密就在'老坛'两个字上。"
        "外省酸菜三天就能腌制完成，"
        "而广西的老坛酸菜要足足发酵30天。"
        "时间越长，酸味越醇厚，口感越脆爽。"
        "这就是为什么广西人做的酸菜，"
        "炒肉、煮鱼、炖汤都特别香。"
        "一品老坛酸菜，30天老坛发酵，"
        "一口就吃得出差别。"
    )
    
    output_dir = OUTPUT_DIR / datetime.now().strftime("%Y%m%d")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Step 1: TTS 配音
    tts_path = str(output_dir / "demo_tts.mp3")
    print("\n📝 Step 1: 生成配音...")
    await gen_tts(script, tts_path, voice="zh-CN-XiaoxiaoNeural")
    
    # Step 2: 准备素材（演示用占位图）
    print("\n📸 Step 2: 准备素材...")
    num_slides = 6
    asset_dir = output_dir / "assets"
    images = create_placeholder_assets(num_slides, asset_dir)
    print(f"  📁 素材: {len(images)} 张")
    
    # Step 3: 生成字幕
    print("\n📺 Step 3: 生成字幕...")
    subtitles = gen_subtitle_script(script)
    print(f"  📄 字幕段: {len(subtitles)} 段")
    
    # Step 4: 视频合成
    print("\n🎬 Step 4: 视频合成...")
    output_path = str(output_dir / f"{topic}_demo.mp4")
    composite_video(images, tts_path, subtitles, output_path)
    
    print("\n" + "=" * 60)
    print(f"✅ 演示视频已生成: {output_path}")
    print("=" * 60)
    
    return output_path


def main():
    parser = argparse.ArgumentParser(description="酸菜短视频批量生成")
    parser.add_argument("--topic", help="选题标题")
    parser.add_argument("--script", help="文案脚本")
    parser.add_argument("--voice", default=DEFAULT_VOICE, help=f"配音声音 (默认: {DEFAULT_VOICE})")
    parser.add_argument("--demo", action="store_true", help="运行演示模式")
    parser.add_argument("--images", nargs="*", help="实拍素材图片路径列表")
    parser.add_argument("--bg-music", help="背景音乐路径")
    parser.add_argument("--count", type=int, default=5, help="演示时生成几张素材图")
    
    args = parser.parse_args()
    
    if args.demo:
        asyncio.run(run_demo())
        return
    
    if not args.topic or not args.script:
        print("❌ 请提供 --topic 和 --script，或运行 --demo")
        print("\n用法:")
        print('  python sauerkraut_video_batch.py --demo')
        print('  python sauerkraut_video_batch.py --topic "标题" --script "文案"')
        sys.exit(1)
    
    output_dir = OUTPUT_DIR / datetime.now().strftime("%Y%m%d")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Step 1: TTS
    tts_path = str(output_dir / f"{args.topic}_tts.mp3")
    print("📝 Step 1: 生成配音...")
    gen_tts(args.script, tts_path, voice=args.voice)
    
    # Step 2: 素材
    if args.images:
        images = args.images
        print(f"📸 Step 2: 使用实拍素材 ({len(images)} 张)")
    else:
        print("📸 Step 2: 生成占位素材...")
        asset_dir = output_dir / "assets"
        images = create_placeholder_assets(args.count, asset_dir)
    
    # Step 3: 字幕
    print("📺 Step 3: 生成字幕...")
    subtitles = gen_subtitle_script(args.script)
    
    # Step 4: 合成
    print("🎬 Step 4: 视频合成...")
    safe_topic = "".join(c if c.isalnum() or c in "-_" else "_" for c in args.topic)
    output_path = str(output_dir / f"{safe_topic}.mp4")
    composite_video(images, tts_path, subtitles, output_path, bg_music=args.bg_music)
    
    print(f"\n✅ 完成: {output_path}")


if __name__ == "__main__":
    main()
