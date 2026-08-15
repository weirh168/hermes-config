#!/usr/bin/env python3
"""
福运命理 · 固化快照生成器
为所有核心文件生成SHA256哈希，存储在 baselines/ 目录
以后任何修改需先对基线，只有在原有基础上优化的才能通过
"""
import hashlib, json, os, time
from pathlib import Path

PROFILE = Path.home() / '.hermes' / 'profiles' / 'mingli'
SCRIPTS = PROFILE / 'scripts'
SKILLS = PROFILE / 'skills' / 'mingli'

FILES_TO_LOCK = [
    # 引擎
    SCRIPTS / 'engine.py',
    SCRIPTS / 'bazi.py',
    # 案例库
    SCRIPTS / 'case_master_unified.json',
    SCRIPTS / 'review_log.json',
    # 技能
    *sorted(SKILLS.glob('*/SKILL.md')),
    # 配置
    PROFILE / 'config.yaml',
    PROFILE / 'SOUL.md',
]

BASELINE_DIR = PROFILE / 'baselines'
BASELINE_DIR.mkdir(exist_ok=True)
BASELINE_FILE = BASELINE_DIR / 'baseline_v1.json'

snapshot = {
    'version': 'v1',
    'timestamp': time.strftime('%Y-%m-%dT%H:%M:%S'),
    'files': {}
}

for fp in FILES_TO_LOCK:
    if not fp.exists():
        snapshot['files'][str(fp.relative_to(PROFILE))] = 'MISSING'
        continue
    content = fp.read_bytes()
    h = hashlib.sha256(content).hexdigest()
    snapshot['files'][str(fp.relative_to(PROFILE))] = {
        'sha256': h,
        'size': len(content),
        'lines': content.count(b'\n') + 1,
    }

with open(BASELINE_FILE, 'w') as f:
    json.dump(snapshot, f, indent=2, ensure_ascii=False)

print(f'固化快照: {BASELINE_FILE}')
print(f'锁定文件: {len(snapshot["files"])}个')
for name, info in snapshot['files'].items():
    if info == 'MISSING':
        print(f'  ❌ {name}')
    else:
        print(f'  ✅ {name} ({info["lines"]}行, {info["size"]}B)')
