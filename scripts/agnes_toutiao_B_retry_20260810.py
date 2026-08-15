#!/usr/bin/env python3
"""Agnes LLM 生成头条爆款文章（心理学视角·隐藏命理内核·1200字）"""
import base64
import json
import urllib.request
from pathlib import Path

KEY = base64.b64decode(Path.home().joinpath('.hermes/.agnes_key_b64').read_text().strip()).decode()
BASE = "https://apihub.agnes-ai.cn/v1"
MODEL = "agnes-2.5-flash"

SYSTEM = """你是资深自媒体爆款作者，擅长用心理学视角写职场/人生成长类头条文章，目标是在今日头条获得高阅读量和高收益。

【文章要求】
1. 标题：反转+共鸣句式（"30岁以后，真正难的不是……而是……"式）
2. 开头：社会焦虑场景+亲历故事（3秒抓人，尽快碰到事情，不预告结构）
3. 痛点三连问（"你是不是也这样？"）——用一次，不要重复
4. 心理学原理：用"周期节律/生物节律/精力管理/依恋模式/职业倦怠"等专业概念解释，让读者觉得科学可信
5. 解决路径：三步递进（看见优势→找到方向→更适合路径）
6. 数据化案例：具体数字（年龄/金额/年限）
7. 金句收尾：制造转发冲动
8. 互动引导：评论区提问
9. 全文1200字左右

【活人感写作规则（必须遵守）】
1. 写成一个见过事、查过材料、愿意把来龙去脉讲清楚的人在说话
2. 文章读起来像一个具体的人在说话——知道一些事，有判断，偶尔岔开一句，还能接回来
3. 新段落必须增加一件新东西（新事实/新动作/新例子/新区别/新后果），写过的不重复
4. 白话打底，在意词序和停顿，长短句交错
5. 严禁：冒号滥用、破折号滥用、「不是……而是……」及同类翻案句、AI黑话（赋能/抓手/闭环/颗粒度/底层逻辑等）、机构腔、营销腔、模型腔
6. 用具体材料托住文章：动作、数字、时间、地点、原话、失败、代价与后来结果
7. 不拿车轱辘话凑字数，绝不重复解释
8. 少用"---"分隔线，让段落自然衔接

【写作风格】
- 说人话，不堆术语
- 有画面感的场景描写
- 真诚感，不贩卖焦虑，给希望

【铁律】
- 全篇用心理学/科学视角，不出现"算命/八字/风水/迷信"等敏感词
- 不出现引流话术（加微信/关注我）
- 自然收尾，个人感悟式"""

USER = "写一篇今日头条爆款文章，主题：婚姻里的金钱观与财务安全感（谈钱不伤感情）。今日热点：男子离婚后留给前妻千万债务、程晓玥谈离婚。用这个热点事件开头引入婚姻金钱话题，标题参考：'离婚后留千万债务给她：感情散场前，最该做对的一件事'。全文务必写到1200字左右，展开具体案例细节（数字/对话/时间线），不要写短。结尾必须用互动引导句式（例如'评论区聊聊你的答案'）。按上述要求，活人感写法。"

payload = {
    "model": MODEL,
    "messages": [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": USER},
    ],
    "max_tokens": 2500,
    "temperature": 0.8,
}

req = urllib.request.Request(
    f"{BASE}/chat/completions",
    data=json.dumps(payload).encode('utf-8'),
    headers={"Content-Type": "application/json", "Authorization": f"Bearer {KEY}"},
    method="POST",
)

print("调用 Agnes LLM 生成头条爆款文章...")
with urllib.request.urlopen(req, timeout=300) as resp:
    data = json.loads(resp.read().decode('utf-8'))

text = data['choices'][0]['message']['content'].strip()
out = Path(r"E:/输出文章/内容发布/头条_婚姻金钱心理学_20260810.md")
out.write_text(text, encoding='utf-8')
print(f"OK: {out}")
print(f"字数: {len(text)}")
print("=" * 40)
print(text)
