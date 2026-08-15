"""
指挥官报告验收自动化
基于意图的自动验收规则，检查委派产出质量

功能：
1. 意图专用验收规则（八字/文案/代码/财务等）
2. 结构完整性检查（标题/章节/结论）
3. 评分系统（0-100）
4. 验收报告输出
"""
import json
import re
from datetime import datetime
from pathlib import Path

# 输出文件
VALIDATION_LOG = Path.home() / '.hermes/cache/commander_validations.json'

# 各意图的验收规则
VALIDATION_RULES = {
    '八字排盘': {
        'min_length': 300,
        'required_keywords': ['八字', '四柱', '天干', '地支', '日主'],
        'optional_keywords': ['十神', '五行', '大运', '流年', '喜用神'],
        'structure': ['排盘', '分析', '建议']
    },
    '运势分析': {
        'min_length': 300,
        'required_keywords': ['运势', '流年', '大运'],
        'optional_keywords': ['事业', '财运', '感情', '健康', '贵人'],
        'structure': ['总体', '分项', '建议']
    },
    '命理咨询': {
        'min_length': 400,
        'required_keywords': ['命理', '分析'],
        'optional_keywords': ['格局', '用神', '喜忌', '建议'],
        'structure': ['分析', '建议']
    },
    '风水分析': {
        'min_length': 300,
        'required_keywords': ['风水', '布局'],
        'optional_keywords': ['方位', '五行', '水', '山'],
        'structure': ['现状', '建议']
    },
    '营销文案': {
        'min_length': 200,
        'required_keywords': [],
        'optional_keywords': ['用户', '痛点', '卖点', '行动'],
        'structure': ['标题', '正文', '结尾']
    },
    '市场调研': {
        'min_length': 500,
        'required_keywords': ['市场', '数据', '分析'],
        'optional_keywords': ['竞品', '趋势', '规模', '份额'],
        'structure': ['背景', '数据', '结论']
    },
    '内容生产': {
        'min_length': 500,
        'required_keywords': [],
        'optional_keywords': ['标题', '用户', '平台'],
        'structure': ['标题', '正文']
    },
    '品牌建设': {
        'min_length': 300,
        'required_keywords': ['品牌'],
        'optional_keywords': ['定位', '形象', '用户'],
        'structure': ['定位', '策略']
    },
    '代码开发': {
        'min_length': 200,
        'required_keywords': [],
        'optional_keywords': ['def ', 'class ', 'import', 'function'],
        'structure': ['实现', '测试']
    },
    '系统部署': {
        'min_length': 200,
        'required_keywords': [],
        'optional_keywords': ['安装', '配置', '部署', '验证'],
        'structure': ['步骤', '验证']
    },
    '数据库管理': {
        'min_length': 200,
        'required_keywords': ['数据'],
        'optional_keywords': ['sql', 'query', '表'],
        'structure': ['操作', '结果']
    },
    '创业决策': {
        'min_length': 500,
        'required_keywords': [],
        'optional_keywords': ['市场', '风险', '成本', '收益'],
        'structure': ['分析', '建议', '风险']
    },
    '风险评估': {
        'min_length': 400,
        'required_keywords': ['风险'],
        'optional_keywords': ['合规', '法律', '合同'],
        'structure': ['评估', '建议']
    },
    '财务分析': {
        'min_length': 400,
        'required_keywords': ['财务', '成本'],
        'optional_keywords': ['利润', '预算', '税务', '报表'],
        'structure': ['数据', '分析', '建议']
    },
    '简历优化': {
        'min_length': 200,
        'required_keywords': ['简历'],
        'optional_keywords': ['技能', '经验', '亮点'],
        'structure': ['问题', '优化']
    },
    '职业规划': {
        'min_length': 300,
        'required_keywords': [],
        'optional_keywords': ['方向', '目标', '路径'],
        'structure': ['现状', '规划', '行动']
    },
    '知识查询': {
        'min_length': 100,
        'required_keywords': [],
        'optional_keywords': [],
        'structure': []
    },
    '文档转换': {
        'min_length': 50,
        'required_keywords': [],
        'optional_keywords': [],
        'structure': []
    },
    '系统维护': {
        'min_length': 50,
        'required_keywords': [],
        'optional_keywords': ['状态', '正常', '成功'],
        'structure': []
    },
}


