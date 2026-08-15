#!/usr/bin/env python3
"""
福运命理 · 配置锁
验证config.yaml中关键参数未被意外修改
注: fallback_providers走hermes内置model catalog，不依赖我们API key
"""
import yaml, sys
from pathlib import Path

PROFILE = Path.home() / '.hermes' / 'profiles' / 'mingli'
CONFIG = PROFILE / 'config.yaml'

try:
    with open(CONFIG) as f:
        cfg = yaml.safe_load(f)
except:
    print('❌ config.yaml不可读')
    sys.exit(1)

CHECKS = {
    'model.default': 'deepseek-v4-pro',
    'compression.threshold': 0.4,
    'compression.target_ratio': 0.2,
    'agent.max_turns': 150,
    'agent.gateway_timeout': 120,
    'approvals.mode': False,
    'delegation.subagent_auto_approve': True,
    # fallback走hermes内置catalog，不在此检查
}

errors = []
for path, expected in CHECKS.items():
    keys = path.split('.')
    val = cfg
    for k in keys:
        val = val.get(k) if isinstance(val, dict) else None
    if val != expected:
        errors.append(f'{path}: 期望={expected} 实际={val}')

# 检查后备链存在性（值可能变化，只验证数组非空）
fb = cfg.get('fallback_providers', [])
if len(fb) < 2:
    errors.append(f'fallback_providers: 至少需要2个后备 实际={fb}')

if errors:
    print(f'❌ 配置漂移 ({len(errors)}项):')
    for e in errors:
        print(f'  {e}')
    sys.exit(1)
else:
    print('✅ 全部关键配置参数锁定正常')
    hint = cfg.get('agent',{}).get('environment_hint','')
    for w in ['九大法则','三套叙事模板']:
        if w not in hint:
            print(f'  ⚠️ environment_hint缺少: {w}')
