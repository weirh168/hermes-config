#!/usr/bin/env python3
"""
破局有道 · 古典智慧决策辅助器
整合孙子兵法、道德经、阴符经、易经等经典智慧
"""

import argparse
import json
import sys
from pathlib import Path
from datetime import datetime

# 智慧知识库
WISDOM_DB = {
    "sun_tzu": {
        "name": "孙子兵法",
        "core_principles": [
            {"id": "s1", "name": "知己知彼", "quote": "知彼知己，百战不殆", "apply": "市场调研、竞品分析"},
            {"id": "s2", "name": "避实击虚", "quote": "避其锐气，击其惰归", "apply": "差异化竞争、细分市场"},
            {"id": "s3", "name": "运筹帷幄", "quote": "多算胜，少算不胜", "apply": "战略规划、资源分配"},
            {"id": "s4", "name": "速战速决", "quote": "兵贵胜，不贵久", "apply": "MVP验证、快速迭代"},
            {"id": "s5", "name": "不战而屈", "quote": "上兵伐谋，其次伐交", "apply": "品牌Build、生态合作"}
        ],
        "five_factors": ["道", "天", "地", "将", "法"],
        "applications": ["创业决策", "竞争策略", "风险管理"]
    },
    "dao_de_jing": {
        "name": "道德经",
        "core_principles": [
            {"id": "d1", "name": "道法自然", "quote": "人法地，地法天，天法道，道法自然", "apply": "顺应趋势、顺势而为"},
            {"id": "d2", "name": "上善若水", "quote": "上善若水，水善利万物而不争", "apply": "服务用户、不争之争"},
            {"id": "d3", "name": "无为而治", "quote": "为学日益，为道日损", "apply": "极简主义、聚焦核心"},
            {"id": "d4", "name": "反者道之动", "quote": "祸兮福之所倚，福兮祸之所伏", "apply": "危机意识、辩证思维"},
            {"id": "d5", "name": "知足不辱", "quote": "知足不辱，知止不殆", "apply": "边界意识、风险控制"}
        ],
        "seven_virtues": ["居善地", "心善渊", "与善仁", "言善信", "政善治", "事善能", "动善时"],
        "applications": ["品牌建设", "长期战略", "团队管理"]
    },
    "yi_jing": {
        "name": "易经",
        "core_principles": [
            {"id": "y1", "name": "变易", "quote": "生生之谓易", "apply": "拥抱变化、灵活应变"},
            {"id": "y2", "name": "不易", "quote": "易有太极，是生两仪", "apply": "把握本质、坚持原则"},
            {"id": "y3", "name": "简易", "quote": "大道至简", "apply": "简单高效、回归本质"}
        ],
        "hexagrams": {
            "乾": {"meaning": "创始", "advice": "自强不息", "timing": "初创期"},
            "坤": {"meaning": "顺承", "advice": "厚德载物", "timing": "跟随期"},
            "屯": {"meaning": "初生", "advice": "艰难创业", "timing": "起步期"},
            "蒙": {"meaning": "启蒙", "advice": "学习求知", "timing": "成长期"}
        },
        "applications": ["时机判断", "变化应对", "决策辅助"]
    },
    "yin_fu_jing": {
        "name": "阴符经",
        "core_principles": [
            {"id": "i1", "name": "观天之道", "quote": "观天之道，执天之行", "apply": "趋势研判"},
            {"id": "i2", "name": "天地盗机", "quote": "天地，万物之盗", "apply": "资源洞察"},
            {"id": "i3", "name": "三盗既宜", "quote": "三盗既宜，三才既安", "apply": "风险平衡"}
        ],
        "applications": ["时机把握", "风险评估"]
    },
    "gui_gu_zi": {
        "name": "鬼谷子",
        "core_principles": [
            {"id": "g1", "name": "捭阖之道", "quote": "捭阖者，天地之道", "apply": "开口闭口策略"},
            {"id": "g2", "name": "反应之术", "quote": "反应者，反复印也", "apply": "信息获取技巧"},
            {"id": "g3", "name": "内揵之法", "quote": "内揵者，因势而为", "apply": "建立信任关系"}
        ],
        "eight_techniques": ["飞箝", "忤合", "揣篇", "摩篇", "权篇", "谋篇", "决篇", "符言"],
        "applications": ["谈判沟通", "客户关系", "游说技巧"]
    }
}

