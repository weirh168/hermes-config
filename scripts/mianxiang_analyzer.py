#!/usr/bin/env python3
"""
面相识人与命理交叉验证器 v1.1
以命理为主、面相为辅，差异过大时触发特殊分析
"""

import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Tuple

# 预警等级
WARNING_LEVELS = {
    "normal": {"threshold": 80, "label": "高吻合", "emoji": "✅", "action": "直接确认"},
    "warning": {"threshold": 60, "label": "中吻合", "emoji": "⚠️", "action": "细化分析"},
    "critical": {"threshold": 40, "label": "低吻合", "emoji": "⚠️⚠️", "action": "特殊分析"},
    "severe": {"threshold": 0, "label": "严重差异", "emoji": "⚠️⚠️⚠️", "action": "必须协作确认"}
}

# 面相特征定义
FACE_FEATURES = {
    "forehead": {
        "高广饱满": {"mingli_match": ["印绶格", "正官格"], "meaning": "聪明睿智，早年得志"},
        "低窄凹陷": {"mingli_match": ["身弱格"], "meaning": "早年辛苦，需自助"},
        "有纹横切": {"mingli_match": ["伤官见官"], "meaning": "少年挫折，多变动"}
    },
    "eyebrows": {
        "眉清目秀": {"mingli_match": ["食神格"], "meaning": "思维清晰，贵人运佳"},
        "眉乱眼浊": {"mingli_match": ["七杀无制"], "meaning": "心绪纷乱，是非多"},
        "眉浓有势": {"mingli_match": ["七杀格"], "meaning": "有魄力，但也易冲动"}
    },
    "eyes": {
        "眼大有神": {"mingli_match": ["偏印格"], "meaning": "行动力强，果断"},
        "眼小藏神": {"mingli_match": ["正印格"], "meaning": "沉稳内敛，深思熟虑"},
        "眼神锐利": {"mingli_match": ["七杀格"], "meaning": "有威慑力，但也易招人忌"}
    },
    "nose": {
        "鼻梁挺直": {"mingli_match": ["七杀有制"], "meaning": "自信果断，事业心强"},
        "鼻头有肉": {"mingli_match": ["正财格", "偏财格"], "meaning": "财运丰厚，理财能力强"},
        "鼻孔外露": {"mingli_match": ["财来财去"], "meaning": "花钱大手，难聚财"}
    },
    "cheekbones": {
        "颧骨饱满有肉": {"mingli_match": ["官印相生"], "meaning": "有领导力，权柄在手"},
        "颧骨高耸无肉": {"mingli_match": ["七杀攻身"], "meaning": "性格强势，易孤独"},
        "颧骨低平": {"mingli_match": ["身弱不胜财官"], "meaning": "性格温和，缺乏主见"}
    },
    "chin": {
        "下巴圆润饱满": {"mingli_match": ["时柱得力"], "meaning": "晚年运好，有福荫"},
        "下巴尖削": {"mingli_match": ["时柱无力"], "meaning": "晚年运势平淡"},
        "下巴宽阔": {"mingli_match": ["官星有力"], "meaning": "有统御能力"}
    }
}

# 气色定义
QISE_COLORS = {
    "赤红": {"wuxing": "火", "meaning": "运势旺盛，喜事将至", "auspicious": True},
    "黄明": {"wuxing": "土", "meaning": "财运亨通，贵人相助", "auspicious": True},
    "青碧": {"wuxing": "木", "meaning": "生气勃发，事业有望", "auspicious": True},
    "白润": {"wuxing": "金", "meaning": "财运收敛，宜保守", "auspicious": False},
    "黑暗沉": {"wuxing": "水", "meaning": "运势低迷，宜静心", "auspicious": False}
}

