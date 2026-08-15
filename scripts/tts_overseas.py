#!/usr/bin/env python3
"""
英文配音生成：LuxTTS 克隆 + Edge-TTS 后备
用法: python tts_overseas.py <topic_slug>
"""
import sys, os, json, subprocess, tempfile, re
import numpy as np
import soundfile as sf

KB = "E:/课程/国学风水知识库/overseas"
SEED_TEXT = "Hello, this is a test voice for cloning."


def _create_seed_prompt(tts, voice="en-US-JennyNeural", text=SEED_TEXT):
    """用 Edge-TTS 生成种子音频 → 提取 LuxTTS prompt."""
    seed_path = os.path.join(tempfile.gettempdir(), "luxtts_overseas_seed.wav")
    r = subprocess.run(
        ["edge-tts", "--voice", voice, "--text", text, "--write-media", seed_path],
        capture_output=True, text=True, timeout=30,
    )
    if r.returncode != 0:
        raise RuntimeError(f"Edge-TTS seed failed: {r.stderr[:200]}")
    return tts.encode_prompt(seed_path, text, duration=5.0)


def main():
    if len(sys.argv) < 2:
        topic = "default"
    else:
        topic = sys.argv[1]

    # 读英文脚本
    script_path = os.path.join(KB, f"{topic}_script.txt")
    if not os.path.exists(script_path):
        print(f"❌ 脚本不存在: {script_path}")
        sys.exit(1)

    with open(script_path, encoding="utf-8") as f:
        text = f.read().strip()

    # 分句
    sentences = re.split(r'(?<=[.?!])\s+|\n+', text)
    sentences = [s.strip() for s in sentences if s.strip()]

    out_dir = os.path.join(KB, f"{topic}_audio")
    os.makedirs(out_dir, exist_ok=True)

    audio_files = []

    # ── 方案 A: LuxTTS 语音克隆 ──
    try:
        from luxtts_onnx import LuxTTSOnnx
        tts = LuxTTSOnnx(model_dir='C:/Users/P15/luxtts-onnx/models', provider='cpu')
        # 构建参考提示（Edge-TTS 种子 → LuxTTS 特征）
        prompt = _create_seed_prompt(tts)
        print(f"  🎤 LuxTTS cloning (seed: {SEED_TEXT[:30]}...)")

        for i, sent in enumerate(sentences):
            out_path = os.path.join(out_dir, f"seg_{i:03d}.wav")
            audio = tts.generate(sent, prompt, num_steps=8, guidance_scale=3.0)
            sf.write(out_path, audio, 48000)
            audio_files.append(out_path)
            print(f"  [{i+1}/{len(sentences)}] ✅ {len(sent)} chars → {out_path}")

    except Exception as e:
        print(f"  LuxTTS failed: {e}")
        audio_files = []

        # ── 方案 B: Edge-TTS fallback ──
        try:
            print("  🎤 Edge-TTS fallback...")
            for i, sent in enumerate(sentences):
                out_path = os.path.join(out_dir, f"seg_{i:03d}.wav")
                r = subprocess.run(
                    ["edge-tts", "--voice", "en-US-JennyNeural", "--text", sent,
                     "--write-media", out_path],
                    capture_output=True, text=True, timeout=30,
                )
                if r.returncode == 0:
                    audio_files.append(out_path)
                    print(f"  [{i+1}/{len(sentences)}] ✅ (Edge-TTS)")
                else:
                    print(f"  [{i+1}/{len(sentences)}] ❌ {r.stderr[:100]}")
        except Exception as e2:
            print(f"  Edge-TTS also failed: {e2}")

    if not audio_files:
        print("❌ 所有配音方案均失败")
        sys.exit(1)

    # 合并音频
    combined = os.path.join(KB, f"{topic}_audio.wav")
    filelist = os.path.join(out_dir, "filelist.txt")
    with open(filelist, "w") as f:
        for af in sorted(audio_files):
            f.write(f"file '{af}'\n")

    subprocess.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0",
        "-i", filelist,
        "-c", "copy", combined,
    ], capture_output=True)

    # 获取时长
    duration = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", combined],
        capture_output=True, text=True,
    ).stdout.strip()

    size_kb = os.path.getsize(combined) / 1024
    print(f"\n✅ 配音完成: {combined}")
    print(f"   时长: {float(duration):.1f}s, 大小: {size_kb:.0f}KB")
    print(json.dumps({"path": combined, "duration": duration, "size_kb": size_kb}))


if __name__ == "__main__":
    main()