def analyze_by_problem(problem_type, query):
    """根据问题类型选择智慧框架"""
    
    type_mapping = {
        "创业": ["sun_tzu", "yi_jing"],
        "竞争": ["sun_tzu", "gui_gu_zi"],
        "品牌": ["dao_de_jing", "yi_jing"],
        "时机": ["yin_fu_jing", "yi_jing"],
        "风险": ["sun_tzu", "yin_fu_jing"],
        "谈判": ["gui_gu_zi"],
        "管理": ["dao_de_jing", "sun_tzu"]
    }
    
    selected_wisdom = []
    for key in type_mapping.keys():
        if key in query or key in problem_type:
            selected_wisdom.extend(type_mapping[key])
    
    if not selected_wisdom:
        selected_wisdom = ["sun_tzu", "dao_de_jing"]  # 默认使用兵家和道家
    
    return selected_wisdom

def generate_advisory(wisdom_keys, query, problem_type="综合决策"):
    """生成智慧建议"""
    
    results = []
    
    for key in wisdom_keys:
        if key not in WISDOM_DB:
            continue
            
        wisdom = WISDOM_DB[key]
        
        # 提取核心原则
        principles = wisdom.get("core_principles", [])
        
        # 生成应用建议
        suggestions = []
        for p in principles[:3]:  # 取前3条原则
            suggestions.append({
                "principle": p["name"],
                "quote": p["quote"],
                "application": p["apply"],
                "context": f"针对{query}的建议：{p['apply']}"
            })
        
        results.append({
            "wisdom_source": wisdom["name"],
            "core_principles": principles,
            "suggestions": suggestions
        })
    
    return results

def format_report(wisdom_results, query, problem_type):
    """格式化报告"""
    
    report = f"""
# 【破局有道】智慧分析报告

## 一、问题诊断
- 问题类型：{problem_type}
- 核心问题：{query}
- 分析框架：古典智慧 + 现代决策

## 二、古典智慧启示
"""
    
    for r in wisdom_results:
        report += f"\n### {r['wisdom_source']}\n\n"
        report += "| 原则 | 原文 | 应用建议 |\n|------|------|---------|\n"
        for s in r['suggestions']:
            report += f"| {s['principle']} | {s['quote']} | {s['application']} |\n"
    
    report += """
## 三、综合建议

### 立即行动
1. 明确核心矛盾，找准突破口
2. 评估自身优劣势，做到知己知彼
3. 制定分阶段行动计划

### 风险提示
1. 避免盲目冒进，等待最佳时机
2. 关注市场变化，灵活调整策略
3. 控制风险边界，留有余地

### 长期规划
1. 建立核心竞争力，厚积薄发
2. 培养团队能力，无为而治
3. 坚持长期主义，顺势而为
"""
    
    report += f"""
━━━━━━━━━━━━━━━
报告生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}
分析智能体：指挥官 + 古典智慧库
━━━━━━━━━━━━━━━
"""
    
    return report

def main():
    parser = argparse.ArgumentParser(description='破局有道 · 古典智慧决策辅助器')
    parser.add_argument('--type', '-t', default='综合决策', help='问题类型')
    parser.add_argument('--query', '-q', required=True, help='具体问题描述')
    parser.add_argument('--output', '-o', default=None, help='输出文件路径')
    parser.add_argument('--json', action='store_true', help='输出JSON格式')
    
    args = parser.parse_args()
    
    # 分析并生成建议
    wisdom_keys = analyze_by_problem(args.type, args.query)
    wisdom_results = generate_advisory(wisdom_keys, args.query, args.type)
    
    if args.json:
        output = {
            "problem_type": args.type,
            "query": args.query,
            "wisdom_sources": wisdom_keys,
            "results": wisdom_results,
            "generated_at": datetime.now().isoformat()
        }
        print(json.dumps(output, ensure_ascii=False, indent=2))
    else:
        report = format_report(wisdom_results, args.query, args.type)
        print(report)
        
        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(report)
            print(f"\n报告已保存到: {args.output}")

if __name__ == "__main__":
    main()