# 差异类型定义
DIFFERENCE_TYPES = {
    "命好相不好": {
        "description": "命盘格局高但面相显示不利",
        "causes": ["后天环境差", "德行有亏", "运势未到"],
        "suggestion": "注重修德积福，改善环境"
    },
    "相好命不好": {
        "description": "面相显示有利但命盘格局普通",
        "causes": ["祖荫深厚", "后天努力", "命盘未显"],
        "suggestion": "把握机遇，积极作为"
    },
    "早运晚运相反": {
        "description": "早年运势与晚年运势相反",
        "causes": ["大运未至", "时机未到", "三停不均"],
        "suggestion": "耐心等待，稳中求进"
    },
    "特殊格局": {
        "description": "命盘有特殊格局未被识别",
        "causes": ["从格", "化格", "特殊组合"],
        "suggestion": "需要命理专家重新审视"
    }
}


class MianxiangAnalyzer:
    """面相识人分析器 v1.1 - 命理为主，面相为辅"""
    
    def __init__(self, diff_threshold: int = 60):
        self.features = FACE_FEATURES
        self.qise = QISE_COLORS
        self.diff_threshold = diff_threshold
        
    def analyze_face(self, face_data: Dict) -> Dict:
        """分析面相特征"""
        result = {
            "timestamp": datetime.now().isoformat(),
            "features": {},
            "mingli_matches": [],
            "three_stops": self._analyze_three_stops(face_data),
            "qise_analysis": self._analyze_qise(face_data.get("qise", ""))
        }
        
        feature_map = {
            "forehead": "额头",
            "eyebrows": "眉眼",
            "eyes": "眼神",
            "nose": "鼻子",
            "cheekbones": "颧骨",
            "chin": "下巴"
        }
        
        for key, label in feature_map.items():
            feature = face_data.get(key, "")
            if feature and key in self.features:
                if feature in self.features[key]:
                    result["features"][label] = self.features[key][feature]
                    result["mingli_matches"].extend(
                        self.features[key][feature]["mingli_match"]
                    )
        
        result["mingli_matches"] = list(set(result["mingli_matches"]))
        return result
    
    def _analyze_three_stops(self, face_data: Dict) -> Dict:
        return {
            "upper": "早年运（15-30岁）",
            "middle": "中年运（31-50岁）",
            "lower": "晚年运（51岁后）"
        }
    
    def _analyze_qise(self, qise: str) -> Dict:
        if qise in self.qise:
            return self.qise[qise]
        return {"wuxing": "未知", "meaning": "气色不明", "auspicious": False}
    
    def cross_verify(self, bazi_result: Dict, face_result: Dict) -> Dict:
        """
        交叉验证面相与命理
        命理为主，面相为辅
        """
        mingli_pattern = bazi_result.get("pattern", "")
        mingli_matches = face_result.get("mingli_matches", [])
        
        # 计算吻合度
        match_count = 0
        matched_features = []
        
        for match in mingli_matches:
            if match == mingli_pattern or match in mingli_pattern:
                match_count += 1
                matched_features.append(match)
        
        total_matches = len(mingli_matches) if mingli_matches else 1
        confidence = min(95, 60 + (match_count / total_matches * 35)) if total_matches > 0 else 60
        
        # 确定预警等级
        warning_level = self._determine_warning_level(confidence)
        
        return {
            "bazi_pattern": mingli_pattern,
            "face_indications": mingli_matches,
            "matched_patterns": matched_features,
            "confidence": round(confidence, 1),
            "verification_status": WARNING_LEVELS[warning_level]["label"],
            "warning_level": warning_level,
            "warning_emoji": WARNING_LEVELS[warning_level]["emoji"],
            "action_required": WARNING_LEVELS[warning_level]["action"],
            "needs_special_analysis": warning_level in ["critical", "severe"]
        }
    
    def _determine_warning_level(self, confidence: float) -> str:
        """根据吻合度确定预警等级"""
        if confidence >= 80:
            return "normal"
        elif confidence >= 60:
            return "warning"
        elif confidence >= 40:
            return "critical"
        else:
            return "severe"
    
    def detect_difference_type(self, bazi_result: Dict, face_result: Dict) -> Optional[Dict]:
        """
        检测差异类型
        当吻合度低于阈值时触发
        """
        if not face_result.get("needs_special_analysis", False):
            return None
        
        mingli_pattern = bazi_result.get("pattern", "")
        face_matches = face_result.get("face_indications", [])
        
        # 简单规则匹配
        if "正官格" in mingli_pattern or "印绶格" in mingli_pattern:
            if "身弱格" in face_matches:
                return DIFFERENCE_TYPES["命好相不好"]
        
        if "七杀格" in mingli_pattern:
            if "身弱不胜财官" in face_matches:
                return DIFFERENCE_TYPES["命好相不好"]
        
        if "正财格" in mingli_pattern or "偏财格" in mingli_pattern:
            if "财来财去" in face_matches:
                return DIFFERENCE_TYPES["相好命不好"]
        
        return {
            "type": "未知差异",
            "description": "需要进一步分析",
            "causes": ["需要更多信息"],
            "suggestion": "建议双方重新审视"
        }
    
    def generate_report(self, bazi_result: Dict, face_result: Dict, cross_verify: Dict) -> str:
        """生成综合报告"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M')
        
        # 检测是否需要特殊分析
        diff_type = self.detect_difference_type(bazi_result, face_result)
        
        if cross_verify.get("needs_special_analysis", False):
            return self._generate_special_report(bazi_result, face_result, cross_verify, diff_type, timestamp)
        else:
            return self._generate_normal_report(bazi_result, face_result, cross_verify, timestamp)
    
    def _generate_normal_report(self, bazi_result: Dict, face_result: Dict, cross_verify: Dict, timestamp: str) -> str:
        """生成标准报告"""
        report = f"""
