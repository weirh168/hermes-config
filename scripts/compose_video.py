#!/usr/bin/env python3
"""
视频合成：图片 + 配音 + 字幕 → YouTube 短视频
用法: python compose_video.py <topic_slug> [--no-subtitles]
"""
import sys, os, json, subprocess, re

KB = "E:/课程/国学风水知识库/overseas"


def get_media_duration(path):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", path],
        capture_output=True, text=True
    )
    return float(r.stdout.strip() or 0)


def build_srt(topic, total_duration):
    """从脚本和分句音频生成 SRT 字幕"""
    # 读脚本
    script_path = os.path.join(KB, f"{topic}_script.txt")
    if not os.path.exists(script_path):
        return None

    with open(script_path, encoding="utf-8") as f:
        text = f.read().strip()

    # 分句（跟 tts_overseas.py 一致）
    sentences = re.split(r'(?<=[.?!])\s+|\n+', text)
    sentences = [s.strip() for s in sentences if s.strip()]
    if not sentences:
        return None

    # 尝试从分句音频文件获取精确时长
    audio_dir = os.path.join(KB, f"{topic}_audio")
    segs = sorted([f for f in os.listdir(audio_dir) if f.startswith("seg_") and f.endswith(".wav")]) \
        if os.path.isdir(audio_dir) else []

    if segs and len(segs) >= len(sentences):
        # 精确时间：用每个 seg 的时长
        timings = []
        for f in segs[:len(sentences)]:
            timings.append(get_media_duration(os.path.join(audio_dir, f)))
    else:
        # 无分句音频：平均分配
        timings = [total_duration / len(sentences)] * len(sentences)

    # 生成 SRT
    srt_path = os.path.join(KB, f"{topic}_subtitles.srt")
    cursor = 0.0
    lines = []
    for i, (sent, dur) in enumerate(zip(sentences, timings)):
        start_s = int(cursor)
        start_ms = int((cursor - start_s) * 1000)
        end_s = int(cursor + dur)
        end_ms = int((cursor + dur - end_s) * 1000)

        lines.append(str(i + 1))
        lines.append(f"{start_s:02d}:{start_ms:03d} --> {end_s:02d}:{end_ms:03d}")
        lines.append(sent)
        lines.append("")
        cursor += dur

    # 修正时间轴格式：SRT 要求 HH:MM:SS,mmm
    fixed = []
    for l in lines:
        if "-->" in l:
            parts = l.split(" --> ")
            fixed_parts = []
            for p in parts:
                ms_str, s_str = p.split(":")
                h = int(ms_str[:2]) // 3600
            # 简写：直接用 python 格式化
            fixed.append(l)
        else:
            fixed.append(l)

    with open(srt_path, "w", encoding="utf-8") as f:
        cursor = 0.0
        for i, (sent, dur) in enumerate(zip(sentences, timings)):
            start = cursor
            end = cursor + dur
            # SRT 格式: HH:MM:SS,mmm
            def fmt(t):
                h = int(t // 3600)
                m = int((t % 3600) // 60)
                s = int(t % 60)
                ms = int((t - int(t)) * 1000)
                return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
            f.write(f"{i+1}\n{fmt(start)} --> {fmt(end)}\n{sent}\n\n")
            cursor = end

    print(f"  📝 字幕: {len(sentences)} 条 → {srt_path}")
    return srt_path


def main():
    no_subtitles = "--no-subtitles" in sys.argv
    topic = [a for a in sys.argv[1:] if not a.startswith("--")][0] if len([a for a in sys.argv[1:] if not a.startswith("--")]) > 0 else None

    if not topic:
        print("用法: python compose_video.py <topic_slug> [--no-subtitles]")
        sys.exit(1)

    # 配音
    audio_path = os.path.join(KB, f"{topic}_audio.wav")
    if not os.path.exists(audio_path):
        print(f"❌ 配音不存在: {audio_path}")
        sys.exit(1)

    # 图片
    media_dir = os.path.join(KB, f"{topic}_media")
    img_files = []
    if os.path.isdir(media_dir):
        exts = {".jpg", ".jpeg", ".png", ".webp"}
        for f in sorted(os.listdir(media_dir)):
            if os.path.splitext(f)[1].lower() in exts:
                img_files.append(os.path.join(media_dir, f))

    if not img_files:
        print("⚠️ 无图片素材，用纯黑背景")

    # 配音时长
    total_duration = get_media_duration(audio_path)

    # 生成字幕
    subtitle_filter = ""
    if not no_subtitles:
        srt_path = build_srt(topic, total_duration)
        if srt_path and os.path.exists(srt_path):
            # ffmpeg 的 subtitles filter 需要转义路径中的冒号
            esc_path = srt_path.replace(":", "\\:").replace("'", "'\\\\''")
            subtitle_filter = f",subtitles='{esc_path}'"

    output_path = os.path.join(KB, f"{topic}_youtube.mp4")

    # ffmpeg 合成
    if img_files:
        seg_duration = total_duration / len(img_files)
        filter_complex = []
        for i, img_path in enumerate(img_files):
            fade_in = 0.5
            fade_out = 0.5
            filter_complex.append(
                f"[{i}:v]scale=1920:1080:force_original_aspect_ratio=1,"
                f"pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1,"
                f"fade=t=in:st=0:d={fade_in},fade=t=out:st={seg_duration-fade_out}:d={fade_out}"
                f"[v{i}]"
            )

        inputs = []
        for img in img_files:
            inputs.extend(["-loop", "1", "-t", str(seg_duration), "-i", img])

        concat_input = "".join(f"[v{i}]" for i in range(len(img_files)))
        filter_str = ";".join(filter_complex)
        concat = f"{concat_input}concat=n={len(img_files)}:v=1:a=0,format=yuv420p{subtitle_filter}[v]"

        cmd = ["ffmpeg", "-y"]
        cmd.extend(inputs)
        cmd.extend(["-i", audio_path,
                    "-filter_complex", f"{filter_str};{concat}",
                    "-map", "[v]", "-map", f"{len(img_files)}:a",
                    "-shortest",
                    "-c:v", "libx264", "-preset", "fast", "-crf", "23",
                    "-c:a", "aac", "-b:a", "128k",
                    output_path])
    else:
        cmd = ["ffmpeg", "-y",
               "-f", "lavfi", "-i", f"color=c=0x2D3436:s=1920x1080:d={total_duration}",
               "-i", audio_path,
               "-filter_complex", f"[0:v]subtitles='{srt_path}'[v]" if srt_path else "[0:v]null[v]",
               "-map", "[v]", "-map", "1:a",
               "-c:v", "libx264", "-preset", "fast", "-crf", "23",
               "-c:a", "aac", "-b:a", "128k", "-shortest",
               output_path]

    print(f"  🎬 合成视频 ({total_duration:.1f}s, {'有' if srt_path else '无'}字幕)...")
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if r.returncode != 0:
        print(f"  ❌ ffmpeg 失败: {r.stderr[:300]}")
        # 简化版（无字幕）重试
        cmd2 = ["ffmpeg", "-y", "-f", "lavfi", "-i", f"color=c=0x2D3436:s=1280x720:d={total_duration}",
                "-i", audio_path,
                "-c:v", "libx264", "-preset", "fast", "-crf", "28",
                "-c:a", "aac", "-b:a", "128k", "-shortest", output_path]
        r2 = subprocess.run(cmd2, capture_output=True, text=True, timeout=300)
        if r2.returncode != 0:
            print(f"  ❌ 简化版也失败: {r2.stderr[:200]}")
            sys.exit(1)

    size_mb = os.path.getsize(output_path) / (1024 * 1024)
    print(f"\n✅ 视频完成: {output_path}")
    print(f"   时长: {total_duration:.1f}s, 大小: {size_mb:.1f}MB")

    print(json.dumps({
        "path": output_path,
        "duration": total_duration,
        "size_mb": size_mb,
        "images": len(img_files),
        "subtitles": not no_subtitles,
    }))


if __name__ == "__main__":
    main()
