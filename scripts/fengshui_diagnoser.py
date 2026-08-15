#!/usr/bin/env python3
"""
风水快速诊断工具
基于决策树的问题定位与方案推荐
"""

import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Tuple

# 问题-原因映射表
PROBLEM_CAUSE_MAP = {
    "财运不佳": [
        "财位受冲",
        "财位被压",
        "财位空缺",
        "水流方向不对",
        "明堂狭窄"
    ],
    "健康出问题": [
        "卧室受煞",
        "床位不当",
        "空气不流通",
        "光线不足",
        "卧室在凶位"
    ],
    "事业受阻": [
        "靠山不稳",
        "青龙位弱",
        "座位朝向不对",
        "背后有门/窗",
        "前方有煞"
    ],
    "人际关系差": [
        "卫生间冲门",
        "尖角对门",
        "门对门",
        "邻居关系不和",
        "气场混乱"
    ],
    "破财漏财": [
        "财位漏水",
        "抽屉常开",
        "钱财外露",
        "破财位受冲",
        "门窗过多"
    ],
    "夫妻感情不和": [
        "卧室横梁",
        "镜子对床",
        "床位不正",
        "夫妻宫受冲",
        "卧室在凶位"
    ],
    "孩子学业差": [
        "文昌位受污",
        "书桌朝向不对",
        "光线不足",
        "文昌位被压",
        "卧室在凶位"
    ]
}

# 解决方案映射表
SOLUTION_MAP = {
    "路冲": {"method": "屏风/绿植遮挡", "cost": "低", "effect": "中", "duration": "长期"},
    "天斩煞": {"method": "凸面镜反射", "cost": "中", "effect": "中", "duration": "长期"},
    "横梁压顶": {"method": "吊顶包裹/避开", "cost": "中", "effect": "高", "duration": "永久"},
    "门对门": {"method": "门帘/福字遮挡", "cost": "低", "effect": "中", "duration": "长期"},
    "财位空缺": {"method": "设置屏风/柜子", "cost": "中", "effect": "高", "duration": "永久"},
    "财位受压": {"method": "移开重物", "cost": "低", "effect": "高", "duration": "永久"},
    "卫生间冲门": {"method": "门帘/常关门", "cost": "低", "effect": "中", "duration": "长期"},
    "镜子对床": {"method": "移开镜子/遮盖", "cost": "低", "effect": "高", "duration": "永久"}
}


class FengshuiDiagnoser:
    """风水诊断器"""
    
    def __init__(self):
        self.problem_history = []
        self.solution_database = SOLUTION_MAP
    
    def diagnose(self, problem: str, context: Dict = None) -> Dict:
        """
        快速诊断
        返回：问题定位 + 可能原因 + 解决方案
        """
        diagnosis = {
            "problem": problem,
            "timestamp": datetime.now().isoformat(),
            "possible_causes": [],
            "solutions": [],
            "confidence": 0.0,
            "recommendations": []
        }
        
        # 1. 查找可能原因
        if problem in PROBLEM_CAUSE_MAP:
            diagnosis["possible_causes"] = PROBLEM_CAUSE_MAP[problem]
            diagnosis["confidence"] = 0.75  # 基础置信度
        else:
            # 尝试模糊匹配
            diagnosis["possible_causes"] = self._fuzzy_match(problem)
            diagnosis["confidence"] = 0.5
        
        # 2. 根据上下文调整
        if context:
            diagnosis = self._adjust_by_context(diagnosis, context)
        
        # 3. 生成解决方案
        diagnosis["solutions"] = self._generate_solutions(diagnosis["possible_causes"])
        
        # 4. 生成建议
        diagnosis["recommendations"] = self._generate_recommendations(diagnosis)
        
        return diagnosis
    
    def _fuzzy_match(self, problem: str) -> List[str]:
        """模糊匹配问题"""
        matches = []
        for key in PROBLEM_CAUSE_MAP.keys():
            if problem in key or key in problem:
                matches.extend(PROBLEM_CAUSE_MAP[key])
        return list(set(matches))[:5]
    
    def _adjust_by_context(self, diagnosis: Dict, context: Dict) -> Dict:
        """根据上下文调整诊断"""
        # 如果知道是住宅/商铺/办公
        scene = context.get("scene", "")
        if scene == "商铺":
            # 商铺更关注财运
            diagnosis["confidence"] = min(0.9, diagnosis["confidence"] + 0.1)
        
        # 如果知道 occupants 八字
        bazi = context.get("bazi", "")
        if bazi:
            # 可以结合八字进一步分析
            pass
        
        return diagnosis
    
    def _generate_solutions(self, causes: List[str]) -> List[Dict]:
        """生成解决方案"""
        solutions = []
        for cause in causes:
            if cause in self.solution_database:
                sol = self.solution_database[cause]
                solutions.append({
                    "cause": cause,
                    "method": sol["method"],
                    "cost": sol["cost"],
                    "effect": sol["effect"],
                    "priority": "P0" if sol["effect"] == "高" else "P1"
                })
        
        # 按优先级排序
        solutions.sort(key=lambda x: (0 if x["priority"] == "P0" else 1, x["cause"]))
        return solutions
    
    def _generate_recommendations(self, diagnosis: Dict) -> List[str]:
        """生成建议"""
        recommendations = []
        
        confidence = diagnosis["confidence"]
        if confidence >= 0.8:
            recommendations.append("【高置信】诊断结果可信，可参考执行")
        elif confidence >= 0.6:
            recommendations.append("【中置信】诊断结果有一定参考价值，建议结合实际情况判断")
        else:
            recommendations.append("【低置信】诊断结果需谨慎对待，建议进一步实地勘察")
        
        # 根据解决方案数量给建议
        solutions = diagnosis.get("solutions", [])
        if solutions:
            recommendations.append(f"共发现 {len(solutions)} 个潜在问题，建议优先处理 P0 级问题")
        
        return recommendations
    
    def quick_check(self, room_type: str, layout: Dict) -> Dict:
        """
        快速检查
        输入：房间类型 + 布局描述
        输出：问题列表 + 优化建议
        """
        check_items = {
            "客厅": [
                {"item": "沙发靠墙", "rule": "宜实不宜虚"},
                {"item": "茶几形状", "rule": "宜圆不宜尖"},
                {"item": "电视墙", "rule": "宜稳不宜空"}
            ],
            "卧室": [
                {"item": "床头位置", "rule": "靠实墙，忌靠窗"},
                {"item": "镜子位置", "rule": "不对床"},
                {"item": "床下空间", "rule": "保持整洁通风"}
            ],
            "厨房": [
                {"item": "灶台位置", "rule": "不对门"},
                {"item": "水火位置", "rule": "不相对"},
                {"item": "冰箱米缸", "rule": "保持充实"}
            ],
            "书房": [
                {"item": "书桌位置", "rule": "靠墙有靠山"},
                {"item": "文昌位", "rule": "放置绿植"},
                {"item": "光线", "rule": "充足但不过强"}
            ]
        }
        
        result = {
            "room_type": room_type,
            "check_items": check_items.get(room_type, []),
            "problems": [],
            "optimizations": []
        }
        
        # 检查每个项目
        for item in result["check_items"]:
            if item["item"] in layout and layout[item["item"]] != item["rule"]:
                result["problems"].append({
                    "item": item["item"],
                    "current": layout[item["item"]],
                    "should_be": item["rule"]
                })
        
        return result


