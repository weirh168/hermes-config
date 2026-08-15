#!/usr/bin/env python3
"""命理引擎反推优化 v2 — 加载原始缓存反馈数据"""
import json, re, os, sys, glob
from collections import Counter, defaultdict

INDEX_PATH = 'E:/课程/命理知识库/00_索引备份/case_index_latest.json'
CACHE_DIR = 'E:/课程/命理知识库/00_采集缓存'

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

def extract_outcomes(text):
    if not text:
        return []
    found = []
    for outcome, keywords in OUTCOME_PATTERNS.items():
        for kw in keywords:
            if kw in text:
                found.append(outcome)
                break
    return found

# 从索引加载
index = []
with open(INDEX_PATH) as f:
    index = json.load(f)
print(f'索引: {len(index)} 条')

# 从缓存JSON加载带反馈的案例
feedback_cases = []
for f in sorted(glob.glob(f'{CACHE_DIR}/ds_fankui_*.json')):
    with open(f) as fh:
        data = json.load(fh)
    for item in data:
        outcomes = extract_outcomes(item.get('note', ''))
        if outcomes:
            feedback_cases.append({
                'bazi': item.get('bazi', ''),
                'name': item.get('name', ''),
                'source': item.get('source', ''),
                'note': item.get('note', ''),
                'outcomes': outcomes,
            })

print(f'缓存反馈案例（含事件标注）: {len(feedback_cases)} 条')

# 从其他缓存也提取
for prefix in ['diancang', 'gongzhong', 'guji', 'mingren', 'diwang']:
    for f in sorted(glob.glob(f'{CACHE_DIR}/ds_{prefix}_*.json')):
        with open(f) as fh:
            data = json.load(fh)
        for item in data:
            outcomes = extract_outcomes(item.get('note', ''))
            if outcomes:
                feedback_cases.append({
                    'bazi': item.get('bazi', ''),
                    'name': item.get('name', ''),
                    'source': f'{prefix}/{item.get("source", "")}',
                    'note': item.get('note', ''),
                    'outcomes': outcomes,
                })

# 去重
seen = set()
unique_cases = []
for c in feedback_cases:
    key = c['bazi'] + '|' + '|'.join(c['outcomes'])
    if key not in seen:
        seen.add(key)
        unique_cases.append(c)

print(f'去重后: {len(unique_cases)} 条')

# ── 分析 ──
print('\n' + '='*60)
print('事件分布:')
event_counter = Counter()
for c in unique_cases:
    for o in c['outcomes']:
        event_counter[o] += 1
for event, count in event_counter.most_common():
    print(f'  {event}: {count}')

# 日干+事件的关联
print('\n日干→事件关联 (>=3例):')
stem_event = defaultdict(lambda: Counter())
for c in unique_cases:
    bazi = c['bazi'].replace('　', ' ').strip()
    parts = bazi.split()
    if len(parts) >= 4:
        stem = parts[2][0]
        for o in c['outcomes']:
            stem_event[stem][o] += 1

for stem in sorted(stem_event.keys()):
    events = stem_event[stem]
    total = sum(events.values())
    if total >= 3:
        print(f'  {stem}日 ({total}例): ', end='')
        print(', '.join(f'{e}:{n}' for e, n in events.most_common(3)))

# 日支+事件的关联
print('\n日支→事件关联 (>=3例):')
branch_event = defaultdict(lambda: Counter())
for c in unique_cases:
    bazi = c['bazi'].replace('　', ' ').strip()
    parts = bazi.split()
    if len(parts) >= 4:
        branch = parts[2][1]
        for o in c['outcomes']:
            branch_event[branch][o] += 1

for branch in sorted(branch_event.keys()):
    events = branch_event[branch]
    total = sum(events.values())
    if total >= 3:
        print(f'  日支{branch} ({total}例): ', end='')
        print(', '.join(f'{e}:{n}' for e, n in events.most_common(3)))

# 月支+事件的关联
print('\n月支→事件关联 (>=3例):')
month_event = defaultdict(lambda: Counter())
for c in unique_cases:
    bazi = c['bazi'].replace('　', ' ').strip()
    parts = bazi.split()
    if len(parts) >= 4:
        month = parts[1][1]
        for o in c['outcomes']:
            month_event[month][o] += 1

for month in sorted(month_event.keys()):
    events = month_event[month]
    total = sum(events.values())
    if total >= 3:
        print(f'  月{month} ({total}例): ', end='')
        print(', '.join(f'{e}:{n}' for e, n in events.most_common(3)))

# 综合建议
print('\n' + '='*60)
print('💡 基于反推的引擎优化建议:')

# 找强关联信号
for stem, events in sorted(stem_event.items()):
    total = sum(events.values())
    if total >= 10:
        top_event, top_count = events.most_common(1)[0]
        ratio = top_count / total
        if ratio > 0.3:
            print(f'  🔍 {stem}日 → {top_event}高发 ({top_count}/{total}={ratio:.0%})')
            print(f'     建议: {stem}日主的{top_event}判断规则应增加权重')

for branch, events in sorted(branch_event.items()):
    total = sum(events.values())
    if total >= 10:
        top_event, top_count = events.most_common(1)[0]
        ratio = top_count / total
        if ratio > 0.3:
            print(f'  🔍 日支{branch} → {top_event}高发 ({top_count}/{total}={ratio:.0%})')
            print(f'     建议: 夫妻宫{branch}的{top_event}应期规则细化')

print('\n✅ 反推完成')
