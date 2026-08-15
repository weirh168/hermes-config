#!/usr/bin/env python3
"""命理案例自动归类工具 — 新案例自动写入统一库"""
import json, sys, os
from engine import analyze, parse_bazi

DB_PATH = os.path.expanduser("~/.hermes/scripts/case_master_unified.json")

def add_case(bazi, source, tag=""):
    with open(DB_PATH) as f:
        db = json.load(f)
    
    # 去重
    existing = {c["bazi"] for c in db}
    if bazi in existing:
        print(f"[已存在] {bazi}")
        return
    
    r = analyze(bazi)
    dm = parse_bazi(bazi)["day_gan"]
    entry = {
        "bazi": bazi, "日主": dm,
        "评分": r["格局评分"]["score"],
        "等级": r["格局评分"]["level"].split("（")[0],
        "来源": source, "标签": tag[:40]
    }
    db.append(entry)
    with open(DB_PATH, 'w') as f:
        json.dump(db, f, ensure_ascii=False, indent=2)
    print(f"[已添加] {bazi} 来源:{source}")

if __name__ == "__main__":
    if len(sys.argv) >= 3:
        add_case(sys.argv[1], sys.argv[2], " ".join(sys.argv[3:]))
    else:
        print("用法: python3 add_case.py <八字> <来源> [标签]")
        print("示例: python3 add_case.py '甲子 乙丑 丙寅 丁卯' '个人分析' '韦某某'")
