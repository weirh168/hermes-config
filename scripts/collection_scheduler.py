#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
定时采集调度器 - 分批次执行，每次只采一个平台
"""

import sys
import subprocess
import time
from pathlib import Path
from datetime import datetime

# 采集批次配置（每批间隔5分钟）
BATCH_CONFIG = [
    {"name": "🌅 浏览器案例采集(必应)", "script": "browser_collector.py", "time": "05:00"},
    {"name": "📚 古籍案例提取", "script": "classic_case_extractor.py", "time": "05:30"},
    {"name": "🔍 本地案例库扫描", "script": "case_collection_task.py", "time": "06:00"},
    {"name": "📱 小红书案例采集", "script": "mc_xhs.py", "time": "09:00"},
    {"name": "📺 B站案例采集", "script": "mc_bili.py", "time": "09:30"},
    {"name": "🎵 抖音案例采集", "script": "mc_dy.py", "time": "10:00"},
    {"name": "💬 贴吧案例采集", "script": "mc_tieba.py", "time": "10:30"},
]

def run_batch(batch):
    """运行单个采集批次"""
    # 尝试多个可能的路径
    paths = [
        Path(f"C:/Users/P15/AppData/Local/hermes/scripts/{batch['script']}"),
        Path(f"C:/Users/P15/.hermes/scripts/{batch['script']}"),
        Path(f"C:/Users/P15/AppData/Local/hermes/profiles/default/scripts/{batch['script']}"),
    ]
    
    script_path = None
    for p in paths:
        if p.exists():
            script_path = p
            break
    
    if not script_path:
        print(f"[ERROR] 脚本不存在: {batch['script']}")
        print(f"搜索路径:")
        for p in paths:
            print(f"  - {p} (exists={p.exists()})")
        return False
    
    print(f"\n[{datetime.now()}] 启动: {batch['name']}")
    print(f"执行脚本: {script_path}")
    
    try:
        result = subprocess.run(
            [sys.executable, str(script_path)],
            capture_output=True,
            text=True,
            timeout=600,  # 10分钟超时
            cwd=str(script_path.parent)
        )
        print(f"返回码: {result.returncode}")
        if result.stdout:
            print(f"输出: {result.stdout[:500]}")
        if result.stderr:
            print(f"错误: {result.stderr[:500]}")
        return result.returncode == 0
    except subprocess.TimeoutExpired:
        print(f"[ERROR] 执行超时: {batch['name']}")
        return False
    except Exception as e:
        print(f"[ERROR] 执行失败: {e}")
        return False

def main():
    """主函数"""
    print("=" * 60)
    print("🕒 定时采集调度器 - 分批次执行")
    print("=" * 60)
    print(f"开始时间: {datetime.now()}")
    print(f"批次数量: {len(BATCH_CONFIG)}")
    print("=" * 60)
    
    for i, batch in enumerate(BATCH_CONFIG, 1):
        print(f"\n{'='*20} 批次 {i}/{len(BATCH_CONFIG)}: {batch['time']} {batch['name']} {'='*20}")
        success = run_batch(batch)
        
        if success:
            print(f"✅ {batch['name']} 成功")
        else:
            print(f"⚠️ {batch['name']} 失败，继续下一批")
        
        # 批次间等待5分钟
        if i < len(BATCH_CONFIG):
            print("等待5分钟后执行下一批...")
            time.sleep(300)
    
    print("\n" + "=" * 60)
    print(f"✅ 所有采集批次执行完成")
    print(f"结束时间: {datetime.now()}")
    print("=" * 60)

if __name__ == "__main__":
    main()