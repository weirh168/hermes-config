#!/usr/bin/env python3
"""
福运堂 · 升级安全网
═══════════════════
在升级 Hermes 或修改脚本前执行，确保：
  1. 备份当前完整运行状态
  2. 记录版本基线（Hermes版本/Python版本/脚本哈希）
  3. 跑满回归测试
升级后执行：
  4. 比对版本变化
  5. 重新跑回归测试
  6. 发现问题自动回滚

用法：
  python upgrade_safety.py --pre      # 升级前执行（备份+记录基线）
  python upgrade_safety.py --post     # 升级后执行（比对+验证+回滚）
  python upgrade_safety.py --check    # 随时快速巡检
"""
import hashlib, json, os, shutil, subprocess, sys, time
from datetime import datetime
from pathlib import Path

PROFILE = Path.home() / ".hermes" / "profiles" / "mingli"
SCRIPTS = Path("C:/Users/P15/AppData/Local/hermes/scripts")
BACKUP_ROOT = Path("C:/Users/P15/AppData/Local/hermes/backups")
STATE_DIR = PROFILE / "cron" / "state"
VERSION_FILE = STATE_DIR / "upgrade_version.json"
PRE_BACKUP_DIR = None  # 运行时设置

def now(): return datetime.now().strftime("%Y%m%d_%H%M%S")

def run_cmd(cmd, timeout=30):
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        return r.returncode, r.stdout.strip(), r.stderr.strip()
    except subprocess.TimeoutExpired:
        return -1, "", "TIMEOUT"
    except Exception as e:
        return -1, "", str(e)

# ─── 核心文件清单 ───
CORE = [
    SCRIPTS / "engine.py", SCRIPTS / "bazi.py",
    SCRIPTS / "regression_test.py", SCRIPTS / "predict_record.py",
    SCRIPTS / "daily_status.py", SCRIPTS / "watchdog_hourly.py",
    SCRIPTS / "kb_watch.py", SCRIPTS / "baseline_snapshot.py",
    SCRIPTS / "post-upgrade-guard.py", SCRIPTS / "upgrade_safety.py",
    SCRIPTS / "birth_registry.json", SCRIPTS / "predictions.db.json",
    PROFILE / "config.yaml", PROFILE / "AGENTS.md",
]

def sha256(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

# ─── 版本基线 ───
def get_version_baseline():
    bl = {
        "timestamp": now(),
        "hermes": run_cmd("hermes --version 2>/dev/null || echo 'unknown'")[1],
        "python": sys.version[:30],
        "files": {}
    }
    for f in CORE:
        if f.exists():
            try:
                bl["files"][str(f.relative_to(Path.home()))] = {
                    "sha256": sha256(f), "size": f.stat().st_size, "lines": len(f.read_text().splitlines())
                }
            except:
                bl["files"][str(f.relative_to(Path.home()))] = {"sha256": "ERROR", "size": 0, "lines": 0}
    # site-packages 关键文件
    sp = Path("C:/Users/P15/.local/share/uv/tools/hermes-agent/lib/python3.12/site-packages")
    for key, path in [("AIAgent","run_agent.py"), ("agent_init","agent/agent_init.py"),
                       ("cli_setup","hermes_cli/cli_agent_setup_mixin.py")]:
        fp = sp / path
        if fp.exists():
            bl["files"][f"site-packages/{path}"] = {
                "sha256": sha256(fp), "size": fp.stat().st_size, "lines": len(fp.read_text().splitlines())
            }
    return bl

# ─── 备份 ───
def backup():
    global PRE_BACKUP_DIR
    tag = now()
    dst = BACKUP_ROOT / f"pre-upgrade-{tag}"
    dst.mkdir(parents=True, exist_ok=True)
    
    # 备份关键文件（保留相对路径）
    for f in CORE:
        if f.exists():
            rel = f.relative_to(Path.home())
            target = dst / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, target)
    
    # 备份基线
    bl_dir = PROFILE / "baselines"
    if bl_dir.exists():
        shutil.copytree(bl_dir, dst / "baselines", dirs_exist_ok=True)
    
    # 备份 site-packages 引用
    sp = Path("C:/Users/P15/.local/share/uv/tools/hermes-agent/lib/python3.12/site-packages")
    for path in ["run_agent.py", "agent/agent_init.py", "hermes_cli/cli_agent_setup_mixin.py",
                  "hermes_cli/cli_commands_mixin.py"]:
        fp = sp / path
        if fp.exists():
            target = dst / "site-packages" / path
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(fp, target)
    
    PRE_BACKUP_DIR = dst
    return dst

# ─── 回归测试 ───
def run_regression():
    code, out, err = run_cmd("python C:/Users/P15/AppData/Local/hermes/scripts/regression_test.py", timeout=60)
    passed = "全部通过" in out
    # 提取分数
    score_line = [l for l in out.split("\n") if "全部通过" in l]
    score = score_line[0].strip() if score_line else "未知"
    return passed, score, out[-500:]

