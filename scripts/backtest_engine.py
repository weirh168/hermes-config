#!/usr/bin/env python3
"""命理引擎反推优化 — 用10,856条案例反向验证现有参数"""
import json, re, sys, os
sys.path.insert(0, 'C:/Users/P15/AppData/Local/hermes/scripts')
from collections import Counter, defaultdict

INDEX_PATH = 'E:/课程/命理知识库/00_索引备份/case_index_latest.json'

# ── 加载案例库 ──
def load_cases():
    with open(INDEX_PATH) as f:
        return json.load(f)

# ── 从备注提取关键反馈标签 ──
OUTCOME_PATTERNS = {
    '升职': ['升职', '晋升', '提拔', '升官'],
    '发财': ['发财', '获利', '赚', '盈利', '投资成功'],
    '破财': ['破财', '亏损', '投资失败', '赔'],
    '结婚': ['结婚', '婚期', '领证'],
    '离婚': ['离婚', '离异', '分手'],
    '病灾': ['生病', '住院', '手术', '病灾'],
    '官非': ['官非', '官司', '牢狱', '被抓'],
    '死亡': ['去世', '死亡', '丧'],
    '学业': ['考上', '升学', '大学'],
    '失业': ['失业', '离职', '被辞'],
}

def extract_outcomes(note):
    """从备注提取实际发生的吉凶事件"""
    if not note:
        return []
    found = []
    for outcome, keywords in OUTCOME_PATTERNS.items():
        for kw in keywords:
            if kw in note:
                found.append(outcome)
                break
    return found

# ── 引擎参数快照 ──
def get_engine_params():
    """读取当前引擎的关键参数"""
    with open('C:/Users/P15/AppData/Local/hermes/scripts/engine.py') as f:
        content = f.read()
    
    params = {}
    
    # 提取数字参数
    patterns = [
        (r'cong_score\s*=\s*([\d.]+)', '从格判定阈值'),
        (r'pattern_score\s*=\s*(\d+)', '格局基础分'),
        (r'score\s*\+= pattern_score \* ([\d.]+)', '格局权重'),
        (r'tiaohou_score\s*=\s*(\d+)', '调候基础分'),
    ]
    
    for pat, name in patterns:
        matches = re.findall(pat, content)
        if matches:
            params[name] = matches
    
    return params

# ── 统计案例特征分布 ──
def analyze_bazi_distribution(cases):
    """统计八字各柱的分布规律"""
    stats = {
        'day_stems': Counter(),
        'day_branches': Counter(),
        'month_branches': Counter(),
        'year_ganzhi': Counter(),
    }
    
    for item in cases:
        bazi = item.get('bazi', '')
        if not bazi or len(bazi) < 10:
            continue
        parts = bazi.replace('　', ' ').split()
        if len(parts) < 4:
            continue
        
        stats['day_stems'][parts[2][0]] += 1  # 日干
        stats['day_branches'][parts[2][1]] += 1  # 日支
        stats['month_branches'][parts[1][1]] += 1  # 月支
        stats['year_ganzhi'][parts[0]] += 1  # 年柱
    
    return stats

# ── 反馈事件与日干/日支的关联分析 ──
def analyze_outcome_correlation(cases):
    """分析不同日干/日支的吉凶事件分布"""
    correlation = defaultdict(lambda: Counter())
    
    for item in cases:
        bazi = item.get('bazi', '')
        note = item.get('note', '') or item.get('备注', '')
        outcomes = extract_outcomes(note)
        
        if not outcomes or not bazi:
            continue
        
        parts = bazi.replace('　', ' ').split()
        if len(parts) < 4:
            continue
        
        day_stem = parts[2][0]
        day_branch = parts[2][1]
        
        for outcome in outcomes:
            correlation[f'日干{day_stem}'][outcome] += 1
            correlation[f'日支{day_branch}'][outcome] += 1
    
    return correlation

