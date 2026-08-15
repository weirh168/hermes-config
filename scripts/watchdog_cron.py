#!/usr/bin/env python3
"""看门狗 · 轻量版 — 只检查脚本存活+日志摘要，不重试"""
import os, json, subprocess
from datetime import datetime

SCRIPTS = {
    "collect_images.py": ("fengshui_图片采集", "C:/Users/P15/AppData/Local/hermes/profiles/fengshui/scripts/collect_images.py"),
    "daily_vision.py": ("fengshui_图片标注", "C:/Users/P15/AppData/Local/hermes/profiles/fengshui/scripts/daily_vision.py"),
    "fengshui-wechat-collect.py": ("公众号收集", "C:/Users/P15/AppData/Local/hermes/profiles/fengshui/scripts/fengshui-wechat-collect.py"),
    "sauerkraut-scraper.py": ("酸菜电商采集", "C:/Users/P15/AppData/Local/hermes/profiles/fengshui/scripts/sauerkraut-scraper.py"),
    "sauerkraut-video-inspo.py": ("酸菜视频素材", "C:/Users/P15/AppData/Local/hermes/profiles/fengshui/scripts/sauerkraut-video-inspo.py"),
}

LOG_FILE = "C:/Users/P15/AppData/Local/hermes/cron/output/watchdog_report.json"
os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
report = {"time": datetime.now().isoformat(), "checks": []}

for name, (label, path) in SCRIPTS.items():
    check = {"name": name, "label": label, "exists": os.path.exists(path)}
    if os.path.exists(path):
        mtime = os.path.getmtime(path)
        check["modified"] = datetime.fromtimestamp(mtime).isoformat()
        # Quick syntax check
        r = subprocess.run(["python3", "-m", "py_compile", path], capture_output=True, text=True, timeout=10)
        check["syntax_ok"] = r.returncode == 0
        if r.returncode != 0:
            check["syntax_error"] = r.stderr[:100]
    report["checks"].append(check)

with open(LOG_FILE, "w") as f:
    json.dump(report, f, indent=2, ensure_ascii=False)

ok = sum(1 for c in report["checks"] if c.get("exists") and c.get("syntax_ok"))
total = len(report["checks"])
print(f"看门狗: {ok}/{total} 脚本正常")
print(f"报告: {LOG_FILE}")
