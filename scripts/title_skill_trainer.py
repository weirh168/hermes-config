#!/usr/bin/env python3
"""
标题优化 Skill 自动迭代器（SkillOpt-lite）
「选手+教练」模式：选手生成标题，教练给出改进建议，迭代优化 prompt

用法: python3 title_skill_trainer.py
输出: best_title_skill.md
"""

import os, sys, json, re, time
from datetime import datetime

# ── 配置 ──
# 优先从 config.yaml 读
try:
    import yaml
    with open(os.path.expanduser("~/.hermes/config.yaml")) as f:
        _cfg = yaml.safe_load(f)
    API_KEY = _cfg.get("providers", {}).get("deepseek", {}).get("api_key", "")
except Exception:
    API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")
API_URL = "https://api.deepseek.com/v1/chat/completions"
MODEL = "deepseek-chat"  # v4 flash
EPOCHS = 3
BATCH_SIZE = 5
LEARNING_RATE = 2  # 每次最多改2处

# ── 数据 ──
TRAIN_DATA = [
    {"topic": "卧室风水：床头朝向、睡对旺十年", "good": "卧室风水：床头朝哪，睡对了旺十年", "bad": "卧室风水布局的重要性"},
    {"topic": "入户大门风水：大门朝向、财运", "good": "入户大门风水：门朝开错方向，财运从你眼皮底下溜走", "bad": "大门风水知识"},
    {"topic": "厨房风水：灶台位置、家人健康", "good": "厨房风水：灶台位置错了，全家跟着\"上火\"", "bad": "厨房风水布局"},
    {"topic": "客厅风水：明堂、沙发、运势", "good": "客厅是一家的\"明堂\"——沙发背后那堵墙，正在决定你家的运势", "bad": "客厅风水知识大全"},
    {"topic": "办公室风水：座位、升职加薪", "good": "办公室风水：座位摆对，老板主动给你加工资", "bad": "办公室风水布局建议"},
    {"topic": "阳台风水：气口、财运", "good": "阳台风水：家里最重要的\"气口\"，别只拿来晾衣服", "bad": "阳台风水注意事项"},
    {"topic": "餐厅风水：生意好坏", "good": "餐厅风水：为什么隔壁那家天天排队，你家却冷冷清清", "bad": "餐厅风水布局"},
    {"topic": "八字喜用神：命理、缺什么补什么", "good": "八字喜用神：命理师口中那个\"缺什么补什么\"，到底是怎么一回事", "bad": "喜用神知识讲解"},
    {"topic": "选房风水：楼层、朝向、户型", "good": "选房风水：售楼小姐不会告诉你的6条铁律", "bad": "买房风水指南"},
    {"topic": "门厅风水：大门、财运", "good": "门厅风水：一进门的气口，决定一家人的运势", "bad": "门厅风水设计"},
]

VAL_DATA = [
    {"topic": "自建房风水：大门朝向、选址", "good": "自建房大门朝哪开？五个选址铁律让你少走十年弯路", "bad": "自建房风水建议"},
    {"topic": "学校风水：文昌位、孩子成绩", "good": "学校风水：文昌位摆对，孩子成绩提升看得见", "bad": "文昌位布局"},
    {"topic": "寻龙点穴：龙脉、风水秘诀", "good": "寻龙点穴：风水师打死也不说的三句话，今天全讲透", "bad": "寻龙点穴介绍"},
    {"topic": "大运流年：走运时机", "good": "大运流年：什么时候走运", "bad": "大运流年讲解"},
    {"topic": "公司选址风水：选址、办公位置", "good": "公司选址风水：你的办公室选对了，公司就成功了一半", "bad": "公司选址指南"},
]

# ── 初始 skill（当前标题优化 prompt）──
INITIAL_SKILL = """你是风水头条文章的标题优化专家。请为以下文章生成5个备选标题，按点击率预测从高到低排序。

要求：
1. 口语化+悬念，避免震惊体
2. 含数字更佳
3. 字数10-30字
4. 必须包含核心关键词
5. 使用冒号、问号等标点

输出格式：每行一个标题，编号1-5。"""


# ── 工具函数 ──

