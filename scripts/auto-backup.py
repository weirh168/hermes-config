#!/usr/bin/env python3
"""自动每日配置备份 — 保留最近30天"""
import shutil, json, os, subprocess, sys
from datetime import datetime, timezone, timedelta

HERMES_HOME = os.path.expanduser("~/.hermes")
BACKUP_ROOT = os.path.join(HERMES_HOME, "backups")
RETENTION_DAYS = 30

CRITICAL = [
    "config.yaml",
    ".env",
    "profiles/default/config.yaml",
    "profiles/fengshui/config.yaml",
    "profiles/mingli/config.yaml",
    "profiles/sauerkraut/config.yaml",
    "cron/jobs.json",
    "scripts/system-protect.py",
    "memories/MEMORY.md",
    "memories/USER.md",
]

def daily_backup():
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = os.path.join(BACKUP_ROOT, f"auto_{ts}")
    os.makedirs(path, exist_ok=True)
    count = 0
    for f in CRITICAL:
        src = os.path.join(HERMES_HOME, f)
        if os.path.exists(src):
            dst = os.path.join(path, f.replace("/", "__"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
            count += 1
    # 清理超过30天的
    cutoff = datetime.now() - timedelta(days=RETENTION_DAYS)
    for d in os.listdir(BACKUP_ROOT):
        dp = os.path.join(BACKUP_ROOT, d)
        if not os.path.isdir(dp) or not d.startswith("auto_"):
            continue
        try:
            mtime = datetime.fromtimestamp(os.path.getmtime(dp))
            if mtime < cutoff:
                shutil.rmtree(dp, ignore_errors=True)
        except:
            pass
    print(f"[SILENT] backup: {ts} ({count} files)")
    return True

if __name__ == "__main__":
    daily_backup()