# ── 月支+日支组合的应期规律 ──
def analyze_yue_ri_pattern(cases):
    """分析月支+日支组合与事件的关联"""
    patterns = defaultdict(lambda: Counter())
    
    for item in cases:
        bazi = item.get('bazi', '')
        note = item.get('note', '') or item.get('备注', '')
        outcomes = extract_outcomes(note)
        
        if not outcomes or not bazi:
            continue
        
        parts = bazi.replace('　', ' ').split()
        if len(parts) < 4:
            continue
        
        key = f'{parts[1][1]}+{parts[2][1]}'  # 月支+日支
        for outcome in outcomes:
            patterns[key][outcome] += 1
    
    return patterns

# ── 主程序 ──
def main():
    print('═' * 60)
    print('  命理引擎反推优化报告')
    print(f'  基于 {INDEX_PATH}')
    print('═' * 60)
    
    cases = load_cases()
    print(f'\n📊 加载案例: {len(cases)} 条')
    
    # 1. 当前引擎参数快照
    print('\n── 1. 当前引擎关键参数 ──')
    params = get_engine_params()
    for name, vals in params.items():
        print(f'   {name}: {vals}')
    
    # 2. 八字分布统计
    print('\n── 2. 八字分布统计 ──')
    stats = analyze_bazi_distribution(cases)
    
    print('   日干分布（Top10）:')
    for stem, count in stats['day_stems'].most_common(10):
        print(f'      {stem}: {count}例 ({count/len(cases)*100:.1f}%)')
    
    print('\n   日支分布（Top10）:')
    for branch, count in stats['day_branches'].most_common(10):
        print(f'      {branch}: {count}例')
    
    print('\n   月支分布:')
    for branch, count in stats['month_branches'].most_common(6):
        print(f'      {branch}: {count}例')
    
    # 3. 反馈事件关联分析
    print('\n── 3. 反馈事件与日干/日支关联 ──')
    correlation = analyze_outcome_correlation(cases)
    
    # 找有反馈的案例
    feedback_count = sum(1 for c in cases if extract_outcomes(c.get('note', '') or c.get('备注', '')))
    print(f'   含反馈关键词的案例: {feedback_count} 条')
    
    if correlation:
        print('\n   日干事件分布:')
        for key in sorted(correlation.keys()):
            if key.startswith('日干'):
                events = correlation[key]
                total = sum(events.values())
                if total >= 3:
                    print(f'      {key}: {dict(events)}')
    
    # 4. 月支+日支应期规律
    print('\n── 4. 月支+日支组合与事件关联 ──')
    patterns = analyze_yue_ri_pattern(cases)
    for key, events in sorted(patterns.items(), key=lambda x: -sum(x[1].values()))[:15]:
        total = sum(events.values())
        if total >= 2:
            print(f'   {key}: {dict(events)} (共{total}例)')
    
    # 5. 优化建议
    print('\n── 5. 参数优化建议 ──')
    
    # 分析哪些日干/日支组合有强关联
    strong_signals = []
    for key, events in correlation.items():
        total = sum(events.values())
        if total >= 5:
            # 找明显偏多的某种事件
            for event, count in events.most_common(1):
                ratio = count / total
                if ratio > 0.4:
                    strong_signals.append((key, event, ratio, count, total))
    
    if strong_signals:
        print('   发现强关联信号:')
        for key, event, ratio, count, total in strong_signals:
            print(f'    🔍 {key} → {event} 占{ratio*100:.0f}% ({count}/{total})')
    else:
        print('   反馈数据量不足以发现强关联（需更多带反馈的案例）')
    
    print('\n── 6. 总结 ──')
    print(f'   案例总量: {len(cases)}')
    print(f'   含反馈: {feedback_count}')
    print(f'   日干覆盖: {len(stats["day_stems"])}/10')
    print(f'   日支覆盖: {len(stats["day_branches"])}/12')
    print(f'   月支覆盖: {len(stats["month_branches"])}/12')
    
    print('\n💡 优化方向:')
    print('   ① 当前反馈案例仅576条有标注事件，建议持续标注更多')
    print('   ② 从格判定阈值(cong_score)可根据案例分布微调')
    print('   ③ 格局权重(pattern_score权重0.45)可根据反馈准确率调整')
    print('   ④ 调候权重(15%→25%)可基于案例验证')

if __name__ == '__main__':
    main()
