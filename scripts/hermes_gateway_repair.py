#!/usr/bin/env python3
"""Hermes 网关启动备份与修复工具

用法:
  python hermes_gateway_repair.py backup    # 创建备份
  python hermes_gateway_repair.py restore   # 从备份恢复
  python hermes_gateway_repair.py status    # 查看状态
  python hermes_gateway_repair.py repair    # 自动修复

不依赖第三方库，纯标准库。
"""

import os
import sys
import json
import shutil
import subprocess
import datetime
import time

HERMES_HOME = os.path.join(os.environ.get("USERPROFILE", ""), "AppData", "Local", "hermes")
BACKUP_DIR = os.path.join(HERMES_HOME, "gateway_backup")
STATE_FILE = os.path.join(BACKUP_DIR, "state.json")
REPAIR_LOG = os.path.join(HERMES_HOME, "logs", "gateway_repair.log")

PROFILES = ["default", "weixin-bazi"]
BACKUP_KEYS = ["config.yaml", "gateway_state.json", "channel_directory.json",
               "auth.json", ".env", "cron/jobs.json"]


def log(msg):
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line)
    try:
        os.makedirs(os.path.dirname(REPAIR_LOG), exist_ok=True)
        with open(REPAIR_LOG, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def ensure_dirs():
    os.makedirs(BACKUP_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(REPAIR_LOG), exist_ok=True)


def get_gateway_pid(profile):
    pid_file = os.path.join(HERMES_HOME, "profiles", profile, "gateway.pid")
    try:
        with open(pid_file, encoding="utf-8") as f:
            return int(f.read().strip())
    except Exception:
        return None


def is_gateway_running(profile):
    """检查网关是否运行：优先读取 gateway_state.json"""
    # 尝试多个可能的位置
    candidates = [
        os.path.join(HERMES_HOME, "gateway_state.json"),
        os.path.join(HERMES_HOME, "profiles", profile, "gateway_state.json"),
    ]
    for state_file in candidates:
        try:
            with open(state_file, encoding="utf-8") as f:
                state = json.load(f)
            if state.get("gateway_state") == "running":
                return True
        except Exception:
            continue
    return False


def copy_file_safe(src, dst):
    """安全复制单个文件，跳过临时文件"""
    if not os.path.exists(src):
        return False
    try:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if os.path.isfile(src):
            shutil.copy2(src, dst)
            return True
    except Exception as e:
        log(f"  跳过: {src} -> {e}")
    return False


def backup_profile(profile):
    src = os.path.join(HERMES_HOME, "profiles", profile)
    dst = os.path.join(BACKUP_DIR, profile)
    os.makedirs(dst, exist_ok=True)
    copied = 0
    for key in BACKUP_KEYS:
        src_file = os.path.join(src, key)
        dst_file = os.path.join(dst, key)
        if copy_file_safe(src_file, dst_file):
            copied += 1
    return copied


def restore_profile(profile):
    src = os.path.join(BACKUP_DIR, profile)
    dst = os.path.join(HERMES_HOME, "profiles", profile)
    if not os.path.exists(src):
        log(f"[{profile}] 备份不存在，跳过")
        return False
    ok = 0
    for key in BACKUP_KEYS:
        src_file = os.path.join(src, key)
        dst_file = os.path.join(dst, key)
        if os.path.exists(src_file):
            try:
                os.makedirs(os.path.dirname(dst_file), exist_ok=True)
                shutil.copy2(src_file, dst_file)
                ok += 1
            except Exception as e:
                log(f"  恢复失败: {key} -> {e}")
    log(f"[{profile}] 已恢复 {ok} 个文件")
    return ok > 0


def start_gateway(profile):
    venv_python = os.path.join(HERMES_HOME, "hermes-agent", "venv", "Scripts", "python.exe")
    if not os.path.exists(venv_python):
        log(f"[{profile}] venv python 不存在: {venv_python}")
        return False
    cmd = [venv_python, "-m", "hermes_cli.main", "gateway", "run"]
    env = os.environ.copy()
    env["HERMES_PROFILE"] = profile
    try:
        subprocess.Popen(cmd, cwd=HERMES_HOME, env=env,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        log(f"[{profile}] 启动命令已发送，等待10秒...")
        time.sleep(10)
        if is_gateway_running(profile):
            log(f"[{profile}] 网关运行中 (PID: {get_gateway_pid(profile)})")
            return True
        else:
            log(f"[{profile}] 启动后未检测到进程，可能需要手动检查")
            return False
    except Exception as e:
        log(f"[{profile}] 启动失败: {e}")
        return False


def cmd_backup():
    ensure_dirs()
    log("=" * 50)
    log("开始备份")
    state = {"backup_time": datetime.datetime.now().isoformat(), "profiles": {}}
    for p in PROFILES:
        n = backup_profile(p)
        if n > 0:
            state["profiles"][p] = {"status": "backed_up", "files": n}
            log(f"[{p}] 已备份 {n} 个文件")
        else:
            state["profiles"][p] = {"status": "no_files"}
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    log("备份完成")


def cmd_restore():
    ensure_dirs()
    log("=" * 50)
    log("开始恢复")
    with open(STATE_FILE, "r", encoding="utf-8") as f:
        state = json.load(f)
    ok = True
    for p in PROFILES:
        if restore_profile(p):
            start_gateway(p)
        else:
            ok = False
    log("恢复完成" if ok else "部分恢复失败")


def cmd_status():
    ensure_dirs()
    log("=" * 50)
    log("系统状态")
    for p in PROFILES:
        running = is_gateway_running(p)
        pid = get_gateway_pid(p)
        status = f"运行中 (PID: {pid})" if running else "未运行"
        log(f"  {p}: {status}")
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            state = json.load(f)
        log(f"  最后备份: {state.get('backup_time', '未知')}")
        for p in PROFILES:
            ps = state.get("profiles", {}).get(p, {}).get("status", "?")
            files = state.get("profiles", {}).get(p, {}).get("files", "?")
            log(f"  备份[{p}]: {ps} ({files} 文件)")
    else:
        log("  无备份记录")


def cmd_repair():
    ensure_dirs()
    log("=" * 50)
    log("自动修复")
    needs_backup = True
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            state = json.load(f)
        last = state.get("backup_time", "")
        if last:
            try:
                dt = datetime.datetime.fromisoformat(last.replace("Z", "+00:00"))
                age_hours = (datetime.datetime.now() - dt).total_seconds() / 3600
                if age_hours < 24:
                    needs_backup = False
                    log(f"  备份较新({age_hours:.1f}小时前)，跳过备份")
            except Exception:
                pass
    if needs_backup:
        cmd_backup()
    for p in PROFILES:
        restore_profile(p)
        start_gateway(p)
    log("修复完成")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python hermes_gateway_repair.py [backup|restore|status|repair]")
        sys.exit(1)
    cmd = sys.argv[1]
    {"backup": cmd_backup, "restore": cmd_restore,
     "status": cmd_status, "repair": cmd_repair}.get(cmd, lambda: print(f"未知命令: {cmd}"))()
