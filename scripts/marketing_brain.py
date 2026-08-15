#!/usr/bin/env python3
"""
营销推广智能智脑 v1.0
所有营销方案必须先通过智脑分析，再出具体策划

核心: 中国古典智慧 × 现代营销理论
"""

import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional

# ============== 古典智慧库 ==============

CLASSICAL_WISDOM = {
    # 论语 - 客户关系与信任建立
    "论语": {
        "core": "学而时习之，不亦说乎？有朋自远方来，不亦乐乎？",
        "modern_meaning": "持续学习+口碑传播",
        "principles": [
            {"id": "L01", "name": "学习实践", "wisdom": "学而时习之", "marketing": "持续学习产品知识，实践客户服务"},
            {"id": "L02", "name": "口碑传播", "wisdom": "有朋自远方来", "marketing": "满意客户带来新客户，口碑是最好的营销"},
            {"id": "L03", "name": "品牌耐心", "wisdom": "人不知而不愠", "marketing": "不因短期不理解而急躁，坚持长期价值"},
            {"id": "L04", "name": "行动证明", "wisdom": "君子欲讷于言而敏于行", "marketing": "用产品质量证明，而非广告吹嘘"},
            {"id": "L05", "name": "客户体验", "wisdom": "己所不欲，勿施于人", "marketing": "不做的不要强加给客户，体验优先"},
        ]
    },
    # 道德经 - 品牌定位与差异化
    "道德经": {
        "core": "上善若水。水善利万物而不争",
        "modern_meaning": "利他思维+不争之争",
        "principles": [
            {"id": "D01", "name": "利他思维", "wisdom": "上善若水", "marketing": "产品真正帮助客户解决问题，利他即利己"},
            {"id": "D02", "name": "不争之争", "wisdom": "夫唯不争，故天下莫能与之争", "marketing": "不直接竞争，创造新市场空间，蓝海策略"},
            {"id": "D03", "name": "低位思维", "wisdom": "处众人之所恶", "marketing": "放下身段，关注客户真实需求"},
            {"id": "D04", "name": "简约传播", "wisdom": "大音希声，大象无形", "marketing": "最好的品牌是无形中建立信任，不是大声吆喝"},
            {"id": "D05", "name": "专注本质", "wisdom": "为道日损", "marketing": "减少信息噪音，聚焦核心价值"},
        ]
    },
    # 孙子兵法 - 市场竞争策略
    "孙子兵法": {
        "core": "知己知彼，百战不殆",
        "modern_meaning": "竞争分析+战略制定",
        "principles": [
            {"id": "S01", "name": "知己知彼", "wisdom": "知己知彼，百战不殆", "marketing": "清楚自己的优势劣势，了解竞争对手策略"},
            {"id": "S02", "name": "差异化竞争", "wisdom": "兵者，诡道也", "marketing": "不正面硬刚，寻找竞争对手盲区"},
            {"id": "S03", "name": "品牌壁垒", "wisdom": "不战而屈人之兵", "marketing": "建立护城河，品牌忠诚是最好的壁垒"},
            {"id": "S04", "name": "正合奇胜", "wisdom": "凡战者，以正合，以奇胜", "marketing": "常规产品+创新营销=竞争优势"},
            {"id": "S05", "name": "灵活应变", "wisdom": "兵形象水，水之形避高而趋下", "marketing": "根据市场变化调整策略，顺势而为"},
            {"id": "S06", "name": "速战速决", "wisdom": "兵贵胜，不贵久", "marketing": "快速验证，敏捷迭代，避免长期消耗"},
        ]
    },
    # 庄子 - 内容营销与受众理解
    "庄子": {
        "core": "井蛙不可以语于海者，拘于虚也",
        "modern_meaning": "理解受众+故事营销",
        "principles": [
            {"id": "Z01", "name": "理解客户", "wisdom": "井蛙不可以语海", "marketing": "理解客户认知背景，用他们能理解的方式沟通"},
            {"id": "Z02", "name": "故事营销", "wisdom": "寓言故事，以小见大", "marketing": "用故事引发共鸣，而非枯燥说教"},
            {"id": "Z03", "name": "专注价值", "wisdom": "吾生也有涯，而知也无涯", "marketing": "专注核心价值，不要贪多求全"},
            {"id": "Z04", "name": "给予空间", "wisdom": "相濡以沫不如相忘于江湖", "marketing": "给客户自由选择的空间，不强求"},
        ]
    },
    # 周易 - 趋势把握与变化响应
    "周易": {
        "core": "穷则变，变则通，通则久",
        "modern_meaning": "趋势把握+灵活应变",
        "principles": [
            {"id": "Y01", "name": "快速响应", "wisdom": "穷则变，变则通", "marketing": "市场变化时要快速调整策略"},
            {"id": "Y02", "name": "持续进步", "wisdom": "天行健，君子以自强不息", "marketing": "持续学习，持续迭代优化"},
            {"id": "Y03", "name": "厚积薄发", "wisdom": "地势坤，君子以厚德载物", "marketing": "积累口碑，品牌建设要长期主义"},
            {"id": "Y04", "name": "时位把握", "wisdom": "时止则止，时行则行", "marketing": "把握时机，顺势而为"},
        ]
    },
    # 儒家 - 信任营销与长期主义
    "儒家": {
        "core": "言必信，行必果",
        "modern_meaning": "诚信为本+长期主义",
        "principles": [
            {"id": "R01", "name": "诚信为本", "wisdom": "言必信，行必果", "marketing": "承诺必达，建立信任是品牌基石"},
            {"id": "R02", "name": "真诚营销", "wisdom": "诚者，天之道也", "marketing": "真诚是品牌的核心价值，不夸大不虚假"},
            {"id": "R03", "name": "本质优先", "wisdom": "君子务本，本立而道生", "marketing": "专注产品本质，其他自然而来"},
        ]
    },
    # 法家 - 公平竞争与规则透明
    "法家": {
        "core": "法不阿贵，绳不挠曲",
        "modern_meaning": "公平竞争+与时俱进",
        "principles": [
            {"id": "F01", "name": "公平对待", "wisdom": "法不阿贵", "marketing": "公平对待所有客户，价格透明规则清晰"},
            {"id": "F02", "name": "与时俱进", "wisdom": "世异则事异，事异则备变", "marketing": "市场变化，策略要变，灵活调整"},
        ]
    },
    # 兵家 - 差异化竞争
    "兵家": {
        "core": "避实击虚",
        "modern_meaning": "差异化+灵活应变",
        "principles": [
            {"id": "B01", "name": "避开强项", "wisdom": "避实击虚", "marketing": "避开竞争对手强项，攻击其弱点"},
            {"id": "B02", "name": "灵活应变", "wisdom": "因敌变化而取胜", "marketing": "根据市场调整策略，不墨守成规"},
        ]
    }
}

