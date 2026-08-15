#!/usr/bin/env python3
"""
🛡️ 福运命理系统 · 秒级恢复
system_restore.py --force     → 完全恢复
system_restore.py --dry-run   → 预览恢复操作
system_restore.py --check     → 检查完整性
"""
import os, sys, shutil, json, subprocess
from datetime import datetime

HERMES = os.path.expanduser("~/.hermes")
BACKUP = "E:/课程/命理知识库/.system_backup"
LOG = "/tmp/system_restore.log"
log_lines = []

def log(msg, nl=True):
    ts = datetime.now().strftime("%H:%M:%S")
    line = f"[{ts}] {msg}"
    log_lines.append(line)
    print(line)
    if nl: pass

def ok(msg): log(f"  ✅ {msg}")
def fail(msg): log(f"  ❌ {msg}")
def info(msg): log(f"  ℹ️  {msg}")

def restore_dir(src_rel, dst_rel):
    """从backup恢复目录"""
    src = os.path.join(BACKUP, src_rel)
    dst = os.path.join(HERMES, dst_rel)
    if not os.path.exists(src):
        return 0, []
    restored = []
    for root, dirs, files in os.walk(src):
        for f in files:
            fp = os.path.join(root, f)
            rel = os.path.relpath(fp, src)
            target = os.path.join(dst, rel)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            shutil.copy2(fp, target)
            restored.append(os.path.join(dst_rel, rel))
    return len(restored), restored

def dry_run(src_rel, dst_rel, label):
    """预览恢复"""
    src = os.path.join(BACKUP, src_rel)
    if not os.path.exists(src):
        info(f"{label}: 无备份")
        return 0
    count = 0
    for root, dirs, files in os.walk(src):
        for f in files:
            fp = os.path.join(root, f)
            rel = os.path.relpath(fp, src)
            target = os.path.join(HERMES, dst_rel, rel)
            count += 1
            sz = os.path.getsize(fp)
            exists = "⚠️ 已存在" if os.path.exists(target) else "➡️ 新恢复"
            print(f"    {exists}: {os.path.join(dst_rel, rel)} ({sz:,} bytes)")
    return count

def do_restore():
    """执行恢复"""
    log(f"\n{'='*50}")
    log(f"🛡️  福运命理系统恢复")
    log(f"{'='*50}")
    
    total = 0
    
    # 1. Skills
    log("\n📚 恢复 Skills...")
    n, files = restore_dir("skills", "skills")
    total += n
    if n > 0:
        ok(f"恢复 {n} 个skill文件")
        for f in files[:5]:
            info(f"  {f}")
        if n > 5: info(f"  ...及 {n-5} 个其他文件")
    else:
        fail("无skill备份")
    
    # 2. Scripts (only engine.py and bazi.py)
    log("\n⚙️  恢复引擎脚本...")
    for script in ["engine.py", "bazi.py", "case_master_unified.json"]:
        src = os.path.join(BACKUP, "scripts", script)
        dst = os.path.join(HERMES, "scripts", script)
        if os.path.exists(src):
            shutil.copy2(src, dst)
            sz = os.path.getsize(src)
            ok(f"{script} ({sz:,} bytes)")
            total += 1
        else:
            fail(f"{script} 不在备份中")
    
    # 3. Config
    log("\n📝 恢复配置文件...")
    config_files = ["config.yaml", "SOUL.md"]
    for cf in config_files:
        src = os.path.join(BACKUP, "config", cf)
        dst = os.path.join(HERMES, "profiles", "mingli", cf)
        if os.path.exists(src):
            shutil.copy2(src, dst)
            ok(f"{cf} 已恢复")
            total += 1
        else:
            fail(f"{cf} 不在备份中")
    
    # 4. 福运命理法则.md
    log("\n📖 恢复法则手册...")
    fuyun_src = "E:/课程/命理知识库/福运命理法则.md"
    fuyun_dst = os.path.join(HERMES, "scripts", "福运命理法则.md")
    if os.path.exists(fuyun_src):
        shutil.copy2(fuyun_src, fuyun_dst)
        ok(f"福运命理法则.md ({os.path.getsize(fuyun_src):,} bytes)")
        total += 1
    else:
        fail("福运命理法则.md 缺失")
    
    # 5. 重启gateway
    log("\n🔄 重启Gateway...")
    try:
        subprocess.run(["pkill", "-f", "hermes gateway"], capture_output=True, timeout=5)
        import time
        time.sleep(4)
        r = subprocess.run(["hermes", "gateway", "status"], capture_output=True, text=True, timeout=10)
        if "running" in r.stdout:
            ok("Gateway 已重启")
        else:
            fail(f"Gateway 状态异常: {r.stdout[:60]}")
    except Exception as e:
        fail(f"Gateway 重启失败: {e}")
    
    # 6. 验证
    log("\n🔍 系统验证...")
    try:
        r = subprocess.run(["python3", os.path.join(HERMES, "scripts", "system-protect.py"), "verify"],
                          capture_output=True, text=True, timeout=30)
        if "全部正常" in r.stdout:
            ok("系统全部正常")
        else:
            lines = [l for l in r.stdout.split("\n") if "✅" in l or "❌" in l]
            for l in lines[-3:]:
                info(l.strip())
    except Exception as e:
        fail(f"验证失败: {e}")
    
    # Summary
    log(f"\n{'='*50}")
    log(f"📊 恢复摘要: {total} 个文件")
    log(f"{'='*50}")
    
    # Save to log
    with open(LOG, "w") as f:
        f.write("\n".join(log_lines))

