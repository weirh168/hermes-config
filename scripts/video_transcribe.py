#!/usr/bin/env python3
"""视频文字提取工具 — 双引擎：FFmpeg提取内嵌字幕 / faster-whisper转录语音
用法:
  video_transcribe.py <视频路径>              # 单个视频
  video_transcribe.py <目录>                  # 目录下所有.mp4
  video_transcribe.py <目录> --force          # 强制重新处理
  video_transcribe.py <视频> --output srt     # 输出srt格式
输出: 视频旁生成同名 .txt（时间戳+文本）或 .srt
"""
import os, sys, subprocess, json, tempfile
from pathlib import Path

os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"

# ffmpeg 路径
FFMPEG_BIN = os.path.expanduser("~/.hermes/profiles/fengshui/home/bin")
os.environ.setdefault("PATH", f"{FFMPEG_BIN}:{os.environ.get('PATH', '')}")
FFMPEG = os.path.join(FFMPEG_BIN, "ffmpeg")
FFPROBE = os.path.join(FFMPEG_BIN, "ffprobe")

# ── 引擎1: FFmpeg 提取内嵌字幕 ──

def has_embedded_subtitles(video_path: str) -> bool:
    """检查视频是否有内嵌字幕轨道"""
    try:
        r = subprocess.run(
            [FFPROBE, "-v", "quiet", "-print_format", "json", "-show_streams", video_path],
            capture_output=True, text=True, timeout=30
        )
        streams = json.loads(r.stdout).get("streams", [])
        return any(s.get("codec_type") == "subtitle" for s in streams)
    except Exception:
        return False

def extract_embedded_subs(video_path: str, output_path: str, fmt: str = "txt") -> bool:
    """提取内嵌字幕到文件"""
    try:
        # 先提取为srt
        srt_path = output_path.replace(".txt", ".srt")
        subprocess.run(
            [FFMPEG, "-y", "-i", video_path, "-map", "0:s:0", srt_path],
            capture_output=True, text=True, timeout=120
        )
        if not os.path.exists(srt_path) or os.path.getsize(srt_path) < 100:
            return False
        if fmt == "srt":
            return True
        # 转txt: 去掉序号和时间戳标记
        with open(srt_path, encoding="utf-8") as f:
            content = f.read()
        lines = []
        for line in content.split("\n"):
            line = line.strip()
            if line and not line.isdigit() and "-->" not in line:
                lines.append(line)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(f"# {Path(video_path).stem}\n# Source: embedded subtitles\n\n")
            f.write("\n".join(lines))
        os.remove(srt_path)
        return True
    except Exception as e:
        print(f"  Sub extract error: {e}")
        return False

# ── 引擎2: faster-whisper 转录 ──

_model = None

def get_model():
    global _model
    if _model is None:
        from faster_whisper import WhisperModel
        print("  Loading whisper model...", flush=True)
        _model = WhisperModel("tiny", device="cpu", compute_type="int8", num_workers=1)
    return _model

def transcribe_audio(video_path: str, output_path: str) -> bool:
    """转录视频音频"""
    try:
        model = get_model()
        segments, info = model.transcribe(
            video_path, language="zh", beam_size=3,
            vad_filter=True, vad_parameters=dict(min_silence_duration_ms=500)
        )
        lines = [f"[{s.start:.1f}s-{s.end:.1f}s] {s.text.strip()}" for s in segments]
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(f"# {Path(video_path).stem}\n# Model: whisper-base | Lang: {info.language}\n\n")
            f.write("\n".join(lines))
        return len(lines) > 5
    except Exception as e:
        print(f"  Transcribe error: {e}")
        return False

# ── 主流程 ──

def process_video(video_path: str, force: bool = False, fmt: str = "txt") -> str:
    ext = ".srt" if fmt == "srt" else ".txt"
    output = str(Path(video_path).with_suffix(ext))
    name = Path(video_path).stem[:60]

    if not force and os.path.exists(output) and os.path.getsize(output) > 100:
        return "skip"

    print(f"  {name}...", flush=True)

    # 策略1: 内嵌字幕（秒级）
    if fmt == "txt" and has_embedded_subtitles(video_path):
        if extract_embedded_subs(video_path, output):
            return "embedded_sub"
    elif fmt == "srt" and has_embedded_subtitles(video_path):
        # 直接提取srt
        srt_path = output
        subprocess.run(
            [FFMPEG, "-y", "-i", video_path, "-map", "0:s:0", srt_path],
            capture_output=True, timeout=120
        )
        if os.path.exists(srt_path) and os.path.getsize(srt_path) > 100:
            return "embedded_srt"

    # 策略2: Whisper转录（分钟级）
    if transcribe_audio(video_path, output):
        return "transcribed"
    return "failed"

def main():
    import argparse
    ap = argparse.ArgumentParser(description="视频文字提取")
    ap.add_argument("path", help="视频文件或目录")
    ap.add_argument("--force", action="store_true", help="强制重新处理")
    ap.add_argument("--output", choices=["txt", "srt"], default="txt")
    args = ap.parse_args()

    path = Path(args.path)
    videos = sorted(path.glob("*.mp4")) if path.is_dir() else [path]
    if not videos:
        print("No .mp4 found")
        sys.exit(1)

    stats = {"skip": 0, "embedded_sub": 0, "transcribed": 0, "failed": 0}
    for i, v in enumerate(videos, 1):
        print(f"[{i}/{len(videos)}]", end="", flush=True)
        result = process_video(str(v), args.force, args.output)
        stats[result] = stats.get(result, 0) + 1
        if result != "skip":
            print(f" → {result}", flush=True)

    print(f"\nDone: skip={stats['skip']} embedded={stats['embedded_sub']} transcribed={stats['transcribed']} failed={stats['failed']}")

if __name__ == "__main__":
    main()