# 面相识人综合分析报告

## 一、面相基础信息

### 三停分析
- 上停（早年15-30岁）：{face_result['three_stops']['upper']}
- 中停（中年31-50岁）：{face_result['three_stops']['middle']}
- 下停（晚年51岁后）：{face_result['three_stops']['lower']}

### 五官特征
"""
        for feature, data in face_result["features"].items():
            report += f"- **{feature}**：{data.get('meaning', 'N/A')}\\n"
        
        report += f"""
### 气色状态
- 当前气色：{face_result['qise_analysis'].get('meaning', 'N/A')}
- 五行属性：{face_result['qise_analysis'].get('wuxing', 'N/A')}

## 二、八字命盘摘要（命理为主）
- 日主：{bazi_result.get('day_master', 'N/A')}
- 格局：{cross_verify['bazi_pattern']}
- 用神：{bazi_result.get('yong_shen', 'N/A')}

## 三、命相交叉验证（面相为辅）
| 项目 | 命盘推断 | 面相印证 | 吻合度 |
|------|---------|---------|:--:|
| 格局确认 | {cross_verify['bazi_pattern']} | {', '.join(cross_verify['face_indications'][:3])} | {cross_verify['verification_status']} |

**确认度**：{cross_verify['confidence']}% {cross_verify['warning_emoji']}

## 四、综合结论

### 格局确认
- **最终格局**：{cross_verify['bazi_pattern']}（以命理为准）
- **核心优势**：{face_result['features'].get('额头', {}).get('meaning', 'N/A')}
- **主要挑战**：{face_result['features'].get('颧骨', {}).get('meaning', 'N/A')}

### 运势趋势
- **近期（1-2年）**：{face_result['qise_analysis'].get('meaning', '持续观察')}
- **中期（3-5年）**：结合大运分析
- **长期（5年以上）**：结合命盘格局

## 五、建议

1. **发挥优势**：根据格局特点，最大化个人优势
2. **规避风险**：注意面相显示的潜在挑战
3. **把握时机**：结合气色变化，把握最佳时机

━━━━━━━━━━━━━━━
报告生成时间：{timestamp}
分析智能体：命理分析师（主）+ 面相识人（辅）
━━━━━━━━━━━━━━━
"""
        return report
    
    def _generate_special_report(self, bazi_result: Dict, face_result: Dict, cross_verify: Dict, diff_type: Dict, timestamp: str) -> str:
        """生成特殊分析报告"""
        report = f"""
# ⚠️ 命相差异预警报告

## 一、预警说明
**{cross_verify['warning_emoji']} 检测到命理与面相存在较大差异！**