def call_llm(system, prompt, temperature=0.7):
    """调用 DeepSeek API"""
    import httpx
    try:
        r = httpx.post(
            API_URL,
            headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
            json={
                "model": MODEL,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": prompt}
                ],
                "temperature": temperature,
                "max_tokens": 1024,
            },
            timeout=60
        )
        data = r.json()
        if "choices" not in data:
            return f"[ERROR: no choices] {json.dumps(data)[:200]}"
        return data["choices"][0]["message"]["content"]
    except Exception as e:
        return f"[ERROR] {e}"


def score_title(generated: str, good: str, bad: str, topic: str) -> float:
    """评分：0-1，越高越好"""
    score = 0.0
    
    # 1. 长度
    if 10 <= len(generated) <= 30:
        score += 0.15
    elif 8 <= len(generated) <= 35:
        score += 0.08
    
    # 2. 包含数字
    if re.search(r'\d', generated):
        score += 0.15
    
    # 3. 悬念/痛点词
    suspense = ['为什么', '怎么', '秘诀', '真相', '千万别', '注意', '警惕', '铁律', '秘密', '曝光', '学会']
    if any(w in generated for w in suspense):
        score += 0.15
    
    # 4. 标点丰富
    if re.search(r'[：:？?！!""\'\"、—…·]', generated):
        score += 0.1
    
    # 5. 含核心词
    topic_words = re.sub(r'[：:？?，,、]', ' ', topic).split()
    matched = sum(1 for w in topic_words if len(w) > 1 and w in generated)
    if matched >= 2:
        score += 0.15
    elif matched >= 1:
        score += 0.08
    
    # 6. 对比bad标题（更有信息量）
    if len(generated) > len(bad) * 1.2:
        score += 0.15
    if '知识' not in generated and '介绍' not in generated and '大全' not in generated:
        score += 0.1
    
    # 7. 与good标题的相似度（编辑距离）
    from difflib import SequenceMatcher
    sim = SequenceMatcher(None, generated, good).ratio()
    if sim > 0.6:
        score += 0.15
    
    return min(score, 1.0)


def evaluate_skill(skill: str, data: list, label: str) -> dict:
    """用当前 skill 在所有数据上跑分"""
    results = []
    for item in data:
        prompt = f"文章主题：{item['topic']}\n\n请生成5个备选标题。"
        response = call_llm(skill, prompt, temperature=0.8)
        
        # 提取生成的标题
        titles = []
        for line in response.split('\n'):
            line = line.strip()
            if re.match(r'^[\d\.,、\s]+[\.、]?\s*', line):
                title = re.sub(r'^[\d\.,、\s]+[\.、]?\s*', '', line)
                if title and len(title) > 4:
                    titles.append(title)
        
        if titles:
            best_title = titles[0]
        else:
            best_title = response[:30] if response else ""
        
        score = score_title(best_title, item['good'], item['bad'], item['topic'])
        results.append({"topic": item['topic'], "title": best_title, "score": score})
    
    avg = sum(r['score'] for r in results) / len(results) if results else 0
    print(f"  [{label}] 平均分: {avg:.3f} ({len(results)} 条)")
    for r in sorted(results, key=lambda x: x['score'])[:3]:
        print(f"    ⚠ {r['topic']} → {r['title'][:40]} ({r['score']:.2f})")
    return {"avg_score": avg, "results": results}


def generate_improvement(skill: str, eval_result: dict, data: list) -> str:
    """教练模型：分析失败案例，给出改进建议"""
    # 挑最差的3个
    worst = sorted(eval_result['results'], key=lambda x: x['score'])[:3]
    
    coach_prompt = f"""你是一个标题优化 prompt 教练。分析以下标题生成效果，给出 prompt 修改建议。

当前 prompt：
```
{skill}
```

效果最差的3个案例：
"""
    for w in worst:
        coach_prompt += f"""
题目：{w['topic']}
生成的标题：{w['title']}
评分：{w['score']:.2f}
"""
    
    coach_prompt += f"""
请分析：
1. 标题出了什么问题？（太长/太平淡/没悬念/没关键词）
2. 当前 prompt 缺少什么约束？
3. 给出具体的 prompt 修改建议（加一句/改一句/删一句）

输出格式：
- 问题分析：...
- 建议修改：请把以下内容加入/替换到 prompt 中
``` 
具体修改文本
```"""

    response = call_llm(
        "你是一个专业的 prompt 工程师，擅长分析并改进 AI 生成质量。分析要具体，建议要可执行。",
        coach_prompt,
        temperature=0.5
    )
    return response


