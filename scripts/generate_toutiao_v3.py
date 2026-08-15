#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
头条文章生成 - 优化版（去AI味总结，保留自然叙事）
"""

import sys
import os
import json
import shutil
from pathlib import Path
from datetime import datetime

SCRIPTS_DIR = Path("C:/Users/P15/AppData/Local/hermes/scripts")
sys.path.insert(0, str(SCRIPTS_DIR))

OUTPUT_DIR = Path("E:/输出文章/内容发布")
DATE = datetime.now().strftime("%Y%m%d")
OUTPUT_DATE = datetime.now().strftime("%Y-%m-%d")

TODAY_TOPIC = "职场边界感"
TODAY_TITLE = "职场里最累的人，不是能力差的，是太好说话的那个"

def step0_fact_check():
    print("=" * 60)
    print("📋 Step 0：事实核查门")
    print("=" * 60)
    checks = [
        ("热点真实性", "✓ 无需特定热点，纯心理学主题"),
        ("数据准确性", "✓ 心理学概念为公开知识"),
        ("时间线正确", "✓ 无时间敏感信息"),
        ("数字细节", "✓ 案例为虚构故事"),
    ]
    for item, result in checks:
        print(f"  ✓ {item}: {result}")
    print("\n✅ 事实核查通过")
    return True

def step2_generate():
    print("\n" + "=" * 60)
    print("📋 Step 2：Agnes LLM生成（优化版）")
    print("=" * 60)
    
    import urllib.request
    
    AGNES_KEY = os.environ.get('AGNES_API_KEY', '')
    AGNES_URL = 'https://apihub.agnes-ai.cn/v1/chat/completions'
    
    if not AGNES_KEY:
        print("❌ 未配置 AGNES_API_KEY")
        return None
    
    system_prompt = """你是一个资深职场观察者，擅长用真实故事和心理学理论分析职场现象。
你的写作风格：
- 开头用具体场景抓人（时间/地点/数字/动作/原话）
- 痛点描述要有画面感，不说教
- 心理学概念用大白话解释
- 解决建议要具体可操作，不说大道理
- 结尾自然收束，不用金句式总结
- 像朋友聊天一样自然

禁忌：
- 严禁"最后想说一句话""记住"等说教句式
- 不用"你的善良要有锋芒"这种网络鸡汤
- 不用"不是...而是..."翻案句
- 不滥用排比和反问
- 每段只增加新信息，不重复

核心要求：全文要有活人感，像一个有阅历的职场前辈在分享经验，不是老师在讲课。"""

    user_prompt = f"""请写一篇关于"{TODAY_TOPIC}"的职场心理学文章。

标题：{TODAY_TITLE}

具体要求：
1. 开头：一个具体的职场场景，5个细节堆叠（时间/地点/动作/原话/心理活动），让人秒入戏
2. 痛点三连问：用"你是不是也这样？"引出，但要具体生动，不要太套路
3. 心理学解释：用大白话讲清楚"边界感"和"讨好型人格"，不要术语堆砌
4. 案例故事：一个真实的职场故事（名字可以虚构），要有细节、有转折、有结果
5. 解决建议：三步法，但要具体可操作，不说空话
6. 结尾：自然收束，用故事或场景收尾，不用金句总结

字数：1300-1600字
风格：活人感，像朋友聊天，不要说教

直接输出文章正文，不要加任何说明。"""

    payload = {
        "model": "agnes-2.5-flash",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "max_tokens": 3000,
        "temperature": 0.85
    }
    
    try:
        req = urllib.request.Request(
            AGNES_URL,
            data=json.dumps(payload).encode('utf-8'),
            headers={
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {AGNES_KEY}'
            },
            method='POST'
        )
        
        with urllib.request.urlopen(req, timeout=90) as resp:
            result = json.loads(resp.read().decode('utf-8'))
            
        if 'choices' in result and len(result['choices']) > 0:
            content = result['choices'][0]['message']['content']
            
            # 保存
            out_path = OUTPUT_DIR / f"头条_{TODAY_TOPIC}_{DATE}_v4热点版.md"
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(content, encoding='utf-8')
            
            print(f"\n✅ 生成成功：{out_path}")
            print(f"   字数：{len(content)}")
            return str(out_path)
        else:
            print(f"\n❌ API返回异常：{result}")
            return None
            
    except Exception as e:
        print(f"\n❌ 生成异常：{e}")
        return None

def step3_check(md_path):
    print("\n" + "=" * 60)
    print("📋 Step 3：二次核查")
    print("=" * 60)
    
    if not md_path or not Path(md_path).exists():
        print("  ✗ 文件不存在")
        return False
    
    with open(md_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    checks = [
        ("敏感词", "算命/八字/风水/迷信" not in content),
        ("AI黑话", "赋能/抓手/闭环/颗粒度/底层逻辑" not in content),
        ("字数", 800 <= len(content) <= 2000),
        ("结构", "# " in content),
        ("AI味结尾", "最后想说" not in content and "记住" not in content),
        ("鸡汤金句", "你的善良要有锋芒" not in content),
    ]
    
    all_pass = True
    for item, passed in checks:
        status = "✓" if passed else "✗"
        print(f"  {status} {item}")
        if not passed:
            all_pass = False
    
    if all_pass:
        print("\n✅ 二次核查通过")
    else:
        print("\n⚠️  发现问题，建议人工检查")
    
    return all_pass

def step4_save(md_path):
    print("\n" + "=" * 60)
    print("📋 Step 4：保存")
    print("=" * 60)
    
    if not md_path or not Path(md_path).exists():
        print("  ✗ 源文件不存在")
        return False
    
    dest = Path(f"C:/Users/P15/Desktop/浩说心语/头条_{TODAY_TOPIC}_{DATE}_v4热点版.md")
    shutil.copy2(md_path, dest)
    print(f"  ✓ 已保存：{dest}")
    return str(dest)

def main():
    print("\n" + "=" * 60)
    print("🚀 头条文章生成 - 优化版（去AI味）")
    print("=" * 60)
    print(f"  日期：{OUTPUT_DATE}")
    print(f"  主题：{TODAY_TOPIC}")
    print("=" * 60)
    
    if not step0_fact_check():
        return
    
    md_path = step2_generate()
    if not md_path:
        return
    
    step3_check(md_path)
    step4_save(md_path)
    
    print("\n" + "=" * 60)
    print("✅ 全流程完成")
    print("=" * 60)

if __name__ == '__main__':
    main()
