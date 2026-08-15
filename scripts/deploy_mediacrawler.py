#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MediaCrawler 自动部署脚本
"""

import subprocess
import sys
from pathlib import Path

def run_command(cmd, cwd=None):
    """运行命令"""
    print(f"\n$ {cmd}")
    result = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True)
    print(result.stdout)
    if result.returncode != 0:
        print(f"错误: {result.stderr}")
    return result.returncode == 0

def main():
    print("="*70)
    print("🕷️  MediaCrawler 自动部署脚本")
    print("="*70)
    
    # 检查Git
    print("\n📦 检查Git...")
    if not run_command("git --version"):
        print("❌ Git未安装，请先安装Git")
        return
    
    # 克隆仓库
    print("\n📥 克隆MediaCrawler...")
    if not run_command("git clone https://github.com/NanmiCoder/MediaCrawler.git"):
        print("❌ 克隆失败")
        return
    
    # 检查uv
    print("\n📦 检查uv...")
    if not run_command("uv --version"):
        print("⚠️ uv未安装，尝试使用pip...")
    
    # 进入目录
    print("\n⚙️  安装依赖...")
    if not run_command("uv sync", cwd="MediaCrawler"):
        print("⚠️ uv安装失败，尝试pip...")
        run_command("pip install -r requirements.txt", cwd="MediaCrawler")
    
    print("\n" + "="*70)
    print("✅ 部署完成！")
    print("="*70)
    print("\n📍 下一步：")
    print("1. 打开Chrome，输入 chrome://inspect/#remote-debugging")
    print("2. 勾选 'Allow remote debugging for this browser instance'")
    print("3. 运行：cd MediaCrawler && uv run main.py --platform xhs --lt qrcode --type search")
    print("4. 扫码登录后开始采集")
    print("="*70)

if __name__ == "__main__":
    main()