def main():
    """命令行入口"""
    import argparse
    
    parser = argparse.ArgumentParser(description="风水快速诊断工具")
    parser.add_argument("--problem", "-p", help="问题描述")
    parser.add_argument("--scene", "-s", default="住宅", help="场景类型")
    parser.add_argument("--output", "-o", help="输出文件")
    parser.add_argument("--json", action="store_true", help="输出JSON格式")
    
    args = parser.parse_args()
    
    # 创建诊断器
    diagnoser = FengshuiDiagnoser()
    
    # 执行诊断
    if args.problem:
        diagnosis = diagnoser.diagnose(args.problem, {"scene": args.scene})
    else:
        diagnosis = {
            "error": "请提供问题描述 (--problem)",
            "examples": list(PROBLEM_CAUSE_MAP.keys())
        }
    
    # 输出结果
    if args.json:
        output = json.dumps(diagnosis, ensure_ascii=False, indent=2)
        print(output)
    else:
        # 格式化输出
        print(f"\n# 【风水诊断报告】\n")
        print(f"问题：{diagnosis.get('problem', '未知')}")
        print(f"场景：{args.scene}")
        print(f"置信度：{diagnosis.get('confidence', 0):.0%}\n")
        
        if diagnosis.get("possible_causes"):
            print("## 可能原因：")
            for cause in diagnosis["possible_causes"]:
                print(f"- {cause}")
            print()
        
        if diagnosis.get("solutions"):
            print("## 解决方案：")
            for sol in diagnosis["solutions"]:
                print(f"- [{sol['priority']}] {sol['cause']}：{sol['method']}（{sol['cost']}成本，{sol['effect']}效果）")
            print()
        
        if diagnosis.get("recommendations"):
            print("## 建议：")
            for rec in diagnosis["recommendations"]:
                print(f"- {rec}")
            print()
        
        print("━━━━━━━━━━━━━━━")
        print(f"报告生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}")
        print("分析智能体：风水布局师")
        print("━━━━━━━━━━━━━━━\n")
    
    # 保存文件
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            if args.json:
                f.write(json.dumps(diagnosis, ensure_ascii=False, indent=2))
            else:
                # 简单保存
                f.write(f"问题：{diagnosis.get('problem', '未知')}\n")
                f.write(f"时间：{datetime.now().isoformat()}\n")
        print(f"\n✓ 结果已保存到: {args.output}")


if __name__ == "__main__":
    main()