# ============== 分析框架 ==============

SWOT_FRAMEWORK = {
    "strengths": "内部优势 - 知己",
    "weaknesses": "内部劣势 - 知己",
    "opportunities": "外部机会 - 知彼",
    "threats": "外部威胁 - 知彼"
}

MARKETING_MIX = {
    "product": "产品 - 本立而道生",
    "price": "价格 - 义利兼顾",
    "place": "渠道 - 经世致用",
    "promotion": "推广 - 和而不同"
}

# ============== 智脑核心类 ==============

class MarketingBrain:
    """营销推广智能智脑"""
    
    def __init__(self):
        self.wisdom = CLASSICAL_WISDOM
        self.history = []
        
    def analyze(self, problem: str, context: Optional[Dict] = None) -> Dict:
        """
        分析营销问题，输出智慧洞察
        """
        context = context or {}
        analysis = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "problem": problem,
            "classical_wisdom": self._apply_wisdom(problem),
            "swot": self._swot_analysis(problem, context),
            "strategy": self._generate_strategy(problem, context),
            "principles": self._extract_principles(problem),
            "recommendations": self._generate_recommendations(problem, context)
        }
        self.history.append(analysis)
        return analysis
    
    def _apply_wisdom(self, problem: str) -> List[Dict]:
        """应用古典智慧分析"""
        results = []
        
        # 论语 - 客户关系
        if any(k in problem for k in ["客户", "用户", "信任", "口碑", "服务", "体验"]):
            results.append({
                "source": "论语",
                "principle": "己所不欲，勿施于人",
                "application": f"针对'{problem}'，应用客户关系原则",
                "action": "建立客户信任，提供真实价值，口碑传播"
            })
        
        # 道德经 - 品牌定位
        if any(k in problem for k in ["定位", "差异化", "竞争", "市场", "品牌"]):
            results.append({
                "source": "道德经",
                "principle": "上善若水，不争而善胜",
                "application": f"针对'{problem}'，应用差异化定位",
                "action": "避开正面竞争，创造独特价值，利他思维"
            })
        
        # 孙子兵法 - 竞争策略
        if any(k in problem for k in ["策略", "竞争", "对手", "市场", "分析"]):
            results.append({
                "source": "孙子兵法",
                "principle": "知己知彼，百战不殆",
                "application": f"针对'{problem}'，应用竞争分析",
                "action": "分析自身优劣势和竞争对手，SWOT分析"
            })
        
        # 庄子 - 内容营销
        if any(k in problem for k in ["内容", "故事", "传播", "文案", "视频", "脚本"]):
            results.append({
                "source": "庄子",
                "principle": "井蛙不可以语于海",
                "application": f"针对'{problem}'，应用内容策略",
                "action": "理解受众认知背景，用故事引发共鸣"
            })
        
        # 周易 - 趋势把握
        if any(k in problem for k in ["趋势", "变化", "时机", "热点", "创新"]):
            results.append({
                "source": "周易",
                "principle": "穷则变，变则通",
                "application": f"针对'{problem}'，应用趋势把握",
                "action": "快速响应市场变化，顺势而为"
            })
        
        # 儒家 - 信任建设
        if any(k in problem for k in ["品牌", "信任", "口碑", "长期", "形象"]):
            results.append({
                "source": "儒家",
                "principle": "言必信，行必果",
                "application": f"针对'{problem}'，应用信任建设",
                "action": "诚信为本，长期主义，真诚营销"
            })
        
        # 法家 - 规则透明
        if any(k in problem for k in ["规则", "公平", "价格", "透明"]):
            results.append({
                "source": "法家",
                "principle": "法不阿贵",
                "application": f"针对'{problem}'，应用公平竞争",
                "action": "规则透明，公平对待，与时俱进"
            })
        
        # 兵家 - 差异化
        if any(k in problem for k in ["避开", "弱点", "优势", "盲区"]):
            results.append({
                "source": "兵家",
                "principle": "避实击虚",
                "application": f"针对'{problem}'，应用差异化策略",
                "action": "避开强项，攻击弱点，灵活应变"
            })
        
        return results if results else [{"source": "综合智慧", "principle": "以上皆适用", "application": problem, "action": "综合运用古典智慧"}]
    
    def _swot_analysis(self, problem: str, context: Dict) -> Dict:
        """SWOT分析"""
        return {
            "strengths": context.get("strengths", ["需要分析自身优势"]),
            "weaknesses": context.get("weaknesses", ["需要分析自身劣势"]),
            "opportunities": context.get("opportunities", ["需要分析市场机会"]),
            "threats": context.get("threats", ["需要分析竞争风险"])
        }
    
    def _generate_strategy(self, problem: str, context: Dict) -> Dict:
        """生成策略"""
        strategy = {
            "core_principle": "",
            "approach": "",
            "tactics": []
        }
        
        # 根据问题类型选择核心原则
        if "产品" in problem:
            strategy["core_principle"] = "本立而道生 - 产品本质优先"
            strategy["approach"] = "聚焦产品价值，而非营销噱头"
        elif "品牌" in problem:
            strategy["core_principle"] = "厚德载物 - 长期积累"
            strategy["approach"] = "建立品牌信任，不急功近利"
        elif "竞争" in problem or "对手" in problem:
            strategy["core_principle"] = "避实击虚 - 差异化竞争"
            strategy["approach"] = "避开强项，攻击弱点"
        elif "内容" in problem or "传播" in problem:
            strategy["core_principle"] = "大音希声 - 简约有力"
            strategy["approach"] = "少即是多，直击核心"
        elif "客户" in problem or "用户" in problem:
            strategy["core_principle"] = "己所不欲勿施于人 - 客户体验"
            strategy["approach"] = "从客户角度出发，提供真实价值"
        else:
            strategy["core_principle"] = "知己知彼 - 全面分析"
            strategy["approach"] = "综合分析内外部环境"
        
        return strategy
    
    def _extract_principles(self, problem: str) -> List[str]:
        """提取核心原则编码"""
        principles = []
        
        keywords = {
            "客户": ["L01", "L02", "L05", "R01"],
            "产品": ["R03", "D01"],
            "品牌": ["Y03", "R02"],
            "竞争": ["S01", "B01"],
            "内容": ["Z01", "D04"],
            "传播": ["D04", "Z02"],
            "策略": ["S04", "Y04"],
            "趋势": ["Y01", "Y04"]
        }
        
        for key, codes in keywords.items():
            if key in problem:
                principles.extend(codes)
        
        return list(set(principles))
    
    def _generate_recommendations(self, problem: str, context: Dict) -> List[Dict]:
        """生成具体建议"""
        recommendations = []
        
        # 基础建议
        recommendations.append({
            "priority": 1,
            "category": "分析",
            "action": "进行SWOT分析",
            "wisdom": "知己知彼",
            "source": "孙子兵法"
        })
        
        # 根据问题类型给出建议
        if "产品" in problem:
            recommendations.append({
                "priority": 2,
                "category": "产品",
                "action": "聚焦产品本质价值",
                "wisdom": "君子务本",
                "source": "儒家"
            })
            recommendations.append({
                "priority": 3,
                "category": "价值",
                "action": "真正解决客户痛点",
                "wisdom": "上善若水",
                "source": "道德经"
            })
        
        if "品牌" in problem:
            recommendations.append({
                "priority": 2,
                "category": "品牌",
                "action": "建立长期信任",
                "wisdom": "言必信行必果",
                "source": "儒家"
            })
            recommendations.append({
                "priority": 3,
                "category": "积累",
                "action": "厚积薄发，不急功近利",
                "wisdom": "地势坤，君子以厚德载物",
                "source": "周易"
            })
        
        if "内容" in problem or "文案" in problem:
            recommendations.append({
                "priority": 2,
                "category": "内容",
                "action": "理解受众认知背景",
                "wisdom": "井蛙不可以语海",
                "source": "庄子"
            })
            recommendations.append({
                "priority": 3,
                "category": "表达",
                "action": "简约有力，少即是多",
                "wisdom": "大音希声",
                "source": "道德经"
            })
        
        if "客户" in problem or "用户" in problem:
            recommendations.append({
                "priority": 2,
                "category": "体验",
                "action": "从客户角度思考",
                "wisdom": "己所不欲勿施于人",
                "source": "论语"
            })
            recommendations.append({
                "priority": 3,
                "category": "口碑",
                "action": "创造超预期体验",
                "wisdom": "有朋自远方来",
                "source": "论语"
            })
        
        # 默认建议
        if not any(r["category"] in ["产品", "品牌", "内容", "体验"] for r in recommendations):
            recommendations.append({
                "priority": 2,
                "category": "策略",
                "action": "制定差异化竞争策略",
                "wisdom": "避实击虚",
                "source": "兵家"
            })
        
        return sorted(recommendations, key=lambda x: x["priority"])
    
    def generate_report(self, problem: str, context: Optional[Dict] = None) -> str:
        """生成完整分析报告"""
        analysis = self.analyze(problem, context or {})
        
        report = f"""
╔══════════════════════════════════════════════════════════════╗
║           营销推广智能智脑 - 分析报告                         ║
╠══════════════════════════════════════════════════════════════╣
║ 时间: {analysis['timestamp']}
║ 问题: {analysis['problem']}
╚══════════════════════════════════════════════════════════════╝

【古典智慧洞察】
"""
        
        for w in analysis["classical_wisdom"]:
            report += f"""
┌─ {w['source']} ──────────────────────────────────────┐
│ 核心: {w['principle']}
│ 应用: {w['application']}
│ 行动: {w['action']}
└────────────────────────────────────────────────────────────┘
"""
        
        report += """
【SWOT分析】
"""
        for k, v in analysis["swot"].items():
            report += f"  {k.upper()}: {v}\n"
        
        report += f"""
【策略核心】
  原则: {analysis['strategy']['core_principle']}
  方向: {analysis['strategy']['approach']}

【优先级建议】
"""
        for i, rec in enumerate(analysis["recommendations"], 1):
            report += f"""
  {i}. [{rec['category']}] {rec['action']}
     智慧: {rec['wisdom']} ({rec['source']})
"""
        
        report += """
╔══════════════════════════════════════════════════════════════╗
║ 智脑提示: 所有营销方案必须通过此分析后再出具体策划            ║
╚══════════════════════════════════════════════════════════════╝
"""
        return report


