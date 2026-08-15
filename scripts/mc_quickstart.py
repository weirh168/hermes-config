#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MediaCrawler 使用示例
"""

import subprocess
import sys
from pathlib import Path

# MediaCrawler路径
MC_PATH = Path("C:/Users/P15/AppData/Local/hermes/tools/MediaCrawler")

def run_cmd(cmd):
    """运行命令"""
    print(f"\n$ {cmd}")
    result = subprocess.run(cmd, shell=True, cwd=MC_PATH, capture_output=True, text=True)
    print(result.stdout[-500:] if len(result.stdout) > 500 else result.stdout)
    if result.stderr:
        print(f"STDERR: {result.stderr[-200:]}")
    return result.returncode

def main():
    print("="*70)
    print("🕷️  MediaCrawler 快速启动指南")
    print("="*70)
    
    print("\n【第一步】检查环境")
    run_cmd("python --version")
    run_cmd("uv --version")
    
    print("\n【第二步】安装依赖")
    run_cmd("uv sync")
    
    print("\n【第三步】启动WebUI（可选）")
    print("运行：uv run uvicorn api.main:app --port 8080 --reload")
    print("访问：http://localhost:8080")
    
    print("\n" + "="*70)
    print("📋 采集命令示例")
    print("="*70)
    
    examples = [
        ("小红书搜索", "uv run main.py --platform xhs --lt qrcode --type search --keywords 八字案例"),
        ("知乎搜索", "uv run main.py --platform zhihu --lt qrcode --type search --keywords 命理反馈"),
        ("贴吧搜索", "uv run main.py --platform tieba --lt qrcode --type search --keywords 八字"),
    ]
    
    for name, cmd in examples:
        print(f"\n{name}:")
        print(f"  {cmd}")
    
    print("\n" + "="*70)
    print("⚠️  重要提示")
    print("="*70)
    print("""
1. 首次运行需要登录（扫码或账号密码）
2. Chrome需开启远程调试：chrome://inspect/#remote-debugging
3. 登录态会过期，需定期重新登录
4. 仅供学习研究，禁止商用
    """)
    
    print("="*70)
    print("✅ 环境检查完成！")
    print("="*70)

if __name__ == "__main__":
    main()
