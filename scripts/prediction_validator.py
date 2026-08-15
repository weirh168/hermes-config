#!/usr/bin/env python3
"""
命理预测验证器
三重验证 + 错误模式识别 + 置信度计算
"""

import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Tuple

# 案例库路径
CASE_LIBRARY_PATH = Path.home() / ".hermes" / "profiles" / "weixin-bazi" / "scripts" / "mingli_private_tutor" / "data" / "case_master_unified.json"

# 错误模式定义
ERROR_PATTERNS = [
    {
        "name": "身弱扛财",
        "keywords": ["身弱", "财旺", "求财辛苦"],
        "correction": "身弱财旺需印比帮身，否则为财所累",
        "frequency": "高频"
    },
    {
        "name": "伤官见官无通关",
        "keywords": ["伤官", "见官", "官非"],
        "correction": "需检查是否有财印通关化解",
        "frequency": "中频"
    },
    {
        "name": "从格误判",
        "keywords": ["从格", "假从"],
        "correction": "需检查是否有微弱根气",
        "frequency": "中频"
    },
    {
        "name": "调候缺失",
        "keywords": ["调候", "寒暖"],
        "correction": "冬夏生人优先看调候",
        "frequency": "中频"
    }
]


class PredictionValidator:
    """预测验证器"""
    
    def __init__(self):
        self.case_library = None
        self.load_case_library()
    
    def load_case_library(self):
        """加载案例库"""
        if CASE_LIBRARY_PATH.exists():
            try:
                with open(CASE_LIBRARY_PATH, 'r', encoding='utf-8') as f:
                    self.case_library = json.load(f)
                print(f"✓ 案例库加载成功: {len(self.case_library)} 例")
            except Exception as e:
                print(f"✗ 案例库加载失败: {e}")
                self.case_library = []
        else:
            print(f"✗ 案例库文件不存在: {CASE_LIBRARY_PATH}")
            self.case_library = []
    
    def check_error_patterns(self, bazi: str, analysis: Dict) -> List[Dict]:
        """检查常见错误模式"""
        detected = []
        
        for pattern in ERROR_PATTERNS:
            # 检查八字和析中是否包含关键词
            bazi_text = bazi + " " + str(analysis)
            if all(kw in bazi_text for kw in pattern["keywords"][:2]):
                detected.append({
                    "pattern": pattern["name"],
                    "description": f"可能触发'{pattern['name']}'错误模式",
                    "correction": pattern["correction"],
                    "severity": "高" if pattern["frequency"] == "高频" else "中"
                })
        
        return detected
    
    def calculate_confidence(self, 
                             yuanju_confidence: float,
                             dayun_confidence: float,
                             case_match_confidence: float,
                             error_penalty: int = 0) -> float:
        """
        计算综合置信度
        公式：加权平均 - 错误惩罚
        """
        # 权重分配
        weights = {
            "yuanju": 0.4,      # 原局分析权重最高
            "dayun": 0.3,       # 大运流年次之
            "case": 0.3         # 案例匹配辅助
        }
        
        # 加权计算
        base_confidence = (
            yuanju_confidence * weights["yuanju"] +
            dayun_confidence * weights["dayun"] +
            case_match_confidence * weights["case"]
        )
        
        # 错误惩罚
        final_confidence = max(0, base_confidence - (error_penalty * 0.05))
        
        return round(final_confidence, 2)
    
    def find_similar_cases(self, bazi: str, top_n: int = 3) -> List[Dict]:
        """查找相似案例"""
        if not self.case_library:
            return []
        
        # 简化版匹配：按八字相似度排序
        matches = []
        for case in self.case_library[:100]:  # 限制搜索范围
            similarity = self._calculate_similarity(bazi, case.get("bazi", ""))
            if similarity > 0.5:
                matches.append({
                    "case": case,
                    "similarity": similarity
                })
        
        # 排序并取Top N
        matches.sort(key=lambda x: x["similarity"], reverse=True)
        return matches[:top_n]
    
    def _calculate_similarity(self, bazi1: str, bazi2: str) -> float:
        """计算八字相似度（简化版）"""
        if not bazi1 or not bazi2:
            return 0.0
        
        # 提取干支
        stems1 = set(bazi1.split())
        stems2 = set(bazi2.split())
        
        # 计算交集比例
        intersection = stems1 & stems2
        union = stems1 | stems2
        
        if not union:
            return 0.0
        
        return len(intersection) / len(union)
    
    def validate_prediction(self, 
                           bazi: str,
                           analysis: Dict,
                           dayun_analysis: Dict,
                           case_matches: List[Dict] = None) -> Dict:
        """
        完整验证流程
        返回：验证结果 + 置信度 + 风险提示
        """
        result = {
            "bazi": bazi,
            "timestamp": datetime.now().isoformat(),
            "validation": {},
            "confidence": 0.0,
            "errors": [],
            "warnings": [],
            "recommendations": []
        }
        
        # 1. 检查错误模式
        errors = self.check_error_patterns(bazi, analysis)
        result["errors"] = errors
        error_penalty = len(errors)
        
        # 2. 计算各维度置信度
        yuanju_conf = analysis.get("confidence", 0.7)
        dayun_conf = dayun_analysis.get("confidence", 0.6)
        case_conf = 0.5  # 默认值
        
        if case_matches:
            case_conf = sum(m["similarity"] for m in case_matches) / len(case_matches)
        
        # 3. 一致性检查
        consistency = self._check_consistency(analysis, dayun_analysis)
        if not consistency["is_consistent"]:
            result["warnings"].extend(consistency["issues"])
            error_penalty += len(consistency["issues"])
        
        # 4. 计算综合置信度
        result["confidence"] = self.calculate_confidence(
            yuanju_conf, dayun_conf, case_conf, error_penalty
        )
        
        # 5. 生成建议
        result["recommendations"] = self._generate_recommendations(result)
        
        return result
    
    def _check_consistency(self, analysis: Dict, dayun_analysis: Dict) -> Dict:
        """检查分析结果一致性"""
        issues = []
        
        # 检查身强身弱与用神方向一致性
        shenwang = analysis.get("shenwang", "")
        yongshen_dir = analysis.get("yongshen_direction", "")
        
        if shenwang and yongshen_dir:
            if shenwang == "身强" and "帮身" not in yongshen_dir:
                issues.append("身强但用神方向不明确")
            elif shenwang == "身弱" and "克泄" in yongshen_dir:
                issues.append("身弱但用神方向可能错误")
        
        return {
            "is_consistent": len(issues) == 0,
            "issues": issues
        }
    
    def _generate_recommendations(self, result: Dict) -> List[str]:
        """生成验证建议"""
        recommendations = []
        
        confidence = result["confidence"]
        
        if confidence >= 0.85:
            recommendations.append("【高置信】预测结果可信，可作为决策参考")
        elif confidence >= 0.6:
            recommendations.append("【中置信】预测结果有一定参考价值，建议结合实际情况判断")
        else:
            recommendations.append("【低置信】预测结果需谨慎对待，建议进一步验证")
        
        if result["errors"]:
            for error in result["errors"]:
                recommendations.append(f"⚠️ {error['correction']}")
        
        return recommendations


def main():
    """命令行入口"""
    import argparse
    
    parser = argparse.ArgumentParser(description="命理预测验证器")
    parser.add_argument("--bazi", "-b", required=True, help="八字字符串")
    parser.add_argument("--analysis", "-a", help="分析结果JSON")
    parser.add_argument("--dayun", "-d", help="大运分析JSON")
    parser.add_argument("--output", "-o", help="输出文件")
    
    args = parser.parse_args()
    
    # 创建验证器
    validator = PredictionValidator()
    
    # 解析输入
    analysis = json.loads(args.analysis) if args.analysis else {}
    dayun_analysis = json.loads(args.dayun) if args.dayun else {}
    
    # 执行验证
    result = validator.validate_prediction(
        bazi=args.bazi,
        analysis=analysis,
        dayun_analysis=dayun_analysis
    )
    
    # 输出结果
    output = json.dumps(result, ensure_ascii=False, indent=2)
    print(output)
    
    # 保存文件
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            f.write(output)
        print(f"\n✓ 结果已保存到: {args.output}")


if __name__ == "__main__":
    main()