def apply_improvement(skill: str, coach_output: str) -> str:
    """根据教练建议修改 skill（模拟 learning_rate=2 的 edit budget）"""
    # 提取修改建议中的核心改动
    improvement_prompt = f"""你是一个 prompt 编辑器。请根据以下分析建议，修改当前的标题生成 prompt。

当前 prompt：
```
{skill}
```

改进建议：
{coach_output}

要求：
1. 最多修改2处（learning_rate=2）
2. 不能改总长度超过50%
3. 保持原有好的部分
4. 只输出修改后的完整 prompt，不要解释

输出修改后的完整 prompt："""

    new_skill = call_llm(
        "你是一个精准的 prompt 编辑器。只输出修改后的 prompt，不做解释。",
        improvement_prompt,
        temperature=0.3
    )
    return new_skill


def main():
    print("=" * 50)
    print("🏆 标题优化 Skill 迭代器")
    print(f"   模型: {MODEL}")
    print(f"   训练: {len(TRAIN_DATA)} 条, 验证: {len(VAL_DATA)} 条")
    print(f"   轮次: {EPOCHS}")
    print(f"   时间: {datetime.now().strftime('%H:%M:%S')}")
    print("=" * 50)
    
    skill = INITIAL_SKILL
    best_skill = skill
    best_score = 0.0
    rejected_buffer = []
    
    for epoch in range(1, EPOCHS + 1):
        print(f"\n{'─' * 40}")
        print(f"🔄 Epoch {epoch}/{EPOCHS}")
        print(f"{'─' * 40}")
        
        # 选手：在训练集上跑分
        print("\n📊 训练集评估:")
        train_result = evaluate_skill(skill, TRAIN_DATA, "train")
        
        # 验证集
        print("\n📊 验证集评估:")
        val_result = evaluate_skill(skill, VAL_DATA, "val")
        
        # 检查是否改进
        if val_result['avg_score'] > best_score:
            improvement = val_result['avg_score'] - best_score
            print(f"\n✅ 改进! {best_score:.3f} → {val_result['avg_score']:.3f} (+{improvement:.3f})")
            best_skill = skill
            best_score = val_result['avg_score']
        else:
            print(f"\n⏸ 未改进 ({val_result['avg_score']:.3f} vs 最佳 {best_score:.3f})")
            rejected_buffer.append((epoch, skill, val_result['avg_score']))
            if len(rejected_buffer) >= 2:
                print("  ⚠ 连续未改进，降低 learning_rate")
        
        # 教练：分析改进
        print("\n🧠 教练分析中...")
        coach_output = generate_improvement(skill, train_result, TRAIN_DATA)
        print(f"  教练建议: {coach_output[:200]}...")
        
        # 应用修改
        print("\n✏️ 应用修改...")
        new_skill = apply_improvement(skill, coach_output)
        if new_skill and len(new_skill) > 50 and new_skill != skill:
            skill = new_skill
            print(f"  ✅ 已更新 skill ({len(skill)} chars)")
        else:
            print("  ⚠ 修改无效，保持原 skill")
        
        time.sleep(1)
    
    # ── 最终结果 ──
    print(f"\n{'=' * 50}")
    print(f"🏁 训练完成!")
    print(f"   最佳验证分: {best_score:.3f}")
    print(f"{'=' * 50}")
    
    output_path = os.path.expanduser("~/best_title_skill.md")
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(f"# 最佳标题优化 Skill\n")
        f.write(f"# 由 SkillOpt-lite 自动优化\n")
        f.write(f"# 训练时间: {datetime.now().isoformat()}\n")
        f.write(f"# 验证得分: {best_score:.3f}\n")
        f.write(f"# 训练轮次: {EPOCHS}\n\n")
        f.write(best_skill)
    
    print(f"\n📝 最佳 skill 已保存: {output_path}")
    print(f"\n当前 skill 内容:\n{best_skill}")


if __name__ == "__main__":
    main()
