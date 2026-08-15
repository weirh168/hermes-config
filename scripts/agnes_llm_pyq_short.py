#!/usr/bin/env python3
"""用 Agnes LLM 生成130字以内朋友圈文案（爆款短文案）"""
import base64
import json
import urllib.request
from pathlib import Path

KEY = base64.b64decode(Path.home().joinpath('.hermes/.agnes_key_b64').read_text().strip()).decode()
BASE = "https://apihub.agnes-ai.cn/v1"
MODEL = "agnes-2.5-flash"

SYSTEM = """你是福运堂创始人"荣浩说易"的御用文案师，写朋友圈短文案。

铁律：
1. 总字数严格控制在130字以内（含标点），直接输出，不要标题分隔
2. 结构：悬念/共鸣开头（2-3句）→ 一句命理原理（可引古籍）→ 一句可操作建议 → 自然收尾
3. 要有个人真实经历感（"有个客户/做建材那会/上周"）
4. 具体数字、打比方，拒绝说教
5. 自然收尾，禁止"关注我/加微信"
6. 今天2026-08-09乙亥日，丙申月，丙午年
7. 朋友圈禁词解除：八字/命理/财运/流年直接用
8. 只输出正文，不要任何解释和Markdown标记"""

USER = "写一篇乙亥日的朋友圈文案，130字以内，悬念开头+命理原理+行动建议+自然收尾。"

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

print("调用 Agnes LLM 生成130字短文案...")
with urllib.request.urlopen(req, timeout=180) as resp:
    data = json.loads(resp.read().decode('utf-8'))

text = data['choices'][0]['message']['content'].strip()
clean = text.replace('\n', '').replace(' ', '')
print(f"字数: {len(clean)}")

out = Path(r"E:/输出文章/内容发布/朋友圈_20260809_乙亥日_130字.md")
out.write_text(text, encoding='utf-8')
print(f"OK: {out}")
print("=" * 40)
print(text)
