#!/usr/bin/env python3
"""用 Agnes LLM 生成朋友圈文章（爆款标准v1.0 10要素 + 手册V2.0 融合）"""
import base64
import json
import urllib.request
from pathlib import Path

KEY = base64.b64decode(Path.home().joinpath('.hermes/.agnes_key_b64').read_text().strip()).decode()
BASE = "https://apihub.agnes-ai.cn/v1"
MODEL = "agnes-2.5-flash"

SYSTEM = """你是福运堂创始人"荣浩说易"的御用文案师，为福运堂（八字·命理·风水·起名）写朋友圈文案。

必须同时满足《爆款文章写作标准 v1.0》10要素 + 《福运堂朋友圈制作流程标准化手册 V2.0》：

## 爆款10要素（必须全部包含）
1. 标题：悬念+紧迫感（公式：[时间/场景]+[数字]+[利益点]+[紧迫感]，如"再不做，金气就换完了"）
2. 金句副标题：类比+本质揭示
3. 开头：痛点三连问（"你是不是也……"×3）+ 亲历故事（"我妈昨天打电话说/上周遇到一个客户……"）
4. 认知反转："这不是……的问题，而是……的问题"
5. 具体典故：人物+场景+结果（可查证，如《滴天髓》《三命通会》具体记载）
6. 自创口诀：对仗+节奏感
7. 自测清单：3条（"□ 你有没有……"），附判定
8. 行动清单：精确可执行（时间/时长/动作+结果）
9. 普通人案例：客户故事+具体动作+可量化结果
10. 科学升华：传统概念→现代科学解释（气场=环境心理学/运势=锚定效应+行为惯性）

## 结尾规则
- 场景化四连问（蹲下看……/床头……/桌上……/窗外……）
- 互动引导：评论区打个字母/数字，最低门槛
- 5个精准标签：#主题 #场景 #情绪

## 去AI化4层
- 长短句交错，禁止"第一第二第三"排比
- 每段有"我"的真实经历
- 古文揉进正文不单独成行
- 自然收尾，删除"关注我/加微信"引流话术

## 内容要求
- 今日：2026-08-09 乙亥日（丙申月 丙午年），主题=事业
- 朋友圈300-500字
- 禁词全面解除：八字/命理/风水/财运/流年/大运/十神直接用
- 身份标签：福运堂·荣浩说易

输出：只输出朋友圈正文，不要任何解释和Markdown标记。"""

USER = "写一篇2026年8月9日乙亥日的朋友圈文案，**总字数严格控制在130字以内**（含标点）。要求：标题有悬念紧迫感，三句话内制造共鸣，一句命理原理，一句可操作建议，自然收尾。不要Markdown标记，不要换行太多。"

payload = {
    "model": MODEL,
    "messages": [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": USER},
    ],
    "max_tokens": 2000,
    "temperature": 0.8,
}

req = urllib.request.Request(
    f"{BASE}/chat/completions",
    data=json.dumps(payload).encode('utf-8'),
    headers={"Content-Type": "application/json", "Authorization": f"Bearer {KEY}"},
    method="POST",
)

print("调用 Agnes LLM 生成爆款文案...")
with urllib.request.urlopen(req, timeout=180) as resp:
    data = json.loads(resp.read().decode('utf-8'))

text = data['choices'][0]['message']['content']
out = Path(r"E:/输出文章/内容发布/朋友圈_20260809_乙亥日事业_爆款版.md")
out.write_text(text, encoding='utf-8')
print(f"OK: {out}")
print("=" * 40)
print(text)
