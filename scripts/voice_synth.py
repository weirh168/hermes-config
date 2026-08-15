#!/usr/bin/env python3
"""
荣浩说易 - 语音合成系统 (v2.0 稳定版)
====================================
双引擎：
  - doubao: 火山引擎豆包语音 (seed-audio-1.0) 🟢 主力
  - sami:   剪映SAMI TTS (6种声音)           🟢 备选

使用方法:
  python voice_synth.py "你好，我是荣浩说易。" -o 输出.mp3
  python voice_synth.py "你好" --engine sami --voice zh_female_shuangkuai
  python voice_synth.py --list-voices

依赖: requests (pip3 install requests)
配置: 以下API_KEY已硬编码，勿外传
"""

import base64
import json
import os
import sys
import time
import uuid
from pathlib import Path

# ═══════════════════════════════════════════════════════════════
# 配置 — 勿外传
# ═══════════════════════════════════════════════════════════════

# 引擎1: 豆包语音（火山引擎）
DOUBAO_API_KEY = "098f37f9-b261-40f5-8210-3213357842cb"
DOUBAO_URL = "https://openspeech.bytedance.com/api/v3/tts/create"
DOUBAO_MODEL = "seed-audio-1.0"
# 注意：字段名是 audio_config，不是 audio_params！（踩坑记录）
# 参考 curl 命令见本文底部注释

# 引擎2: SAMI TTS（剪映）
SAMI_APP_ID = "3704"
SAMI_APP_KEY = "IZjhUeAYwP"

# 可用声音列表
SAMI_VOICES = {
    "zh_male_huoli":       "活力男声",
    "zh_male_tiancheng":   "沉稳男声",
    "zh_male_wufeng":      "磁性男声",
    "zh_female_shuangkuai":"爽快女声",
    "zh_female_tianmei":   "甜美女声",
    "zh_female_warm":      "温柔女声",
}

DOUBAO_VOICES = {
    "zh_male_huoli":       "活力男声（豆包）",
    "zh_female_shuangkuai":"爽快女声（豆包）",
}


# ═══════════════════════════════════════════════════════════════
# 引擎1: 豆包语音（火山引擎）
# ═══════════════════════════════════════════════════════════════

def doubao_tts(text: str, output: str = None) -> str:
    """调用火山引擎豆包语音生成音频"""
    import requests

    if not output:
        output = f"/tmp/doubao_{int(time.time())}.mp3"

    headers = {
        "X-Api-Key": DOUBAO_API_KEY,
        "X-Api-Request-Id": str(uuid.uuid4()),
        "Content-Type": "application/json",
    }

    body = {
        "model": DOUBAO_MODEL,
        "text_prompt": text,
        "audio_config": {
            "format": "mp3",
            "sample_rate": 24000,
        },
        "watermark": {},
    }

    r = requests.post(DOUBAO_URL, headers=headers, json=body, timeout=30)

    if r.status_code == 200:
        audio = base64.b64decode(r.json().get("audio", ""))
        if audio:
            Path(output).write_bytes(audio)
            return output

    print(f"[豆包] 失败: {r.status_code} {r.text[:200]}", file=sys.stderr)
    return None


# ═══════════════════════════════════════════════════════════════
# 引擎2: SAMI TTS（剪映）
# ═══════════════════════════════════════════════════════════════

def sami_tts(text: str, speaker: str = "zh_male_huoli", output: str = None) -> str:
    """调用剪映SAMI TTS生成语音"""
    import asyncio

    # 引入SAMI脚本
    sys.path.insert(0, "C:/Users/P15/skills/jianying-editor/scripts")
    from universal_tts import generate_voice

    if not output:
        output = f"/tmp/sami_{int(time.time())}.ogg"

    result = asyncio.run(generate_voice(text, output, speaker=speaker, backend="sami"))
    return result


# ═══════════════════════════════════════════════════════════════
# 命令行入口
# ═══════════════════════════════════════════════════════════════

def main():
    import argparse

    parser = argparse.ArgumentParser(description="荣浩说易 - 语音合成系统 v2.0")
    parser.add_argument("text", nargs="?", help="要合成的文字")
    parser.add_argument("--engine", choices=["doubao", "sami"], default="doubao",
                        help="语音引擎 (默认: doubao)")
    parser.add_argument("--voice", default="zh_male_huoli",
                        help=f"声音名称")
    parser.add_argument("--output", "-o", default=None, help="输出文件路径 (默认自动命名)")
    parser.add_argument("--list-voices", action="store_true", help="列出可用声音")

    args = parser.parse_args()

    if args.list_voices:
        print("╔══════════════════════════════════════╗")
        print("║  荣浩说易 - 语音合成系统 v2.0       ║")
        print("╠══════════════════════════════════════╣")
        print("║ 豆包语音引擎:                       ║")
        for k, v in DOUBAO_VOICES.items():
            print(f"║   {k:30s} {v}")
        print("║                                      ║")
        print("║ SAMI TTS（剪映）引擎:               ║")
        for k, v in SAMI_VOICES.items():
            print(f"║   {k:30s} {v}")
        print("╚══════════════════════════════════════╝")
        return

    if not args.text:
        parser.print_help()
        return

    t0 = time.time()
    if args.engine == "doubao":
        result = doubao_tts(args.text, args.output)
    else:
        result = sami_tts(args.text, args.voice, args.output)

    if result:
        size = Path(result).stat().st_size
        print(f"✅ 语音生成成功 ({time.time()-t0:.1f}s, {size/1024:.0f}KB)")
        print(f"   文件: {result}")
    else:
        print(f"❌ 语音生成失败")
        sys.exit(1)


if __name__ == "__main__":
    main()


# ═══════════════════════════════════════════════════════════════
# 参考 curl 命令（勿删）
# ═══════════════════════════════════════════════════════════════
#
# curl -s --request POST \
#   --url 'https://openspeech.bytedance.com/api/v3/tts/create' \
#   --max-time 300 \
#   --header 'Content-Type: application/json' \
#   --header 'X-Api-Key: 098f37f9-b261-40f5-8210-3213357842cb' \
#   --data-raw '{
#     "model": "seed-audio-1.0",
#     "text_prompt": "你好，测试。",
#     "audio_config": {
#       "format": "mp3",
#       "sample_rate": 24000
#     },
#     "watermark": {}
#   }'
#
# 踩坑记录：
# 1. 字段名是 audio_config，不是 audio_params！（2026-07-27 排查了2小时）
# 2. API Key值是 UUID 格式 098f...，不是 api-key- 开头的字符串
# 3. 双头鉴权 X-Api-App-Id + X-Api-Access-Key 也能用，但单头 X-Api-Key 更简洁
