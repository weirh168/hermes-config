#!/usr/bin/env python3
"""
福运堂 · 预测记录系统
记录命理分析中的预测，为回测提供数据基础

用法:
  python3 predict_record.py add --八字 "丙辰 甲午 甲辰 戊辰" --姓名 "韦荣浩" --类别 "事业" --预测 "2026年事业..." --期限 "2026-12-31"
  python3 predict_record.py list [--status pending] [--category 事业]
  python3 predict_record.py get <id>
  python3 predict_record.py count
"""

import json
import os
import sys
import uuid
from datetime import datetime

DB_PATH = os.path.expanduser("~/.hermes/profiles/mingli/scripts/predictions.db.json")

def load_db():
    """加载预测数据库"""
    if os.path.exists(DB_PATH):
        with open(DB_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {"predictions": [], "stats": {
        "total": 0, "accurate": 0, "semi_accurate": 0,
        "inaccurate": 0, "pending": 0, "by_category": {},
        "last_updated": datetime.now().isoformat()
    }}

def save_db(db):
    """保存预测数据库"""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    # 更新统计
    db["stats"]["total"] = len(db["predictions"])
    db["stats"]["accurate"] = sum(1 for p in db["predictions"] if p["status"] == "✅ 准确的")
    db["stats"]["semi_accurate"] = sum(1 for p in db["predictions"] if p["status"] == "◐ 半准的")
    db["stats"]["inaccurate"] = sum(1 for p in db["predictions"] if p["status"] == "❌ 不准确的")
    db["stats"]["pending"] = sum(1 for p in db["predictions"] if p["status"] == "⏳ 待验证")
    
    # 按类别统计
    cat_stats = {}
    for p in db["predictions"]:
        cat = p["category"]
        if cat not in cat_stats:
            cat_stats[cat] = {"total": 0, "accurate": 0, "semi": 0, "inaccurate": 0, "pending": 0}
        cat_stats[cat]["total"] += 1
        if p["status"] == "✅ 准确的":
            cat_stats[cat]["accurate"] += 1
        elif p["status"] == "◐ 半准的":
            cat_stats[cat]["semi"] += 1
        elif p["status"] == "❌ 不准确的":
            cat_stats[cat]["inaccurate"] += 1
        else:
            cat_stats[cat]["pending"] += 1
    db["stats"]["by_category"] = cat_stats
    db["stats"]["last_updated"] = datetime.now().isoformat()
    
    with open(DB_PATH, 'w', encoding='utf-8') as f:
        json.dump(db, f, ensure_ascii=False, indent=2)

def add_prediction(bazi, name, category, prediction, deadline, confidence=0.7, tags=None, source_case_id=""):
    """添加一条预测记录"""
    db = load_db()
    record = {
        "id": str(uuid.uuid4())[:8],
        "timestamp": datetime.now().isoformat(),
        "bazi": bazi,
        "name": name,
        "category": category,
        "prediction": prediction,
        "confidence": confidence,
        "deadline": deadline if deadline else "",
        "status": "⏳ 待验证",
        "actual_result": "",
        "verification_date": "",
        "analysis_notes": "",
        "source": "mingli-analysis",
        "tags": tags if tags else [],
        "source_case_id": source_case_id
    }
    db["predictions"].append(record)
    save_db(db)
    return record["id"]

def list_predictions(status=None, category=None, limit=20):
    """列出预测记录"""
    db = load_db()
    preds = db["predictions"]
    if status:
        preds = [p for p in preds if p["status"] == status]
    if category:
        preds = [p for p in preds if p["category"] == category]
    # 按时间倒序
    preds.sort(key=lambda x: x["timestamp"], reverse=True)
    return preds[:limit]

def get_prediction(pred_id):
    """获取单条预测"""
    db = load_db()
    for p in db["predictions"]:
        if p["id"] == pred_id:
            return p
    return None

def verify_prediction(pred_id, status, actual_result, analysis_notes=""):
    """验证一条预测"""
    db = load_db()
    for p in db["predictions"]:
        if p["id"] == pred_id:
            p["status"] = status
            p["actual_result"] = actual_result
            p["verification_date"] = datetime.now().isoformat()
            if analysis_notes:
                p["analysis_notes"] = analysis_notes
            save_db(db)
            return True
    return False

def get_stats():
    """获取统计概览"""
    db = load_db()
    return db["stats"]

def get_overdue():
    """获取逾期未验证的预测"""
    db = load_db()
    now = datetime.now().isoformat()
    overdue = []
    for p in db["predictions"]:
        if p["status"] == "⏳ 待验证" and p["deadline"] and p["deadline"] < now[:10]:
            overdue.append(p)
    return overdue

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    action = sys.argv[1]
    
    if action == "add":
        kwargs = {}
        for i in range(2, len(sys.argv)-1, 2):
            key = sys.argv[i].lstrip("--")
            val = sys.argv[i+1]
            kwargs[key] = val
        pid = add_prediction(
            bazi=kwargs.get("八字", ""),
            name=kwargs.get("姓名", ""),
            category=kwargs.get("类别", "综合"),
            prediction=kwargs.get("预测", ""),
            deadline=kwargs.get("期限", ""),
            confidence=float(kwargs.get("信度", "0.7")),
            tags=kwargs.get("标签", "").split(",") if kwargs.get("标签") else [],
            source_case_id=kwargs.get("案例ID", "")
        )
        print(f"✅ 预测已记录 | ID: {pid}")
        print(f"   八字: {kwargs.get('八字', '')}")
        print(f"   姓名: {kwargs.get('姓名', '')}")
        print(f"   类别: {kwargs.get('类别', '综合')}")
        print(f"   预测: {kwargs.get('预测', '')[:60]}...")
        print(f"   期限: {kwargs.get('期限', '未设')}")

    elif action == "list":
        status = None
        category = None
        for i in range(2, len(sys.argv)):
            if sys.argv[i] == "--status" and i+1 < len(sys.argv):
                status = sys.argv[i+1]
            if sys.argv[i] == "--category" and i+1 < len(sys.argv):
                category = sys.argv[i+1]
        
        preds = list_predictions(status, category)
        if not preds:
            print("📭 暂无预测记录")
        else:
            print(f"\n📊 共 {len(preds)} 条预测 (显示最新):\n")
            print(f"{'ID':8s} {'状态':12s} {'类别':6s} {'姓名':10s} {'预测':50s}")
            print("-" * 90)
            for p in preds:
                pred_short = p["prediction"][:48] + ".." if len(p["prediction"]) > 48 else p["prediction"]
                print(f"{p['id']:8s} {p['status']:12s} {p['category']:6s} {p['name'] or '-':10s} {pred_short}")

    elif action == "get":
        if len(sys.argv) < 3:
            print("❌ 需要指定 ID")
            sys.exit(1)
        p = get_prediction(sys.argv[2])
        if p:
            print(f"\n📋 预测详情\n")
            print(f"  ID:          {p['id']}")
            print(f"  时间:        {p['timestamp'][:19]}")
            print(f"  八字:        {p['bazi']}")
            print(f"  姓名:        {p['name']}")
            print(f"  类别:        {p['category']}")
            print(f"  预测:        {p['prediction']}")
            print(f"  期限:        {p['deadline'] or '未设'}")
            print(f"  状态:        {p['status']}")
            print(f"  信度:        {p['confidence']}")
            if p['actual_result']:
                print(f"  实际结果:    {p['actual_result']}")
                print(f"  验证时间:    {p['verification_date'][:19]}")
                print(f"  分析备注:    {p['analysis_notes']}")
            print(f"  标签:        {', '.join(p['tags']) if p['tags'] else '无'}")
        else:
            print(f"❌ 未找到 ID: {sys.argv[2]}")

    elif action == "verify":
        if len(sys.argv) < 5:
            print("用法: predict_record.py verify <id> <状态> <实际结果> [备注]")
            print("状态: ✅ 准确的 / ◐ 半准的 / ❌ 不准确的")
            sys.exit(1)
        pid = sys.argv[2]
        status = sys.argv[3]
        result = sys.argv[4]
        notes = " ".join(sys.argv[5:]) if len(sys.argv) > 5 else ""
        if verify_prediction(pid, status, result, notes):
            print(f"✅ 预测 {pid} 已回测: {status}")
        else:
            print(f"❌ 未找到 ID: {pid}")

    elif action == "stats":
        s = get_stats()
        print(f"\n📊 预测回测统计\n")
        print(f"  总记录:      {s['total']} 条")
        print(f"  ✅ 准确的:   {s['accurate']} ({s['accurate']/s['total']*100:.1f}%)" if s['total'] > 0 else "  ✅ 准确的:   0")
        print(f"  ◐ 半准的:   {s['semi_accurate']} ({s['semi_accurate']/s['total']*100:.1f}%)" if s['total'] > 0 else "  ◐ 半准的:   0")
        print(f"  ❌ 不准确的: {s['inaccurate']} ({s['inaccurate']/s['total']*100:.1f}%)" if s['total'] > 0 else "  ❌ 不准确的: 0")
        print(f"  ⏳ 待验证:   {s['pending']}\n")
        if s['by_category']:
            print(f"  按类别:\n")
            for cat, cs in sorted(s['by_category'].items()):
                acc_rate = cs['accurate']/cs['total']*100 if cs['total'] > 0 else 0
                print(f"    {cat}: {cs['total']}条 | 准确率 {acc_rate:.0f}%")

    elif action == "overdue":
        overdue = get_overdue()
        if not overdue:
            print("✅ 无逾期待验证预测")
        else:
            print(f"\n⚠️ 以下 {len(overdue)} 条预测已逾期未验证:\n")
            for p in overdue:
                print(f"  [{p['id']}] {p['name']} | {p['category']} | 期限: {p['deadline']} | {p['prediction'][:50]}")

    elif action == "count":
        db = load_db()
        print(f"总预测数: {len(db['predictions'])}")

    else:
        print(f"❌ 未知操作: {action}")
        print(__doc__)