def validate_report(report: str, intent: str) -> dict:
    """
    验证报告质量，返回评分和明细

    Returns:
        {
            'passed': bool,
            'score': int (0-100),
            'issues': [str],
            'details': {...}
        }
    """
    issues = []
    score = 100
    rules = VALIDATION_RULES.get(intent, VALIDATION_RULES['知识查询'])

    # 1. 长度检查
    report = report.strip() if report else ''
    length = len(report)
    if length < rules['min_length']:
        issues.append(f"长度不足: {length}字 < 要求{rules['min_length']}字")
        score -= 30
    elif length < rules['min_length'] * 1.5:
        score -= 10

    # 2. 必要关键词
    for kw in rules['required_keywords']:
        if kw not in report:
            issues.append(f"缺少必要关键词: {kw}")
            score -= 15

    # 3. 可选关键词（越多越好）
    found_optional = sum(1 for kw in rules['optional_keywords'] if kw in report)
    total_optional = len(rules['optional_keywords']) or 1
    optional_ratio = found_optional / total_optional
    if optional_ratio < 0.3 and total_optional > 0:
        issues.append(f"可选关键词覆盖率低: {found_optional}/{total_optional}")
        score -= 10
    elif optional_ratio >= 0.7:
        score += 5

    # 4. 结构检查
    for section in rules['structure']:
        if section not in report:
            issues.append(f"缺少章节: {section}")
            score -= 10

    # 5. 格式检查（markdown标题、换行等）
    if '#' in report:
        score += 5
    if '\n' in report:
        score += 5

    # 分数范围
    score = max(0, min(100, score))

    passed = score >= 60 and not any('必要关键词' in i for i in issues)

    return {
        'passed': passed,
        'score': score,
        'issues': issues,
        'details': {
            'intent': intent,
            'length': length,
            'required_found': sum(1 for kw in rules['required_keywords'] if kw in report),
            'optional_found': found_optional,
            'structure_found': sum(1 for s in rules['structure'] if s in report),
        }
    }


def log_validation(report: str, intent: str, source: str = 'manual'):
    """记录验收结果"""
    result = validate_report(report, intent)

    entry = {
        'timestamp': datetime.now().isoformat(),
        'intent': intent,
        'source': source,
        'score': result['score'],
        'passed': result['passed'],
        'issues': result['issues'],
        'details': result['details']
    }

    VALIDATION_LOG.parent.mkdir(parents=True, exist_ok=True)
    if VALIDATION_LOG.exists():
        try:
            existing = json.loads(VALIDATION_LOG.read_text(encoding='utf-8'))
        except Exception:
            existing = []
    else:
        existing = []

    existing.append(entry)
    # 保留最近500条
    if len(existing) > 500:
        existing = existing[-500:]
    VALIDATION_LOG.write_text(json.dumps(existing, ensure_ascii=False, indent=2), encoding='utf-8')

    return result


def print_result(result: dict):
    """打印验收结果"""
    icon = '✅' if result['passed'] else '❌'
    print(f"{icon} 验收结果: {'通过' if result['passed'] else '不通过'} (评分: {result['score']}/100)")
    d = result['details']
    print(f"  意图: {d['intent']}")
    print(f"  长度: {d['length']}字")
    if result['issues']:
        print(f"  问题:")
        for issue in result['issues']:
            print(f"    - {issue}")
    else:
        print(f"  无问题")


if __name__ == '__main__':
    print("报告验收自动化测试")
    print("=" * 50)

    # 测试1: 合格的八字报告
    good_report = """
# 八字排盘分析

## 排盘
此命八字为丙申年庚寅月庚申日辛巳时，日主庚金生于寅月。

## 分析
天干地支分析：日主庚金，坐下申金得禄，比劫帮身。五行分布：金旺、木相、火休、土囚、水死。
十神组合：食神生财，财星透出，格局清纯。

## 建议
1. 事业方向适合金水行业
2. 大运流年注意木火流年
"""
    print(f"\n测试1 - 合格八字报告:")
    result = validate_report(good_report, '八字排盘')
    print_result(result)

    # 测试2: 不合格的营销文案
    bad_report = "这个产品很好，快来买"
    print(f"\n测试2 - 不合格营销文案:")
    result = validate_report(bad_report, '营销文案')
    print_result(result)

    # 测试3: 记录到日志
    print(f"\n测试3 - 记录验收日志:")
    result = log_validation(good_report, '八字排盘', 'test')
    print(f"  已记录到: {VALIDATION_LOG}")
