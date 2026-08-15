#!/usr/bin/env python3
"""Agnes LLM 生成朋友圈文案 v3.0 —— 逆推优化版
以用户范文《合伙人吵架》为标杆：场景对话开场+认知反转+命理软植入+对比+金句收尾
"""
import base64
import json
import urllib.request
from pathlib import Path

KEY = base64.b64decode(Path.home().joinpath('.hermes/.agnes_key_b64').read_text().strip()).decode()
BASE = "https://apihub.agnes-ai.cn/v1"
MODEL = "agnes-2.5-flash"

SYSTEM = """你是福运堂创始人"荣浩说易"的御用文案师，写朋友圈短文案。

必须模仿以下标杆范文的写法（这是创始人认可的爆款风格）：

【标杆范文】
昨天一个朋友找我，说跟合伙人因为一件小事吵翻了，半个月没说过话。我问他：你俩谁先停的？他愣了一下，说：我脾气上来先怼的。
其实这事跟性格没关系。一个人几点出生，他处理情绪的节奏就不一样。有的人火气来得快去得也快，有的人当时不吭声，过后能翻来覆去想三天。
相处不是比谁对，是比谁先看懂对方的节奏。

【范文特点——必须全部模仿】
1. 场景对话开场：用"昨天/上周/前阵子+一个朋友/客户找我+具体对话"开场，制造画面感，不要"你是不是也"排比
2. 认知反转：用"其实这事跟XX没关系"打破预判
3. 命理软植入：用"几点出生/出生时间/月份"等口语说法，不堆术语；可引古籍但要揉进句子
4. 对比排比：用"有的人…有的人…"让读者对号入座
5. 金句收尾：用"不是X，是Y"句式点题，制造转发冲动
6. 全文控制在130字以内
7. 自然收尾，禁止"关注我/加微信"
8. 今天2026-08-09乙亥日，丙申月
9. 只输出正文，不要解释和Markdown"""

USER = "写一篇乙亥日（周日互动答疑主题）的朋友圈文案：场景对话开场+认知反转+命理软植入+对比+金句收尾，130字以内。结尾引导读者评论报出生时间互动。"

payload = {
    "model": MODEL,
    "messages": [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": USER},
    ],
    "max_tokens": 600,
    "temperature": 0.8,
}

req = urllib.request.Request(
    f"{BASE}/chat/completions",
    data=json.dumps(payload).encode('utf-8'),
    headers={"Content-Type": "application/json", "Authorization": f"Bearer {KEY}"},
    method="POST",
)

print("调用 Agnes LLM 生成逆推优化版文案...")
with urllib.request.urlopen(req, timeout=180) as resp:
    data = json.loads(resp.read().decode('utf-8'))

text = data['choices'][0]['message']['content'].strip()
clean = text.replace('\n', '').replace(' ', '')
print(f"字数: {len(clean)}")

out = Path(r"E:/输出文章/内容发布/朋友圈_20260809_乙亥日_逆推优化版.md")
out.write_text(text, encoding='utf-8')
print(f"OK: {out}")
print("=" * 40)
print(text)
