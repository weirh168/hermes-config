#!/usr/bin/env python3
"""memory-signal-extractor wrapper (Windows) — 运行提取器, 不锁定文件"""
import os
import subprocess
import sys

SCRIPT = r"C:\Users\P15\AppData\Local\hermes\scripts\memory-signal-extractor.py"


def main() -> int:
    args = sys.argv[1:]
    try:
        r = subprocess.run(
            [sys.executable, SCRIPT] + args,
            capture_output=True,
            text=True,
            timeout=120,
        )
    except subprocess.TimeoutExpired:
        print("memory-signal-extractor timed out (120s)", file=sys.stderr)
        return 1
    if r.stdout:
        print(r.stdout)
    if r.stderr:
        print(r.stderr, file=sys.stderr)
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
