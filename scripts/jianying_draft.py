#!/usr/bin/env python3
"""
剪映草稿生成器 — 直接写剪映草稿，不依赖 Codex
用于 sauerkraut-video-pipeline.py 的替代输出模式
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pyJianYingDraft import (
    DraftFolder,
    VideoMaterial, AudioMaterial,
    VideoSegment, AudioSegment, TextSegment,
    TrackType, Timerange,
)

# 剪映草稿根目录
DRAFT_ROOT = "/mnt/c/Users/P15/AppData/Local/JianyingPro/User Data/Projects/com.lveditor.draft"


def create_video_draft(
    name: str,
    images: list[dict],
    narration_audio: str = None,
    bgm_audio: str = None,
    subtitles: list[dict] = None,
    resolution: tuple = (1080, 1920),
    fps: int = 30,
    overwrite: bool = True,
) -> str:
    """
    创建一个剪映视频草稿
    
    Args:
        name: 草稿名称（显示在剪映草稿列表）
        images: [{"path": "/mnt/...", "duration": 3.0}, ...]
        narration_audio: 旁白音频路径（.mp3/.wav）
        bgm_audio: 背景音乐路径
        subtitles: [{"text": "...", "start": 0.0, "end": 3.0}, ...]
        resolution: (宽, 高) 默认9:16竖屏
        fps: 帧率
        overwrite: 是否覆盖同名草稿
    
    Returns:
        草稿目录路径
    """
    folder = DraftFolder(DRAFT_ROOT)
    
    # 处理覆盖
    if overwrite and folder.has_draft(name):
        folder.remove(name)
    
    script = folder.create_draft(name, resolution[0], resolution[1], fps)
    
    # 1. 用FFmpeg将图片合成视频（避免剪映主轨自动填充问题）
    import subprocess as _sp
    total_duration = sum(img.get("duration", 3.0) for img in images)
    slideshow_path = os.path.join(os.path.dirname(images[0]["path"]), "_slideshow.mp4")
    
    concat_file = os.path.join(os.path.dirname(images[0]["path"]), "_concat.txt")
    with open(concat_file, "w") as cf:
        for img in images:
            cf.write("file " + repr(img["path"]) + "\n")
            cf.write("duration " + str(img.get("duration", 3)) + "\n")
        cf.write("file " + repr(images[-1]["path"]) + "\n")
    _sp.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_file,
        "-vf", f"scale={resolution[0]}:{resolution[1]}:force_original_aspect_ratio=decrease,pad={resolution[0]}:{resolution[1]}:(ow-iw)/2:(oh-ih)/2,fps={fps},format=yuv420p",
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "28",
        "-pix_fmt", "yuv420p", slideshow_path
    ], capture_output=True, timeout=30)
    
    if not os.path.exists(slideshow_path):
        print("  ⚠️ 视频合成失败，使用第一张图")
        slideshow_path = images[0]["path"]
    
    mat = VideoMaterial(slideshow_path)
    script.add_material(mat)
    
    # 2. 导入旁白音频
    audio_mat = None
    if narration_audio and os.path.exists(narration_audio):
        audio_mat = AudioMaterial(narration_audio)
        script.add_material(audio_mat)
    
    # 3. 导入BGM
    bgm_mat = None
    if bgm_audio and os.path.exists(bgm_audio):
        bgm_mat = AudioMaterial(bgm_audio)
        script.add_material(bgm_mat)
    
    # 4. 视频轨道（单一合成片段，避免主轨重叠）
    video_track = script.add_track(TrackType.video)
    seg = VideoSegment(mat, Timerange(0, total_duration))
    video_track.add_segment(seg)
    
    # 5. 旁白音轨
    if audio_mat:
        audio_track = script.add_track(TrackType.audio)
        seg = AudioSegment(audio_mat, Timerange(0, total_duration))
        audio_track.add_segment(seg)
    
    # 6. BGM 音轨（30% 音量）
    if bgm_mat:
        bgm_track = script.add_track(TrackType.audio)
        seg = AudioSegment(bgm_mat, Timerange(0, total_duration))
        seg.volume = 0.3
        bgm_track.add_segment(seg)
    
    # 7. 字幕轨道
    if subtitles:
        text_track = script.add_track(TrackType.text)
        for sub in subtitles:
            start, end, text = sub["start"], sub["end"], sub["text"]
            if end <= total_duration:
                seg = TextSegment(text, Timerange(start, end))
                text_track.add_segment(seg)
    
    # 8. 保存
    script.save()
    draft_path = os.path.join(DRAFT_ROOT, name)
    
    print(f"✅ 剪映草稿: {name}")
    print(f"   路径: {draft_path}")
    print(f"   分辨率: {resolution[0]}×{resolution[1]}, {fps}fps")
    print(f"   视频片段: {len(images)}, 总时长: {total_duration:.1f}s")
    print(f"   旁白: {'✅' if audio_mat else '❌'}, BGM: {'✅' if bgm_mat else '❌'}")
    print(f"   字幕: {len(subtitles) if subtitles else 0} 条")
    
    return draft_path


if __name__ == "__main__":
    print(f"剪映草稿生成器就绪")
    print(f"草稿根目录: {DRAFT_ROOT}")
    print(f"pyJianYingDraft: ✅")