- 命理格局：{cross_verify['bazi_pattern']}（命理为主）
- 面相指示：{', '.join(cross_verify['face_indications'][:3])}（面相为辅）
- 吻合度：{cross_verify['confidence']}%
- 预警等级：{cross_verify['verification_status']}
- 处理要求：{cross_verify['action_required']}

## 二、差异分析
"""
        if diff_type:
            report += f"""
| 差异类型 | 说明 | 可能原因 | 建议 |
|---------|------|---------|------|
| {diff_type.get('type', '未知')} | {diff_type.get('description', 'N/A')} | {', '.join(diff_type.get('causes', []))} | {diff_type.get('suggestion', 'N/A')} |
"""
        
        report += f"""
## 三、协作确认建议

### 命理智能体重审
- [ ] 检查是否有特殊格局被忽略
- [ ] 重新审视用神选取
- [ ] 分析大运流年影响

### 面相智能体重观
- [ ] 重新观察五官气色特征
- [ ] 检查是否有后天改变
- [ ] 考虑照片质量影响

### 共同确认
- [ ] 双方协商确定最终结论
- [ ] 标记存疑项
- [ ] 提出补充信息需求

## 四、初步判断

⚠️ **需要双方协作确认**

可能的情况：
1. {diff_type.get('causes', ['需要更多信息'])[0] if diff_type else '需要更多信息'}
2. 命盘存在特殊格局
3. 面相受后天因素影响

建议方向：{diff_type.get('suggestion', '建议双方重新审视') if diff_type else '建议双方重新审视'}

## 五、后续行动

| 优先级 | 行动项 | 执行方 |
|:--:|------|--------|
| P0 | 双方重新审视分析结果 | 共同 |
| P1 | 补充更多信息（手相/声音等） | 用户 |
| P2 | 确定最终格局结论 | 共同 |

━━━━━━━━━━━━━━━
⚠️ 需要协作确认
报告生成时间：{timestamp}
分析智能体：命理分析师 + 面相识人
━━━━━━━━━━━━━━━
"""
        return report


def main():
    """命令行入口"""
    import argparse
    
    parser = argparse.ArgumentParser(description='面相识人与命理交叉验证器 v1.1')
    parser.add_argument('--mode', type=str, choices=['normal', 'special'], default='normal',
                        help='分析模式：normal=正常流程，special=特殊分析流程')
    parser.add_argument('--face', type=str, help='面相特征JSON字符串')
    parser.add_argument('--bazi', type=str, help='八字结果JSON字符串')
    parser.add_argument('--output', type=str, help='输出文件路径')
    parser.add_argument('--threshold', type=int, default=60, help='差异预警阈值（默认60%）')
    
    args = parser.parse_args()
    
    analyzer = MianxiangAnalyzer(diff_threshold=args.threshold)
    
    # 解析输入
    try:
        face_data = json.loads(args.face) if args.face else {}
        bazi_data = json.loads(args.bazi) if args.bazi else {}
    except json.JSONDecodeError as e:
        print(f"JSON解析错误: {e}", file=sys.stderr)
        sys.exit(1)
    
    # 执行分析
    if not face_data:
        print("请提供面相特征数据", file=sys.stderr)
        sys.exit(1)
    
    face_result = analyzer.analyze_face(face_data)
    
    if bazi_data:
        cross_verify = analyzer.cross_verify(bazi_data, face_result)
        report = analyzer.generate_report(bazi_data, face_result, cross_verify)
    else:
        cross_verify = {"confidence": 60, "verification_status": "仅面相分析", "warning_level": "warning"}
        report = analyzer.generate_report({}, face_result, cross_verify)
    
    # 输出结果
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            f.write(report)
        print(f"报告已保存至: {args.output}")
    else:
        print(report)
    
    # 同时输出JSON结果
    print("\\n--- JSON结果 ---")
    print(json.dumps({
        "face_analysis": face_result,
        "cross_verify": cross_verify,
        "mode": args.mode,
        "timestamp": datetime.now().isoformat()
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
