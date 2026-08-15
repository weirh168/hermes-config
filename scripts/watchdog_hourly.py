#!/usr/bin/env python3
"""福运堂 · 高频巡检 — 每2小时扫描关键指标，只在有情况时报警"""
import json, os, sys
from datetime import datetime, timedelta
from pathlib import Path

SCRIPTS = Path("C:/Users/P15/AppData/Local/hermes/scripts")
STATE = Path("C:/Users/P15/AppData/Local/hermes/profiles/mingli/cron/state")
STATE.mkdir(parents=True, exist_ok=True)

def now():
    return datetime.now()

def load_json(p):
    try:
        with open(p) as f:
            return json.load(f)
    except:
        return None

def check_predictions():
    """检查即将到期的预测"""
    db = load_json(SCRIPTS / "predictions.db.json")
    if not db:
        return None
    
    cutoff = (now() + timedelta(hours=48)).strftime("%Y-%m-%d")
    urgent = []
    for p in db["predictions"]:
        status = str(p.get("status", ""))
        if "待验证" not in status and "pending" not in status:
            continue
        deadline = p.get("deadline", "")
        if deadline and deadline <= cutoff:
            urgent.append({
                "id": p.get("id", "?")[:8],
                "cat": p.get("category", "?"),
                "text": p.get("prediction", "")[:60],
                "dl": deadline
            })
    return urgent if urgent else None

def check_regression():
    """检查上次回归测试是否通过"""
    last_run_file = STATE / "last_regression.txt"
    try:
        r = __import__("subprocess").run(
            ["python3", str(SCRIPTS / "regression_test.py")],
            capture_output=True, text=True, timeout=30
        )
        passed = "全部通过" in r.stdout
        with open(last_run_file, "w") as f:
            f.write(f"{now().isoformat()} {'PASS' if passed else 'FAIL'}")
        return None if passed else r.stdout[-200:]
    except Exception as e:
        return f"回归测试异常: {e}"

def main():
    alerts = []
    
    # 1. 预测到期
    urgent = check_predictions()
    if urgent:
        alerts.append(f"📅 预测到期提醒（48h内 {len(urgent)}条）:")
        for u in urgent:
            alerts.append(f"  [{u['cat']}] {u['text']}... → {u['dl']}")
    
    # 2. 回归测试
    reg_fail = check_regression()
    if reg_fail:
        alerts.append(f"🧪 回归测试异常:\n{reg_fail}")
    
    # 3. 视频健康检查 (10:00-12:00 之间检查今日视频)
    h = now().hour
    if 10 <= h <= 12:
        try:
            r = __import__("subprocess").run(
                [sys.executable or "python3", str(SCRIPTS / "video-health-check.py"), "--alert"],
                capture_output=True, text=True, timeout=30
            )
            if r.stdout.strip() and "正常" not in r.stdout:
                alerts.append(f"🎬 视频: {r.stdout.strip()}")
        except Exception as e:
            pass  # 不因为视频检查失败而报警
    
    if not alerts:
        # 静默 — watchdog 模式
        return
    
    print("\n".join(alerts))

if __name__ == "__main__":
    main()
