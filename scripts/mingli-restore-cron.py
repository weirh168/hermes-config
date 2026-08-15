#!/usr/bin/env python3
"""Cron 任务重建脚本 — 从备份的 cron_metadata.txt 读取并重建"""
import json, os, subprocess, sys

BACKUP_DIR = "C:/Users/P15/AppData/Local/hermes/backups"
CRON_FILE = None

# 找最新的备份目录
for f in sorted(os.listdir(BACKUP_DIR), reverse=True):
    if f.endswith(".MANIFEST.txt") and f.startswith("mingli-"):
        ts = f.replace("mingli-","").replace(".MANIFEST.txt","")
        CRON_FILE = f"{BACKUP_DIR}/mingli-{ts}.MANIFEST.txt"
        break

if not CRON_FILE:
    print("❌ 未找到备份清单")
    sys.exit(1)

print(f"使用备份: {CRON_FILE}")
print()
print("恢复 Cron 任务需要手动执行以下命令：")
print("=" * 60)
print()

# 从备份中提取cron信息
# 注意：hermes cron create 需要用原参数重建
# 这里输出重建指南

cron_jobs = [
    ("每日08:00 · 命理文章收集", "0 8 * * *", "mingli-wechat-collect.sh", "no-agent"),
    ("每日08:00 · 大运回归测试", "0 8 * * *", 
     "cd C:/Users/P15/AppData/Local/hermes/scripts && python regression_test.py 2>&1 || echo '❌ 大运回归测试失败'", "no-agent"),
    ("每日08:00 · 预测回测逾期检查", "0 8 * * *", "prediction_reminder.py", "no-agent"),
    ("每周一09:30 · 真实命例采集", "30 9 * * 1",
     "cd C:/Users/P15/AppData/Local/hermes/scripts && python collect_real_cases.py 2>&1 >> C:/Users/P15/AppData/Local/hermes/logs/real_cases.log", "no-agent"),
    ("每30分钟 · config-guard巡检", "*/30 * * * *", "config-guard.py", "agent", "config-guard"),
    ("每10分钟 · clawbot-watchdog", "*/10 * * * *", "clawbot-launcher.sh", "no-agent"),
    ("一三五16:00 · 命理内容生成", "0 16 * * 1,3,5", "", "agent", "mingli-article-production"),
    ("每日19:00 · 命理知识日报", "0 19 * * *", "", "agent"),
]

for name, sched, script, mode, *skills in cron_jobs:
    print(f"# {name}")
    cmd = f'hermes cron create --name "{name.split("·")[1].strip()}" --schedule "{sched}"'
    if mode == "no-agent":
        cmd += f' --script "{script}" --no-agent'
    elif skills:
        cmd += f' --skills {skills[0]}'
    print(cmd)
    print()

print("=" * 60)
print()
print("一键重建所有 Cron（复制粘贴）：")
print("-" * 60)
for name, sched, script, mode, *skills in cron_jobs:
    job_name = name.split("·")[1].strip()
    cmd = f'hermes cron create --name "{job_name}" --schedule "{sched}"'
    if mode == "no-agent":
        # 转义双引号
        escaped_script = script.replace('"', '\\"')
        cmd += f' --script "{escaped_script}" --no-agent'
    elif skills:
        cmd += f' --skills {skills[0]}'
    print(cmd)
