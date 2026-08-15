#!/usr/bin/env python3
"""命理案例库查询"""
import json, sys

DB = "C:/Users/P15/AppData/Local/hermes/scripts/case_master_unified.json"
with open(DB) as f:
    db = json.load(f)

q = sys.argv[1] if len(sys.argv) > 1 else ""
if not q:
    print(f"总案例: {len(db)}条")
    print("用法: query_case.py <日主/来源/标签>")
    sys.exit(0)

res = [c for c in db if any(q in str(v) for v in c.values())]
print(f"找到 {len(res)} 条:")
for r in res[:15]:
    print(f"  {r['bazi']} | {r.get('日主','?')}日 | {r.get('评分',0)} {r['等级']} | {r['来源']} | {r.get('标签','')[:30]}")
