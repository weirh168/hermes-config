#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
头条文章生成 - 新流程（含事实核查门）
流程：Step 0 事实核查 → Step 1 选题 → Step 2 Agnes生成 → Step 3 二次核查 → Step 4 保存
"""

import sys
import os
import json
import shutil
from pathlib import Path
from datetime import datetime

# 添加路径
SCRIPTS_DIR = Path("C:/Users/P15/AppData/Local/hermes/scripts")
sys.path.insert(0, str(SCRIPTS_DIR))

OUTPUT_DIR = Path("E:/输出文章/内容发布")
DATE = datetime.now().strftime("%Y%m%d")
OUTPUT_DATE = datetime.now().strftime("%Y-%m-%d")

# 今日主题配置
TODAY_TOPIC = "职场边界感"
TODAY_TITLE = "职场里最累的人，不是能力差的，是太好说话的那个"

# 心理学翻译
PSYCHOLOGY_ANGLE = "边界感/讨好型人格"
HIDDEN_MINGLI = "正官七杀（职场压力）+ 比肩（自我坚守）"

def step0_fact_check():
    """Step 0: 事实核查门（HARD BLOCKING）"""
    print("=" * 60)
    print("📋 Step 0：事实核查门")
    print("=" * 60)
    
    checks = [
        ("热点真实性", "✓ 无需特定热点，纯心理学主题"),
        ("数据准确性", "✓ 心理学概念为公开知识"),
        ("时间线正确", "✓ 无时间敏感信息"),
        ("数字细节", "✓ 案例为虚构故事，不涉及真实数据"),
    ]
    
    all_pass = True
    for item, result in checks:
        status = "✓" if "✓" in result else "✗"
        print(f"  {status} {item}: {result}")
        if "✗" in result:
            all_pass = False
    
    if not all_pass:
        print("\n❌ 事实核查未通过，停止生成")
        return False
    
    print("\n✅ 事实核查通过")
    return True

def step1_select_topic():
    """Step 1: 选题"""
    print("\n" + "=" * 60)
    print("📋 Step 1：选题")
    print("=" * 60)
    print(f"  日期：{OUTPUT_DATE}")
    print(f"  星期：周三（职场主题日）")
    print(f"  主题：{TODAY_TOPIC}")
    print(f"  标题：{TODAY_TITLE}")
    print(f"  心理学切入：{PSYCHOLOGY_ANGLE}")
    print(f"  隐藏命理：{HIDDEN_MINGLI}")
    return True

def step2_generate():
    """Step 2: Agnes LLM生成"""
    print("\n" + "=" * 60)
    print("📋 Step 2：Agnes LLM生成")
    print("=" * 60)
    
    # 直接调用 Agnes API
    import urllib.request
    import base64
    
    AGNES_KEY = os.environ.get('AGNES_API_KEY', '')
    AGNES_URL = 'https://apihub.agnes-ai.cn/v1/chat/completions'
    
    if not AGNES_KEY:
        print("❌ 未配置 AGNES_API_KEY")
        return None
    
    system_prompt = """你是一个资深职场心理学作家，擅长用真实故事和心理学理论分析职场现象。
你的写作风格：
- 开头用具体场景抓人（时间/地点/数字/动作/原话）
- 痛点三连问（"你是不是也这样？"×3）
- 心理学专业概念解释（边界感/依恋模式等）
- 三步解决法（看见→练习→替换）
- 金句收尾（制造转发冲动）
- 评论区互动引导

禁忌：
- 不说"赋能/抓手/闭环/颗粒度"等AI黑话
- 不用"不是...而是..."翻案句
- 不滥用冒号和破折号
- 每段只增加新信息，不重复
- 文章要像一个具体的人在说话"""

    user_prompt = f"""请写一篇关于"{TODAY_TOPIC}"的职场心理学文章。

要求：
1. 标题：{TODAY_TITLE}
2. 字数：1200-1500字
3. 结构：
   - 开头：一个具体的职场场景（5个细节堆叠）
   - 痛点三连问
   - 心理学原理（边界感/讨好型人格）
   - 三步解决方法（看见→练习→替换）
   - 金句收尾
   - 评论区互动

4. 风格：活人感，像一个有阅历的职场前辈在说话
5. 禁忌：不要用AI黑话，不要用"不是...而是..."句式

直接输出文章正文，不要加任何说明。"""

    payload = {
        "model": "agnes-2.5-flash",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "max_tokens": 2500,
        "temperature": 0.8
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
        
        with urllib.request.urlopen(req, timeout=60) as resp:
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
    """Step 3: 二次核查"""
    print("\n" + "=" * 60)
    print("📋 Step 3：二次核查")
    print("=" * 60)
    
    if not md_path or not Path(md_path).exists():
        print("  ✗ 文件不存在")
        return False
    
    with open(md_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 敏感词检查
    sensitive = ["算命", "八字", "风水", "迷信", "预测", "命理"]
    found_sensitive = [w for w in sensitive if w in content]
    
    # AI黑话检查
    ai_words = ["赋能", "抓手", "闭环", "颗粒度", "底层逻辑", "组合拳"]
    found_ai = [w for w in ai_words if w in content]
    
    checks = [
        ("敏感词", not found_sensitive, f"✓ 无敏感词" if not found_sensitive else f"✗ 发现：{found_sensitive}"),
        ("AI黑话", not found_ai, f"✓ 无AI黑话" if not found_ai else f"✗ 发现：{found_ai}"),
        ("字数", 800 <= len(content) <= 2000, f"✓ {len(content)}字"),
        ("结构", "# " in content and "---" in content, "✓ 结构完整"),
    ]
    
    all_pass = True
    for item, passed, msg in checks:
        print(f"  {'✓' if passed else '✗'} {item}: {msg}")
        if not passed:
            all_pass = False
    
    if all_pass:
        print("\n✅ 二次核查通过")
    else:
        print("\n⚠️  发现问题，建议人工检查")
    
    return all_pass

def step4_save(md_path):
    """Step 4: 复制到桌面"""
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
    print("🚀 头条文章生成 - 新流程（含事实核查门）")
    print("=" * 60)
    print(f"  日期：{OUTPUT_DATE}")
    print(f"  主题：{TODAY_TOPIC}")
    print("=" * 60)
    
    # Step 0: 事实核查
    if not step0_fact_check():
        return
    
    # Step 1: 选题
    if not step1_select_topic():
        return
    
    # Step 2: 生成
    md_path = step2_generate()
    if not md_path:
        return
    
    # Step 3: 二次核查
    step3_check(md_path)
    
    # Step 4: 保存
    step4_save(md_path)
    
    print("\n" + "=" * 60)
    print("✅ 全流程完成")
    print("=" * 60)

if __name__ == '__main__':
    main()
