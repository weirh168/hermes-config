#!/usr/bin/env python3
"""头条文章质量门检查（Refine理念③）
检查：敏感词/AI黑话/字数/结构/活人感。不合格返回非0，供cron自动重写。
用法: python article_quality_gate.py <文章md路径>
"""
import re
import sys
from pathlib import Path

# 敏感词（命理违规）
SENSITIVE = ['算命', '八字', '风水', '迷信', '改运', '转运秘法', '开光', '做法事', '招桃花',
             '化解灾', '测命', '批命', '阴阳师', '降头', '符咒', '算命先生']
# AI黑话
AI_JARGON = ['赋能', '抓手', '闭环', '颗粒度', '底层逻辑', '认知升级', '破圈', '复盘', '方法论',
             '打造', '沉淀', '矩阵', '生态', '链路', '爆款逻辑', '涨粉秘籍', '变现模型',
             '本质上是', '归根结底', '在这个快节奏的时代', '让我们一起', '综上所述']
# 翻案句（活人感禁令）
TURN_PHRASES = ['不是……而是', '并非……而是', '重要的不是', '其实不是']
# 冒号滥用（连续冒号）
COLON_PAT = re.compile(r'[：:]{2,}')

def check(path):
    text = Path(path).read_text(encoding='utf-8')
    clean = text.replace('\n', '').replace(' ', '')
    issues = []

    # 1. 敏感词
    for w in SENSITIVE:
        if w in text:
            issues.append(f"❌ 敏感词: '{w}'")

    # 2. AI黑话
    for w in AI_JARGON:
        if w in text:
            issues.append(f"⚠️ AI黑话: '{w}'")

    # 3. 翻案句
    for p in TURN_PHRASES:
        if p.replace('……', '') in text.replace('……', '') and '不是' in text and '而是' in text:
            # 简化检测：有"不是X而是Y"结构
            if re.search(r'不是.{1,20}而是', text):
                issues.append("⚠️ 翻案句: '不是…而是…'结构")
                break

    # 4. 字数（目标800-1600）
    n = len(clean)
    if n < 800:
        issues.append(f"❌ 字数不足: {n}字 (需≥800)")
    elif n > 1600:
        issues.append(f"⚠️ 字数偏多: {n}字 (建议≤1600)")

    # 5. 结构完整性
    has_title = bool(re.search(r'^#\s+\S+', text, re.M))
    has_interaction = bool(re.search(r'评论|留言|聊聊|说说你', text))
    has_num = bool(re.search(r'\d+', text))
    if not has_title:
        issues.append("❌ 缺标题")
    if not has_interaction:
        issues.append("⚠️ 缺互动引导")
    if not has_num:
        issues.append("⚠️ 缺数据/数字案例")

    # 6. 冒号滥用
    if COLON_PAT.search(text):
        issues.append("⚠️ 连续冒号")

    return issues

def main():
    if len(sys.argv) < 2:
        print("用法: python article_quality_gate.py <md路径>")
        sys.exit(2)
    issues = check(sys.argv[1])
    if issues:
        print(f"质量门: 未通过 ({len(issues)}项)")
        for i in issues:
            print(f"  {i}")
        sys.exit(1)
    else:
        print("质量门: ✅ 全部通过")
        sys.exit(0)

if __name__ == '__main__':
    main()
