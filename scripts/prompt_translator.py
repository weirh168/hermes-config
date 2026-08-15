#!/usr/bin/env python3
"""
风水术语→画面描述 翻译器
用 Agnes Chat 将风水概念翻译成AI生图可理解的画面描述

用法: python3 prompt_translator.py "横龙结穴"
输出: 无人机俯拍山脉横向延伸，尽头的圆润小山包...
"""
import sys, os, json
from openai import OpenAI

def get_agnes_key():
    for src in [os.environ.get("AGNES_API_KEY", "")]:
        if src and src != "***":
            return src
    for f in [os.path.expanduser("~/.hermes/agnes.env")]:
        if os.path.exists(f):
            for line in open(f):
                if "AGNES_API_KEY" in line and "=" in line:
                    k = line.split("=",1)[1].strip().strip("\"'")
                    if k and k != "***": return k
    b64 = os.path.expanduser("~/.hermes/.agnes_key_b64")
    if os.path.exists(b64):
        import base64
        return base64.b64decode(open(b64).read().strip()).decode()
    return None

def translate(term, style="实景"):
    """将风水术语翻译为画面描述"""
    key = get_agnes_key()
    if not key:
        return term

    style_hint = {
        "实景": "真实照片",
        "示意": "白底示意图",
        "航拍": "无人机俯拍",
        "对比": "左右对比图",
    }.get(style, "实景照片")

    prompt = f"""你是一个AI生图提示词翻译器。将风水术语翻译为画面描述。

规则：
1. 只用视觉词汇（颜色、形状、光线、位置）
2. 不用任何风水术语（龙脉→山脉、结穴→地形汇聚、生气→生机）
3. 输出一句中文，不超过50字
4. 以"{style_hint}"开头

输入：{term}
输出："""

    try:
        client = OpenAI(api_key=key, base_url="https://apihub.agnes-ai.cn/v1")
        resp = client.chat.completions.create(
            model="agnes-2.5-flash",
            messages=[{"role":"user", "content": prompt}],
            max_tokens=80, temperature=0.3, timeout=15
        )
        result = resp.choices[0].message.content.strip()
        return result
    except Exception as e:
        return term

if __name__ == "__main__":
    term = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "横龙结穴"
    style = sys.argv[2] if len(sys.argv) > 2 else "实景"
    result = translate(term, style)
    print(result)
