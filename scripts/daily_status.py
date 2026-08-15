#!/usr/bin/env python3
"""福运堂 · 每日状态汇总 — 生成简洁报告推送到微信"""
import json, os, sys
from datetime import datetime, timedelta
from pathlib import Path

SCRIPTS = Path("C:/Users/P15/AppData/Local/hermes/scripts")
PROFILE = Path("C:/Users/P15/AppData/Local/hermes/profiles/mingli")
KB = Path("E:/课程/命理知识库")

def count_files(path, pattern="*"):
    """统计文件数"""
    try:
        return len(list(Path(path).rglob(pattern)))
    except:
        return "?"

def stat():
    now = datetime.now()
    today = now.strftime("%Y-%m-%d")
    
    lines = []
    lines.append(f"福运堂 · 每日状态  {today}")
    lines.append("━" * 30)
    
    # ── 预测库 ──
    try:
        with open(SCRIPTS / "predictions.db.json") as f:
            db = json.load(f)
        total = db["stats"]["total"]
        accurate = db["stats"]["accurate"]
        pending = db["stats"]["pending"]
        
        # 本月到期
        month_end = (now.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
        this_month = 0
        for p in db["predictions"]:
            dl = p.get("deadline", "")
            if dl and dl <= month_end.strftime("%Y-%m-%d") and dl >= now.strftime("%Y-%m-01"):
                s = str(p.get("status", ""))
                if "待验证" in s or "pending" in s:
                    this_month += 1
        
        lines.append(f"📊 预测库: {total}条 | ✅准确{accurate} | ⏳待验证{pending} | 📅本月到期{this_month}条")
    except Exception as e:
        lines.append(f"📊 预测库: 读取失败 ({e})")
    
    # ── 回归测试 ──
    try:
        import subprocess
        r = subprocess.run(["python3", str(SCRIPTS / "regression_test.py")], 
                          capture_output=True, text=True, timeout=30)
        if "全部通过" in r.stdout:
            # extract count
            for l in r.stdout.split("\n"):
                if "全部通过" in l:
                    lines.append(f"🧪 回归测试: {l.strip()}")
                    break
        else:
            lines.append("🧪 回归测试: ❌ 失败！")
    except:
        lines.append("🧪 回归测试: 跳过")
    
    # ── 案例库 ──
    case_count = count_files(KB / "03_案例库", "*.md") if (KB / "03_案例库").exists() else count_files(KB, "*案例*")
    lines.append(f"📁 案例库: ~{case_count}例")
    
    # ── 知识库 ──
    if KB.exists():
        kbtotal = count_files(KB, "*.md")
        lines.append(f"📚 知识库: ~{kbtotal}篇")
    
    # ── 注册表 ──
    try:
        with open(SCRIPTS / "birth_registry.json") as f:
            reg = json.load(f)
        lines.append(f"👤 注册表: {len(reg)}人")
    except:
        pass
    
    # ── 核心文件 ──
    engine_ok = (SCRIPTS / "engine.py").exists()
    bazi_ok = (SCRIPTS / "bazi.py").exists()
    config_ok = (PROFILE / "config.yaml").exists()
    all_ok = engine_ok and bazi_ok and config_ok
    lines.append(f"🔧 核心文件: {'✅' if all_ok else '❌'} engine/bazi/config")
    
    # ── 安全巡检 ──
    try:
        import subprocess
        r = subprocess.run(["python3", str(SCRIPTS / "upgrade_safety.py"), "--check"],
                          capture_output=True, text=True, timeout=15)
        safe_ok = "回归: ✅" in r.stdout
        safe_line = [l for l in r.stdout.split("\n") if "回归:" in l]
        lines.append(f"🛡️ 安全巡检: {'✅' if safe_ok else '⚠️'} {safe_line[0].strip() if safe_line else '?'}")
        # 检查备份新鲜度
        backups = sorted(list(BACKUP_ROOT.glob("*")), key=os.path.getmtime, reverse=True)
        if backups:
            latest = max(backups, key=os.path.getmtime)
            age_min = (now.timestamp() - os.path.getmtime(latest)) // 60
            if age_min > 1440:  # 超过1天
                lines.append("  备份: ⚠️ 超过24小时未备份")
    except:
        pass
    
    # ── 收尾 ──
    lines.append("━" * 30)
    lines.append(f"下次推送: 明日 08:00 | {now.strftime('%H:%M')}生成")
    
    return "\n".join(lines)

if __name__ == "__main__":
    report = stat()
    print(report)
    
    # 归档
    archive = Path("C:/Users/P15/AppData/Local/hermes/profiles/mingli/cron/output")
    archive.mkdir(parents=True, exist_ok=True)
    fname = f"daily_status_{datetime.now().strftime('%Y%m%d')}.txt"
    with open(archive / fname, "w") as f:
        f.write(report)
