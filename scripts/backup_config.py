#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =========================================
# 配置备份 - 每天凌晨3点执行（Python版，覆盖全部6 profile）
# =========================================
import os
import shutil
import subprocess
from datetime import datetime

BASE = r"C:/Users/P15/AppData/Local/hermes/profiles"
PROFILES = ["fengshui", "mingli", "weixin-bazi", "sauerkraut", "coding", "marketing"]

BACKUP_ROOT = r"E:/课程/backups"
DAY = datetime.now().strftime("%Y%m%d")
BACKUP_DIR = os.path.join(BACKUP_ROOT, DAY)


def main():
    os.makedirs(BACKUP_DIR, exist_ok=True)
    for p in PROFILES:
        pd = os.path.join(BASE, p)
        if not os.path.isdir(pd):
            print(f"  skip {p}")
            continue
        # config.yaml
        cfg = os.path.join(pd, "config.yaml")
        if os.path.exists(cfg):
            shutil.copy2(cfg, os.path.join(BACKUP_DIR, f"{p}_config.yaml"))
        # memories
        mem = os.path.join(pd, "memories")
        if os.path.isdir(mem):
            dst_mem = os.path.join(BACKUP_DIR, f"{p}_memories")
            if os.path.exists(dst_mem):
                shutil.rmtree(dst_mem)
            shutil.copytree(mem, dst_mem)
        # SOUL / AGENTS
        for fn in ["SOUL.md", "AGENTS.md"]:
            fp = os.path.join(pd, fn)
            if os.path.exists(fp):
                shutil.copy2(fp, os.path.join(BACKUP_DIR, f"{p}_{fn}"))
        # .env 密钥备份
        envf = os.path.join(pd, ".env")
        if os.path.exists(envf):
            shutil.copy2(envf, os.path.join(BACKUP_DIR, f"{p}_env"))
        print(f"  {p} ok")

    # cron 清单
    try:
        r = subprocess.run(["hermes", "cron", "list"], capture_output=True, text=True, timeout=60)
        with open(os.path.join(BACKUP_DIR, "cron_jobs.txt"), "w", encoding="utf-8") as f:
            f.write(r.stdout + r.stderr)
    except Exception as e:
        print(f"  ⚠️ cron 备份失败: {e}")

    # 知识库清单
    for name, path in [("mingli", r"E:/课程/命理知识库"), ("fengshui", r"E:/课程/国学风水知识库")]:
        if os.path.isdir(path):
            listing = []
            for root, dirs, files in os.walk(path):
                listing.append(os.path.join(root, ""))
                for fn in files:
                    listing.append(os.path.join(root, fn))
            with open(os.path.join(BACKUP_DIR, f"{name}_kb_listing.txt"), "w", encoding="utf-8") as f:
                f.write("\n".join(listing))
            print(f"  {name} KB listing: {len(listing)} 项")

    n = sum(len(fs) for _, _, fs in os.walk(BACKUP_DIR))
    print(f"✅ 备份完成: {BACKUP_DIR}")
    print(f"文件数: {n}")


if __name__ == "__main__":
    main()
