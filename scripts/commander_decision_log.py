"""
指挥官决策日志系统
记录每次委派的决策过程和结果
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional

# 日志文件路径
LOG_FILE = Path.home() / '.hermes/cache/commander_decisions.json'

# 意图分类规则
INTENT_RULES: Dict[str, list] = {
    # 命理分析
    '八字排盘': ['排盘', '算八字', '八字', '八字测算', 'bazi'],
    '运势分析': ['运势', '流年', '大运', '运势分析', '运程'],
    '命理咨询': ['命理', '命运', '命格', '八字分析', '八字咨询'],
    '风水分析': ['风水', '布局', '调理', '环境'],
    '择吉选日': ['择日', '选日子', '吉日', '黄道吉日'],
    
    # 营销业务
    '营销文案': ['文案', '推广', '营销', '广告', '宣传'],
    '市场调研': ['调研', '市场', '竞品', '用户调研', '数据分析'],
    '内容生产': ['文章', '内容', '发布', '小红书', '抖音', '公众号'],
    '品牌建设': ['品牌', '定位', '形象', '包装'],
    
    # 技术开发
    '代码开发': ['代码', '编程', '开发', '脚本', 'python'],
    '系统部署': ['部署', '安装', '配置', '运行', '启动'],
    '数据库管理': ['数据库', 'sqlite', '数据'],
    
    # 商业决策
    '创业决策': ['创业', '行业', '方向', '选择', '项目'],
    '风险评估': ['风险', '合规', '法律', '合同', '审查'],
    '财务分析': ['财务', '成本', '利润', '预算', '税务'],
    
    # 求职相关
    '简历优化': ['简历', '求职', '工作', '面试'],
    '职业规划': ['职业', '规划', '发展', '方向'],
    
    # 其他
    '知识查询': ['知识', '查询', '搜索', '资料'],
    '文档转换': ['PDF', 'Excel', 'Word', '转换', 'Markdown'],
    '系统维护': ['检查', '状态', '健康', '诊断'],
}

# 目标Profile映射
PROFILE_MAPPING: Dict[str, str] = {
    '八字排盘': 'weixin-bazi',
    '运势分析': 'weixin-bazi',
    '命理咨询': 'weixin-bazi',
    '风水分析': 'fengshui',
    '择吉选日': 'weixin-bazi',
    '营销文案': 'marketing',
    '市场调研': 'sauerkraut',
    '内容生产': 'marketing',
    '品牌建设': 'marketing',
    '代码开发': 'coding',
    '系统部署': 'coding',
    '数据库管理': 'coding',
    '创业决策': 'strategy',
    '风险评估': 'legal',
    '财务分析': 'finance',
    '简历优化': 'hr',
    '职业规划': 'hr',
    '知识查询': 'default',
    '文档转换': 'default',
    '系统维护': 'default',
}


def classify_intent(message: str) -> tuple[str, float]:
    """
    分类用户意图
    
    Returns:
        (intent, confidence)
    """
    message_lower = message.lower()
    
    # 关键词匹配
    scores = {}
    for intent, keywords in INTENT_RULES.items():
        score = sum(1 for kw in keywords if kw in message_lower)
        if score > 0:
            scores[intent] = score / len(keywords)
    
    # 返回最高分
    if scores:
        best_intent = max(scores, key=scores.get)
        confidence = scores[best_intent]
        return best_intent, confidence
    
    return 'unknown', 0.0


def get_target_profile(intent: str) -> Optional[str]:
    """根据意图获取目标Profile"""
    return PROFILE_MAPPING.get(intent)


def log_decision(
    user_request: str,
    intent: str,
    target_profile: Optional[str],
    reason: str,
    result: Dict[str, Any]
) -> None:
    """
    记录决策日志
    
    Args:
        user_request: 用户请求原文
        intent: 意图分类
        target_profile: 目标Profile
        reason: 委派原因
        result: 执行结果
    """
    entry = {
        'timestamp': datetime.now().isoformat(),
        'user_request': user_request,
        'intent': intent,
        'target_profile': target_profile,
        'reason': reason,
        'result': result
    }
    
    # 确保目录存在
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    
    # 读取现有日志
    if LOG_FILE.exists():
        try:
            existing = json.loads(LOG_FILE.read_text(encoding='utf-8'))
        except:
            existing = []
    else:
        existing = []
    
    # 添加新日志
    existing.append(entry)
    
    # 只保留最近1000条
    if len(existing) > 1000:
        existing = existing[-1000:]
    
    # 保存
    LOG_FILE.write_text(json.dumps(existing, ensure_ascii=False, indent=2), encoding='utf-8')


def get_decision_stats(days: int = 7) -> Dict[str, Any]:
    """
    获取决策统计
    
    Args:
        days: 统计天数
    
    Returns:
        统计数据
    """
    from datetime import timedelta
    
    if not LOG_FILE.exists():
        return {'total': 0, 'success': 0, 'failed': 0}
    
    try:
        decisions = json.loads(LOG_FILE.read_text(encoding='utf-8'))
    except:
        return {'total': 0, 'success': 0, 'failed': 0}
    
    # 过滤最近N天
    cutoff = datetime.now() - timedelta(days=days)
    recent = [
        d for d in decisions 
        if datetime.fromisoformat(d['timestamp']) > cutoff
    ]
    
    # 统计
    success = sum(1 for d in recent if d.get('result', {}).get('success', False))
    failed = len(recent) - success
    
    # 按意图统计
    intent_stats = {}
    for d in recent:
        intent = d.get('intent', 'unknown')
        if intent not in intent_stats:
            intent_stats[intent] = {'total': 0, 'success': 0}
        intent_stats[intent]['total'] += 1
        if d.get('result', {}).get('success', False):
            intent_stats[intent]['success'] += 1
    
    return {
        'total': len(recent),
        'success': success,
        'failed': failed,
        'success_rate': success / len(recent) if recent else 0,
        'intent_stats': intent_stats
    }


def validate_report(report: str, intent: str) -> tuple[bool, str]:
    """
    验证报告质量
    
    Returns:
        (是否通过, 问题描述)
    """
    # 基础检查
    if not report or len(report.strip()) < 100:
        return False, "报告过短"
    
    # 根据意图检查
    checks = {
        '八字排盘': ['八字', '四柱', '天干', '地支'],
        '运势分析': ['运势', '流年', '大运'],
        '营销文案': ['标题', '内容', '用户'],
        '代码开发': ['代码', 'function', 'class', 'import'],
    }
    
    required_keywords = checks.get(intent, [])
    if required_keywords:
        found = any(kw in report for kw in required_keywords)
        if not found:
            return False, f"报告缺少关键词: {', '.join(required_keywords[:3])}"
    
    return True, "验证通过"


if __name__ == '__main__':
    # 测试
    print("决策日志系统测试")
    print("=" * 50)
    
    # 测试意图分类
    test_messages = [
        "帮我排盘1976年5月24日辰时男",
        "写个小红书文案推广八字服务",
        "分析下当前市场竞争格局",
        "写个Python脚本处理数据",
    ]
    
    for msg in test_messages:
        intent, confidence = classify_intent(msg)
        profile = get_target_profile(intent)
        print(f"\n消息: {msg}")
        print(f"意图: {intent} (置信度: {confidence:.2f})")
        print(f"目标Profile: {profile}")
    
    print("\n" + "=" * 50)
    print("测试完成")
