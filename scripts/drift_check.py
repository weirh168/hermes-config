#!/usr/bin/env python3
"""
福运命理 · 漂移检测器
对比当前文件与baseline_v1.json快照，检测任何非优化式修改
"""
import hashlib, json, sys
from pathlib import Path

PROFILE = Path.home() / '.hermes' / 'profiles' / 'mingli'
BASELINE = PROFILE / 'baselines' / 'baseline_v1.json'

if not BASELINE.exists():
    print('❌ 无基线快照，请先运行 baseline_snapshot.py')
    sys.exit(1)

with open(BASELINE) as f:
    baseline = json.load(f)

changed = []
missing = []
new_files = []

for rel_path, info in baseline['files'].items():
    fp = PROFILE / rel_path
    if not fp.exists():
        missing.append(rel_path)
        continue
    current = fp.read_bytes()
    current_hash = hashlib.sha256(current).hexdigest()
    if current_hash != info['sha256']:
        old_lines = info['lines']
        new_lines = current.count(b'\n') + 1
        delta = new_lines - old_lines
        direction = '增加' if delta > 0 else ('减少' if delta < 0 else '不变')
        changed.append((rel_path, old_lines, new_lines, delta, direction))

if missing:
    print('❌ 文件丢失:')
    for m in missing:
        print(f'  {m}')
if changed:
    print(f'⚠️ 文件变更 ({len(changed)}个):')
    for c in changed:
        print(f'  {c[0]}: {c[1]}→{c[2]}行 ({c[4]}{abs(c[3])}行)')
if not missing and not changed:
    print('✅ 全部13个核心文件与基线一致，无漂移')

# 检查是否只有优化（行数增加且内容合理）
if changed and all(c[3] >= 0 for c in changed):
    print(f'\n💡 变更方向={len([c for c in changed if c[3]>0])}个增加/{len([c for c in changed if c[3]==0])}个不变/{len([c for c in changed if c[3]<0])}个减少')
    print('   如为有意识优化→运行 baseline_snapshot.py 更新基线')
elif changed:
    print('\n⚠️ 存在行数减少的变更，建议检查是否为误操作')
