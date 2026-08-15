#!/usr/bin/env python3
"""案例库自动评分填充 — 对748例空数据执行 rate_mingju + is_cong_ge + check_tiaohou"""
import sys, json, os
sys.path.insert(0, 'C:/Users/P15/AppData/Local/hermes/profiles/mingli/scripts')
from engine import *

DB = 'C:/Users/P15/AppData/Local/hermes/profiles/mingli/scripts/case_master_unified.json'
with open(DB) as f:
    db = json.load(f)

enriched = 0
for c in db:
    if c.get('评分', 0) > 0:
        continue  # 已有数据跳过
    try:
        bazi = c.get('bazi', '')
        if not bazi or len(bazi.split()) != 4:
            continue
        r = rate_mingju(bazi)
        cg = is_cong_ge(bazi)
        th = check_tiaohou(bazi)
        c['评分'] = r.get('score', 0)
        c['等级'] = r.get('level', '')
        c['从格'] = cg.get('类型', '非从格')
        c['调候'] = th.get('调候', '')
        c['标签'] = cg.get('类型', '') if cg.get('从格') else ''
        enriched += 1
        if enriched % 100 == 0:
            print(f'  已完成 {enriched}...')
    except Exception as e:
        print(f'  跳过 {c.get("bazi","?")}: {e}')
        continue

with open(DB, 'w') as f:
    json.dump(db, f, ensure_ascii=False, indent=2)

print(f'填充完成: {enriched}例')