# ─── 升级前 ───
def pre_upgrade():
    print("=" * 50)
    print(f"  升级前检查 · {now()}")
    print("=" * 50)
    
    # 1. 版本基线
    bl = get_version_baseline()
    print(f"\nHermes: {bl['hermes']}")
    print(f"Python: {bl['python']}")
    print(f"核心文件: {len(bl['files'])} 个")
    
    # 2. 回归测试
    print("\n回归测试...")
    passed, score, _ = run_regression()
    bl["regression"] = {"passed": passed, "score": score}
    print(f"  {'✅' if passed else '❌'} {score}")
    
    # 3. 备份
    print("\n备份中...")
    dst = backup()
    bl["backup"] = str(dst)
    print(f"  ✅ 已备份到: {dst}")
    
    # 4. 保存版本文件
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    with open(VERSION_FILE, "w") as f:
        json.dump(bl, f, indent=2)
    print(f"  ✅ 版本基线已保存")
    
    print(f"\n{'='*50}")
    if passed:
        print("  状态正常 ✅  可以安全升级")
    else:
        print("  回归测试未通过 ⚠️  升级前请先修复")
    print(f"{'='*50}")
    return 0 if passed else 1

# ─── 升级后 ───
def post_upgrade():
    print("=" * 50)
    print(f"  升级后验证 · {now()}")
    print("=" * 50)
    
    if not VERSION_FILE.exists():
        print("\n❌ 未找到升级前基线，请先执行 --pre")
        return 1
    
    pre = json.loads(VERSION_FILE.read_text())
    
    # 1. 对比版本
    hermes_now = run_cmd("hermes --version 2>/dev/null || echo 'unknown'")[1]
    print(f"\nHermes 之前: {pre['hermes']}")
    print(f"Hermes 之后: {hermes_now}")
    if pre["hermes"] != hermes_now:
        print("  ⚠️ Hermes 版本已变化")
    else:
        print("  版本未变")
    
    # 2. 对比文件
    bl_now = get_version_baseline()
    changed = []
    for path, info in pre["files"].items():
        nf = bl_now["files"].get(path, {})
        old_h = info.get("sha256", "")
        new_h = nf.get("sha256", "")
        if old_h and new_h and old_h != new_h:
            changed.append(f"  ~ {path} (Hash变化)")
    
    if changed:
        print(f"\n⚠️ {len(changed)} 个文件被修改:")
        for c in changed: print(c)
    else:
        print("\n✅ 核心文件无变化")
    
    # 3. 回归测试
    print("\n回归测试...")
    passed, score, details = run_regression()
    pre_passed = pre.get("regression", {}).get("passed", False)
    print(f"  升级前: {'✅' if pre_passed else '❌'}")
    print(f"  升级后: {'✅' if passed else '❌'} {score}")
    
    if not passed and pre_passed:
        # 回归挂了！自动回滚
        print("\n⚠️ 回归测试失败，自动回滚中...")
        backup_dir = Path(pre["backup"])
        if backup_dir.exists():
            # 恢复文件
            restored = 0
            for f in CORE:
                rel = f.relative_to(Path.home())
                src = backup_dir / rel
                if src.exists():
                    shutil.copy2(src, f)
                    restored += 1
            print(f"  ✅ 已恢复 {restored} 个文件")
            
            # 恢复基线
            bl_src = backup_dir / "baselines"
            if bl_src.exists():
                shutil.copytree(bl_src, PROFILE / "baselines", dirs_exist_ok=True)
                print("  ✅ 基线已恢复")
            
            # 重新跑回归确认
            passed2, score2, _ = run_regression()
            if passed2:
                print(f"  ✅ 回滚后回归测试通过: {score2}")
            else:
                print(f"  ❌ 回滚后仍然失败，需人工介入")
            return 1
        else:
            print(f"  ❌ 备份目录不存在: {backup_dir}")
            return 2
    
    print(f"\n{'='*50}")
    print(f"  升级后验证完成 ✅" if passed else "  升级后验证有异常 ⚠️")
    print(f"{'='*50}")
    return 0 if passed else 1

# ─── 快速巡检 ───
def quick_check():
    print(f"福运堂 · 快速巡检  {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("-" * 30)
    
    # 版本
    hermes_ver = run_cmd("hermes --version 2>/dev/null || echo 'unknown'")[1]
    print(f"Hermes: {hermes_ver[:40]}")
    
    # 回归
    passed, score, _ = run_regression()
    print(f"回归: {'✅' if passed else '❌'} {score}")
    
    # 核心文件
    missing = [str(f.name) for f in CORE if not f.exists()]
    print(f"核心文件: {len(CORE) - len(missing)}/{len(CORE)}")
    if missing: print(f"  缺失: {missing}")
    
    # 配置
    cfg_perm = oct(Path(PROFILE / "config.yaml").stat().st_mode)[-3:] if (PROFILE / "config.yaml").exists() else "?"
    print(f"config.yaml: {cfg_perm}")
    
    # 备份新鲜度
    backups = sorted(BACKUP_ROOT.glob("*"))
    if backups:
        latest = max(backups, key=os.path.getmtime)
        age = (datetime.now() - datetime.fromtimestamp(os.path.getmtime(latest))).days
        print(f"最近备份: {age}天前" if age < 30 else f"最近备份: {age}天前 ⚠️")
    
    print("-" * 30)
    return 0 if passed else 1

if __name__ == "__main__":
    if "--pre" in sys.argv: sys.exit(pre_upgrade())
    elif "--post" in sys.argv: sys.exit(post_upgrade())
    elif "--check" in sys.argv: sys.exit(quick_check())
    else:
        print("用法: python upgrade_safety.py --pre|--post|--check")
        sys.exit(1)
