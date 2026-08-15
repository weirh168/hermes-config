"""
OmniRoute 自动恢复脚本
- 健康检查失败时自动重启OmniRoute
- 记录恢复日志
"""
import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
HEALTH_SCRIPT = SCRIPT_DIR / "omniroute_health_check.py"
LOG_PATH = Path.home() / '.hermes' / 'cache' / 'omniroute_recovery.log'

OMNIROUTE_DIR = "D:/Tools/OmniRoute"

def log(msg):
    """记录恢复日志"""
    with open(LOG_PATH, 'a', encoding='utf-8') as f:
        f.write(f"[{datetime.now().isoformat()}] {msg}\n")
    print(msg)

def check_health():
    """运行健康检查，返回是否正常"""
    result = subprocess.run(
        [sys.executable, str(HEALTH_SCRIPT)],
        capture_output=True, text=True, timeout=60
    )
    return result.returncode == 0

def restart_omniroute():
    """重启OmniRoute"""
    log("正在重启 OmniRoute...")
    # 杀掉现有node进程（OmniRoute相关）
    try:
        subprocess.run(['taskkill', '/F', '/IM', 'node.exe'], capture_output=True, timeout=10)
        log("已终止旧node进程")
    except Exception as e:
        log(f"终止进程失败: {e}")

    time.sleep(2)

    # 后台启动
    logfile = open('/tmp/omniroute_restart.log', 'w', encoding='utf-8')
    proc = subprocess.Popen(
        ['npm', 'run', 'dev'],
        cwd=OMNIROUTE_DIR,
        stdout=logfile,
        stderr=subprocess.STDOUT,
        creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
    )
    log(f"OmniRoute 启动中 (PID: {proc.pid})")
    return proc

def main():
    log("=== 自动恢复检查开始 ===")
    healthy = check_health()
    if healthy:
        log("✅ OmniRoute 正常，无需恢复")
        return 0

    log("❌ OmniRoute 异常，触发恢复流程")

    # 重启1次
    restart_omniroute()
    time.sleep(10)

    # 验证
    if check_health():
        log("✅ OmniRoute 恢复成功")
        return 0
    else:
        log("⚠️ 重启后仍未恢复，等待下次检查")
        return 1

if __name__ == '__main__':
    sys.exit(main())
