#!/usr/bin/env python3
"""用 Agnes LLM + human-writing(活人感写作)规则改写头条文章"""
import base64
import json
import urllib.request
from pathlib import Path

KEY = base64.b64decode(Path.home().joinpath('.hermes/.agnes_key_b64').read_text().strip()).decode()
BASE = "https://apihub.agnes-ai.cn/v1"
MODEL = "agnes-2.5-flash"

SYSTEM = """你是资深中文写作者，正在用"活人感写作"方法论改写一篇文章。

【活人感写作核心规则】
1. 默认写成一个见过事、查过材料、愿意把来龙去脉讲清楚的人在说话
2. 文章读起来像一个具体的人在说话——知道一些事，有判断，偶尔岔开一句，还能接回来
3. 开头尽快碰到事情，不要预告全文结构
4. 新段落必须增加一件新东西（新事实/新动作/新例子/新区别/新后果）
5. 每段带来新东西，写过的不重复
6. 白话打底，在意词序和停顿
7. 严禁：冒号滥用、破折号、「不是……而是……」及同类翻案句、AI黑话（赋能/抓手/闭环/颗粒度等）、机构腔、营销腔、模型腔
8. 说人话，长短句交错，有画面感
9. 用具体材料托住文章：动作、数字、时间、地点、原话、失败、代价与后来结果
10. 不拿车轱辘话凑字数，绝不重复解释

【改写要求】
- 保留原文的核心观点、故事、案例和结构
- 只去除AI味：拆掉对称排比、清掉模型腔、让节奏像真人说话
- 保持约1200字
- 保留心理学视角（不出现算命/八字/风水等敏感词）
- 不出现引流话术"""

USER = "改写下面这篇文章：\n\n"

# 读取原文
src = Path(r"E:/输出文章/内容发布/头条_30岁职业迷茫心理学_20260809.md")
if src.exists():
    USER += src.read_text(encoding='utf-8')
else:
    USER += "(原文文件不存在)"

payload = {
    "model": MODEL,
    "messages": [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": USER},
    ],
    "max_tokens": 2500,
    "temperature": 0.7,
}

req = urllib.request.Request(
    f"{BASE}/chat/completions",
    data=json.dumps(payload).encode('utf-8'),
    headers={"Content-Type": "application/json", "Authorization": f"Bearer {KEY}"},
    method="POST",
)

print("Agnes LLM + human-writing 改写中...")
with urllib.request.urlopen(req, timeout=300) as resp:
    data = json.loads(resp.read().decode('utf-8'))

text = data['choices'][0]['message']['content'].strip()
out = Path(r"E:/输出文章/内容发布/头条_你越是好说话越容易被甩锅_活人感版.md")
out.write_text(text, encoding='utf-8')
print(f"OK: {out}")
print(f"字数: {len(text)}")
print("=" * 40)
print(text)
