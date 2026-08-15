"""
指挥官决策日志闭环 - 自动学习模块
基于历史决策日志，分析成功率、发现模式、生成优化建议

功能：
1. 决策质量分析（成功率、趋势、瓶颈）
2. 委派策略优化建议（哪些意图委派效果差）
3. 意图分类规则学习（新关键词发现）
4. 定期自动报告
"""
import json
import re
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path

# 日志文件路径
LOG_FILE = Path.home() / '.hermes/cache/commander_decisions.json'
REPORT_FILE = Path.home() / '.hermes/cache/commander_learning_report.json'

# 学习阈值
SUCCESS_RATE_THRESHOLD = 0.8   # 成功率低于此值需要关注
MIN_SAMPLES = 5                 # 最少样本数


def load_decisions(days: int = 30) -> list:
    """加载最近N天的决策日志"""
    if not LOG_FILE.exists():
        return []
    try:
        decisions = json.loads(LOG_FILE.read_text(encoding='utf-8'))
    except Exception:
        return []
    cutoff = datetime.now() - timedelta(days=days)
    return [
        d for d in decisions
        if datetime.fromisoformat(d['timestamp']) > cutoff
    ]


def analyze_quality(decisions: list) -> dict:
    """分析决策质量"""
    if not decisions:
        return {'total': 0, 'success_rate': 0, 'intents': {}}

    total = len(decisions)
    success = sum(1 for d in decisions if d.get('result', {}).get('success', False))
    failed = total - success

    # 按意图统计
    intents = defaultdict(lambda: {'total': 0, 'success': 0, 'failed': 0, 'avg_latency': 0, 'latency_sum': 0})
    for d in decisions:
        intent = d.get('intent', 'unknown')
        intents[intent]['total'] += 1
        if d.get('result', {}).get('success', False):
            intents[intent]['success'] += 1
        else:
            intents[intent]['failed'] += 1
        latency = d.get('result', {}).get('latency_ms', 0)
        intents[intent]['latency_sum'] += latency

    for data in intents.values():
        if data['total'] > 0:
            data['success_rate'] = data['success'] / data['total']
            data['avg_latency'] = data['latency_sum'] / data['total']
            data.pop('latency_sum')

    return {
        'total': total,
        'success': success,
        'failed': failed,
        'success_rate': success / total if total else 0,
        'intents': dict(intents)
    }


def generate_recommendations(quality: dict) -> list:
    """生成优化建议"""
    recommendations = []

    if quality['total'] == 0:
        return [{'level': 'info', 'message': '暂无决策日志，建议启用自动记录'}]

    # 1. 整体成功率
    if quality['success_rate'] < SUCCESS_RATE_THRESHOLD:
        recommendations.append({
            'level': 'warning',
            'message': f"整体成功率 {quality['success_rate']:.0%} 低于阈值 {SUCCESS_RATE_THRESHOLD:.0%}",
            'action': '检查失败原因，可能是委派参数或目标Profile问题'
        })

    # 2. 低成功率意图
    for intent, data in quality['intents'].items():
        if data['total'] >= MIN_SAMPLES and data['success_rate'] < SUCCESS_RATE_THRESHOLD:
            recommendations.append({
                'level': 'warning',
                'message': f"意图[{intent}] 成功率 {data['success_rate']:.0%}（{data['success']}/{data['total']}）",
                'action': f"检查 {intent} 委派逻辑，可能需要调整目标Profile或超时"
            })

    # 3. 高延迟意图
    for intent, data in quality['intents'].items():
        if data['total'] >= MIN_SAMPLES and data['avg_latency'] > 60000:
            recommendations.append({
                'level': 'info',
                'message': f"意图[{intent}] 平均延迟 {data['avg_latency']/1000:.0f}秒",
                'action': f"考虑增加超时或拆分任务"
            })

    # 4. 冷门意图（样本少）
    cold_intents = [i for i, d in quality['intents'].items() if d['total'] < MIN_SAMPLES]
    if cold_intents:
        recommendations.append({
            'level': 'info',
            'message': f"{len(cold_intents)}个意图样本不足（<{MIN_SAMPLES}条）: {', '.join(cold_intents[:5])}",
            'action': '样本积累后再次评估'
        })

    if not recommendations:
        recommendations.append({
            'level': 'success',
            'message': f"系统健康：成功率 {quality['success_rate']:.0%}，无异常意图"
        })

    return recommendations


def learn_new_keywords(decisions: list, known_keywords: set) -> list:
    """学习新的意图关键词（简单实现：从失败请求中提取候选）"""
    candidates = Counter()
    stopwords = {'帮我', '一个', '这个', '那个', '什么', '怎么', '如何', '请问', '一下', '需要', '想要'}

    for d in decisions:
        # 只分析未分类的请求
        if d.get('intent') != 'unknown':
            continue
        msg = d.get('user_request', '')
        # 提取2-4字中文词组
        for match in re.findall(r'[\u4e00-\u9fff]{2,4}', msg):
            if match not in known_keywords and match not in stopwords:
                candidates[match] += 1

    # 返回出现3次以上的候选词
    return [{'word': word, 'count': count} for word, count in candidates.most_common(10) if count >= 3]


def generate_report(days: int = 30) -> dict:
    """生成学习报告"""
    decisions = load_decisions(days)
    quality = analyze_quality(decisions)
    recommendations = generate_recommendations(quality)

    # 已知关键词
    known_keywords = set()
    try:
        import sys
        sys.path.insert(0, str(Path(__file__).parent))
        from commander_decision_log import INTENT_RULES
        for keywords in INTENT_RULES.values():
            known_keywords.update(keywords)
    except Exception:
        pass

    new_keywords = learn_new_keywords(decisions, known_keywords)

    report = {
        'generated_at': datetime.now().isoformat(),
        'period_days': days,
        'quality': quality,
        'recommendations': recommendations,
        'new_keyword_candidates': new_keywords
    }

    # 保存报告
    REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)
    REPORT_FILE.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    return report


def print_report(report: dict):
    """打印人类可读报告"""
    print("=" * 50)
    print("指挥官决策学习报告")
    print("=" * 50)

    q = report['quality']
    print(f"\n📊 决策统计（{report['period_days']}天）:")
    print(f"  总决策: {q['total']}")
    print(f"  成功: {q['success']}")
    print(f"  失败: {q['failed']}")
    print(f"  成功率: {q['success_rate']:.0%}")

    if q['intents']:
        print(f"\n📈 意图分布:")
        for intent, data in sorted(q['intents'].items(), key=lambda x: -x[1]['total']):
            print(f"  {intent}: {data['total']}次, 成功率{data['success_rate']:.0%}, 延迟{data['avg_latency']/1000:.0f}s")

    print(f"\n💡 优化建议:")
    for rec in report['recommendations']:
        icon = {'warning': '⚠️', 'success': '✅', 'info': 'ℹ️'}.get(rec['level'], 'ℹ️')
        print(f"  {icon} {rec['message']}")
        if 'action' in rec:
            print(f"      → {rec['action']}")

    if report['new_keyword_candidates']:
        print(f"\n🔍 新关键词候选（unknown意图中出现）:")
        for kw in report['new_keyword_candidates'][:5]:
            print(f"  {kw['word']} (x{kw['count']})")

    print("\n" + "=" * 50)


if __name__ == '__main__':
    report = generate_report()
    print_report(report)
