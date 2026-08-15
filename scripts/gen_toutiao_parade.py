#!/usr/bin/env python3
"""生成头条文章 - 父母养老主题 (v3标准)"""
import base64
import json
import urllib.request
from pathlib import Path
import time

# 配置
KEY = base64.b64decode(Path.home().joinpath('.hermes/.agnes_key_b64').read_text().strip()).decode()
BASE = "https://apihub.agnes-ai.cn/v1"
MODEL = "agnes-2.5-flash"
OUTPUT_DIR = Path(r"C:/Users/P15/Desktop/浩说心语")
IMG_DIR = Path(r"E:/输出文章/图片/父母养老_插图")

def generate_article():
    """生成父母养老主题文章"""
    system_prompt = """你是资深自媒体爆款作者，擅长写情感共鸣类头条文章。

【文章要求】
1. 标题：自嘲人设+数字+出路，参考《除了烂命一条》风格
2. 开头≥5个具体细节（时间/地点/金额/动作/原话）
3. 情绪曲线：绝望→希望→坚持→升华
4. 金句：态度型，可截图传播
5. 结尾互动提问
6. 全文1200-1500字
7. 隐藏命理内核：孝道/亲情/人生无常（不出现命理术语）

【人设】
- 身份：异地打工者，36岁
- 痛点：父亲住院无人照顾，自己远在千里之外
- 细节：电话费/车票钱/医院账单/工资条

【活人感规则】
- 新段落必须增加新东西
- 白话打底，长短句交错
- 严禁AI黑话、冒号滥用、破折号滥用
- 用具体数字托住文章

请生成完整文章，直接输出正文，不要加任何标记。"""
    
    user_prompt = """今天写一篇关于"父母养老"的主题文章。

核心故事线：
- 开头：深夜接到医院电话，父亲突发疾病
- 绝望：距离800公里，请假扣工资，经济压力
- 转机：回家照顾，发现父亲隐瞒病情
- 坚持：每天陪护，记录数据，学习护理
- 升华：理解父母的不易，人生无常

请生成文章，输出纯文本，不要加标题标记或章节分隔。"""
    
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "max_tokens": 3000,
        "temperature": 0.8,
    }
    
    print("调用 Agnes LLM 生成文章...")
    req = urllib.request.Request(
        f"{BASE}/chat/completions",
        data=json.dumps(payload).encode('utf-8'),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {KEY}"},
        method="POST"
    )
    
    with urllib.request.urlopen(req, timeout=300) as resp:
        data = json.loads(resp.read().decode('utf-8'))
    
    text = data['choices'][0]['message']['content'].strip()
    return text

if __name__ == "__main__":
    article = generate_article()
    print(f"\n✅ 文章生成成功，字数：{len(article)}")
    
    # 保存md
    md_path = OUTPUT_DIR / "头条_父母养老_v3.md"
    md_path.write_text(article, encoding='utf-8')
    print(f"💾 MD已保存：{md_path}")
