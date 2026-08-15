#!/usr/bin/env python3
"""MemOS 看门狗 (Windows) — 检测 bridge 不在则自动拉起 (cron 每5分钟, OK时静默)"""
import os
import subprocess
import sys
import time
import urllib.request

PLUGIN = r"C:\Users\P15\AppData\Local\hermes\memos-plugin"
NODE = r"C:\Users\P15\AppData\Local\hermes\node\node.exe"
HEALTH_URL = "http://127.0.0.1:18800/api/v1/health"
LOG = os.path.join(PLUGIN, "logs", "watchdog.log")


def healthy() -> bool:
    try:
        with urllib.request.urlopen(HEALTH_URL, timeout=3) as r:
            return r.status == 200
    except Exception:
        return False


def log(msg: str) -> None:
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(f"[{time.strftime('%H:%M:%S')}] {msg}\n")
    except Exception:
        pass


def main() -> int:
    if healthy():
        return 0  # 正常: 静默退出

    log("MemOS down, starting...")

    # 保持 bridge stdin 打开的管道 (Windows 上守护化会自杀, 用 tail 撑住管道)
    flags = subprocess.CREATE_NO_WINDOW
    tail = subprocess.Popen(
        ["bash", "-c", "tail -f /dev/null"],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        creationflags=flags,
    )
    try:
        out = open(os.path.join(PLUGIN, "logs", "daemon-stdout.log"), "a", encoding="utf-8", errors="replace")
        subprocess.Popen(
            [NODE, os.path.join(PLUGIN, "dist", "bridge.cjs"), "--agent=hermes", f"--home={PLUGIN}"],
            stdin=tail.stdout,
            stdout=out,
            stderr=subprocess.STDOUT,
            cwd=PLUGIN,
            creationflags=flags,
        )
    except Exception as e:
        log(f"spawn error: {e}")
        return 1

    time.sleep(8)
    if healthy():
        log("OK MemOS started (port 18800)")
        return 0
    log("FAILED to start MemOS")
    print("⚠️ MemOS 启动失败 — 查看日志:", LOG)
    return 1


if __name__ == "__main__":
    sys.exit(main())