# ============== 命令行接口 ==============

def main():
    """命令行接口"""
    if len(sys.argv) < 2:
        print("营销推广智能智脑 v1.0")
        print("用法:")
        print("  python3 marketing_brain.py analyze <问题描述> [JSON上下文]")
        print("  python3 marketing_brain.py report <问题描述>")
        print("  python3 marketing_brain.py principles [关键词]")
        sys.exit(1)
    
    brain = MarketingBrain()
    cmd = sys.argv[1]
    
    if cmd == "analyze":
        problem = sys.argv[2]
        context = json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}
        analysis = brain.analyze(problem, context)
        print(json.dumps(analysis, ensure_ascii=False, indent=2))
    
    elif cmd == "report":
        problem = sys.argv[2]
        context = {}
        # 如果有上下文参数，读取JSON文件
        if len(sys.argv) > 3:
            try:
                with open(sys.argv[3], 'r', encoding='utf-8') as f:
                    context = json.load(f)
            except Exception as e:
                print(f"警告: 无法读取上下文文件: {e}", file=sys.stderr)
        report = brain.generate_report(problem, context)
        print(report)
    
    elif cmd == "principles":
        keyword = sys.argv[2] if len(sys.argv) > 2 else ""
        principles = brain._extract_principles(keyword)
        print(f"匹配原则编码: {principles}")
        for code in principles:
            for source, data in brain.wisdom.items():
                for p in data["principles"]:
                    if p["id"] == code:
                        print(f"  [{code}] {p['name']}: {p['wisdom']} → {p['marketing']}")
    
    else:
        print(f"未知命令: {cmd}")


if __name__ == "__main__":
    main()
