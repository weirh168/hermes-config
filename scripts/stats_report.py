#!/usr/bin/env python3
"""统计索引来源分布"""
import json
from collections import Counter

with open('case_index.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

sources = Counter()
for item in data:
    src = item.get('source', '未知')
    sources[src] += 1

print('=== 来源分布 Top 5 ===')
for src, cnt in sources.most_common(5):
    print(f'  {src}: {cnt}条')
other_count = sum(c for s, c in sources.items() if s not in [x[0] for x in sources.most_common(5)])
print(f'  其它来源: {other_count}条')
print(f'  总来源类别数: {len(sources)}')
print(f'  索引总条数: {len(data)}')
