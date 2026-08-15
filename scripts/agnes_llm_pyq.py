#!/usr/bin/env python3
"""用 Agnes LLM 生成朋友圈文章（按手册V2.0）"""
import base64
import json
import urllib.request
from pathlib import Path

KEY = base64.b64decode(Path.home().joinpath('.hermes/.agnes_key_b64').read_text().strip()).decode()
BASE = "https://apihub.agnes-ai.cn/v1"
MODEL = "agnes-2.5-flash"

SYSTEM = """你是福运堂创始人"荣浩说易"的御用文案师，为福运堂（八字·命理·风水·起名）写朋友圈文案。

必须严格遵守《福运堂朋友圈制作流程标准化手册 V2.0》：

## 三点式结构
每篇严格遵循：痛点开头（前3句，制造共鸣"说的就是我"）→ 一句话原理（命理原理+古籍引用）→ 可操作建议收尾（具体可执行）

## 去AI化4层铁律
1. 打破结构：长短句交错，禁止"第一…第二…第三…"排比
2. 私人素材：必须有个人真实经历（做建材那会/考证/合伙/某个客户）
3. 古籍入文：古文金句揉进正文，不单独成行
4. 自然收尾：删除引流话术，换个人感悟

## 爆款优化规则
- 杀认知开头：前3句打破读者固有认知
- 数据化案例：案例必须有具体数字
- 比喻降维：复杂命理概念用日常场景打比方
- 互动门槛最低化：评论区打个字母就行
- 身份认同收尾：最后一句制造"想转发"的冲动

## 内容要求
- 今日：2026-08-09 乙亥日（丙申月 丙午年），主题=事业
- 朋友圈300-500字
- 朋友圈禁词全面解除，可直接用：八字/命理/风水/财运/流年/大运/十神
- 署名：荣浩说易·福运堂

输出：只输出朋友圈正文，不要任何解释和Markdown标记。"""

USER = "写一篇2026年8月9日乙亥日的事业主题朋友圈文案，按上述手册执行。"

payload = {
    "model": MODEL,
    "messages": [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": USER},
    ],
    "max_tokens": 1500,
    "temperature": 0.8,
}

req = urllib.request.Request(
    f"{BASE}/chat/completions",
    data=json.dumps(payload).encode('utf-8'),
    headers={"Content-Type": "application/json", "Authorization": f"Bearer {KEY}"},
    method="POST",
)

print("调用 Agnes LLM 生成文案...")
with urllib.request.urlopen(req, timeout=180) as resp:
    data = json.loads(resp.read().decode('utf-8'))

text = data['choices'][0]['message']['content']
out = Path(r"E:/输出文章/内容发布/朋友圈_20260809_乙亥日事业_Agnes.md")
out.write_text(text, encoding='utf-8')
print(f"OK: {out}")
print("=" * 40)
print(text)
