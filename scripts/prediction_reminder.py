#!/usr/bin/env python3
"""
预测到期验证提醒
每天自动检查 → 输出待验证预测清单
到期未验证的预测会被标记为逾期

用法:
  python prediction_reminder.py           # 完整提醒输出
  python prediction_reminder.py --due     # 只看已到期
  python prediction_reminder.py --soon    # 只看30天内到期
"""
import json, sys, os
from datetime import datetime, date

DB_PATH = os.path.expanduser("~/.hermes/profiles/mingli/scripts/predictions.db.json")
if not os.path.exists(DB_PATH):
    DB_PATH = "C:/Users/P15/AppData/Local/hermes/profiles/mingli/scripts/predictions.db.json"

TODAY = date.today()

def load():
    with open(DB_PATH, encoding="utf-8") as f:
        return json.load(f)

def parse_deadline(d):
    if not d:
        return None
    try:
        return datetime.strptime(d, "%Y-%m-%d").date()
    except:
        return None

def main():
    db = load()
    preds = db.get("predictions", [])
    
    overdue = []       # 已过期未验证
    due_soon = []      # 30天内到期
    due_later = []     # 30天以上
    verified = []      # 已验证
    no_deadline = []   # 无期限

    for p in preds:
        dl = parse_deadline(p.get("deadline", ""))
        status = p.get("status", "")
        is_verified = "准确" in status or "不准确" in status
        
        if is_verified:
            verified.append(p)
            continue
        if not dl:
            no_deadline.append(p)
            continue
        
        days_left = (dl - TODAY).days
        if days_left < 0:
            overdue.append((p, abs(days_left)))
        elif days_left <= 30:
            due_soon.append((p, days_left))
        else:
            due_later.append((p, days_left))
    
    # 排序：最紧迫的排前面
    overdue.sort(key=lambda x: -x[1])
    due_soon.sort(key=lambda x: x[1])
    due_later.sort(key=lambda x: x[1])
    
    # 输出
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    
    if mode == "--due":
        _show_due(overdue)
        return
    if mode == "--soon":
        _show_soon(due_soon)
        return
    
    # 完整输出
    print(f"📊 预测验证提醒 · {TODAY}\n")
    print(f"总预测: {len(preds)} | ✅ 已验证: {len(verified)} | "
          f"⏳ 待验证: {len(preds)-len(verified)}")
    
    if overdue:
        print(f"\n🔴 已过期未验证 ({len(overdue)}条)")
        print(f"{'─'*60}")
        for p, days in overdue[:10]:
            _print_pred(p, days, "逾期")
    
    if due_soon:
        print(f"\n🟡 30天内到期 ({len(due_soon)}条)")
        print(f"{'─'*60}")
        for p, days in due_soon[:10]:
            _print_pred(p, days, "即将到期")
    
    if verified:
        print(f"\n🟢 最近已验证 ({len(verified)}条)")
        print(f"{'─'*60}")
        for p in verified[-3:]:
            _print_pred(p, 0, p.get("status",""))
    
    # 统计
    total_pending = len(overdue) + len(due_soon) + len(due_later) + len(no_deadline)
    print(f"\n{'='*60}")
    print(f"⏳ 待验证合计: {total_pending}")
    print(f"   ├─ 🔴 已逾期: {len(overdue)}")
    print(f"   ├─ 🟡 30天内到期: {len(due_soon)}")
    print(f"   ├─ 🟢 30天后到期: {len(due_later)}")
    print(f"   └─ ⚪ 无期限: {len(no_deadline)}")
    print(f"✅ 已验证: {len(verified)} (准确率: ?)")
    print(f"\n💡 验证方法: python predict_record.py list --status pending")
    print(f"💡 标记验证: python predict_record.py verify <id> --result 准确/不准确")

def _print_pred(p, days, tag):
    name = p.get("name", "?")
    cat = p.get("category", "?")
    pred = p.get("prediction", "")[:50]
    dl = p.get("deadline", "无期限")
    pid = p.get("id", "")[:8]
    if tag == "逾期":
        flag = f"逾期{days}天"
    elif tag == "即将到期":
        flag = f"剩{days}天"
    else:
        flag = tag
    print(f"  [{flag}] {name}({cat})")
    print(f"    {pred}")
    print(f"    期限: {dl}  ID: {pid}")
    print()

def _show_due(overdue):
    print(f"🔴 已逾期预测 ({len(overdue)}条)\n")
    for p, days in overdue:
        _print_pred(p, days, f"逾期{days}天")

def _show_soon(due_soon):
    print(f"🟡 30天内到期预测 ({len(due_soon)}条)\n")
    for p, days in due_soon:
        _print_pred(p, days, f"剩{days}天")

if __name__ == "__main__":
    main()