def do_dry_run():
    """预览恢复"""
    log(f"\n{'='*50}")
    log(f"🔍 预览恢复操作")
    log(f"{'='*50}")
    
    total = 0
    total += dry_run("skills", "skills", "Skills")
    total += dry_run("scripts", "scripts", "引擎脚本")
    total += dry_run("config", "profiles/mingli", "配置文件")
    
    fuyun = "E:/课程/命理知识库/福运命理法则.md"
    if os.path.exists(fuyun):
        sz = os.path.getsize(fuyun)
        dst = os.path.join(HERMES, "scripts", "福运命理法则.md")
        exists = "⚠️ 已存在" if os.path.exists(dst) else "➡️ 新恢复"
        print(f"    {exists}: scripts/福运命理法则.md ({sz:,} bytes)")
        total += 1
    
    log(f"\n📊 共 {total} 个文件待恢复")

def do_check():
    """检查当前系统完整性"""
    log(f"\n{'='*50}")
    log(f"🔍 系统完整性检查")
    log(f"{'='*50}")
    
    checks = [
        ("福运命理法则.md", os.path.exists("E:/课程/命理知识库/福运命理法则.md")),
        ("engine.py", os.path.exists(os.path.join(HERMES, "scripts", "engine.py"))),
        ("bazi.py", os.path.exists(os.path.join(HERMES, "scripts", "bazi.py"))),
        ("case_master.json", os.path.exists(os.path.join(HERMES, "scripts", "case_master_unified.json"))),
        ("mangpai-duanming", os.path.exists(os.path.join(HERMES, "skills", "mangpai-duanming", "SKILL.md"))),
        ("bazi-analysis-template", os.path.exists(os.path.join(HERMES, "skills", "bazi-analysis-template", "SKILL.md"))),
        ("bazi-analysis-format", os.path.exists(os.path.join(HERMES, "skills", "bazi-analysis-format", "SKILL.md"))),
        ("mingli-rules", os.path.exists(os.path.join(HERMES, "skills", "mingli-rules", "SKILL.md"))),
        ("mingli-marketing-system", os.path.exists(os.path.join(HERMES, "skills", "mingli-marketing-system", "SKILL.md"))),
        ("mingli-pipeline", os.path.exists(os.path.join(HERMES, "skills", "mingli-pipeline", "SKILL.md"))),
    ]
    
    all_ok = True
    for name, exists in checks:
        if exists:
            ok(name)
        else:
            fail(name)
            all_ok = False
    
    log(f"\n{'✅ 系统完整' if all_ok else '❌ 有缺失，请执行 --force 恢复'}")

if __name__ == "__main__":
    if "--dry-run" in sys.argv:
        do_dry_run()
    elif "--check" in sys.argv:
        do_check()
    elif "--force" in sys.argv:
        do_restore()
    else:
        print("用法: python system_restore.py [--force | --dry-run | --check]")
        print("  --force    完全恢复系统")
        print("  --dry-run  预览恢复操作")
        print("  --check    检查完整性")
