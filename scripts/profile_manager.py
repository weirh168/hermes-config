#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Profile休眠管理器 - 实现profile的休眠/唤醒功能
"""

import os
import sys
import json
import subprocess
import time
from pathlib import Path
from datetime import datetime
import psutil

HERMES_HOME = Path.home() / "AppData" / "Local" / "hermes"
PROFILES_DIR = HERMES_HOME / "profiles"
STATE_FILE = HERMES_HOME / "profile_state.json"

def load_state():
    """加载profile状态"""
    if STATE_FILE.exists():
        with open(STATE_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {"profiles": {}, "last_wake": {}}

def save_state(state):
    """保存profile状态"""
    with open(STATE_FILE, 'w', encoding='utf-8') as f:
        json.dump(state, f, ensure_ascii=False, indent=2)

def get_profile_status(profile_name):
    """检查profile的运行状态"""
    for p in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            cmdline = ' '.join(p.info['cmdline'] or [])
            if profile_name in cmdline and ('python.exe' in cmdline or 'hermes' in cmdline.lower()):
                return {
                    'running': True,
                    'pid': p.info['pid'],
                    'mem_mb': p.memory_info().rss / 1024 / 1024,
                    'since': datetime.fromtimestamp(p.create_time()).strftime('%Y-%m-%d %H:%M')
                }
        except:
            pass
    return {'running': False, 'pid': None, 'mem_mb': 0, 'since': None}

def sleep_profile(profile_name, force=False):
    """休眠指定profile"""
    if force:
        # 强制终止进程
        for p in psutil.process_iter(['pid', 'name', 'cmdline']):
            try:
                cmdline = ' '.join(p.info['cmdline'] or [])
                if profile_name in cmdline and 'hermes' in cmdline.lower():
                    proc = psutil.Process(p.info['pid'])
                    proc.terminate()
                    proc.wait(timeout=5)
                    print(f"  已终止 {profile_name} (PID {p.info['pid']})")
            except:
                pass
        return True
    
    # 通过hermes命令休眠
    result = subprocess.run(
        ['hermes', '-p', profile_name, 'sleep'],
        capture_output=True,
        text=True,
        timeout=10
    )
    return result.returncode == 0

def wake_profile(profile_name):
    """唤醒指定profile"""
    # 检查是否已在运行
    status = get_profile_status(profile_name)
    if status['running']:
        print(f"  {profile_name} 已在运行 (PID {status['pid']}, {status['mem_mb']:.0f}MB)")
        return True
    
    # 启动profile
    print(f"  启动 {profile_name}...")
    result = subprocess.run(
        ['hermes', '-p', profile_name, 'gateway', 'start'],
        capture_output=True,
        text=True,
        timeout=30
    )
    
    if result.returncode == 0:
        print(f"  {profile_name} 已启动")
        return True
    else:
        print(f"  {profile_name} 启动失败: {result.stderr}")
        return False

def auto_sleep_idle_profiles(threshold_hours=2):
    """自动休眠空闲profile"""
    state = load_state()
    now = time.time()
    
    for profile_dir in PROFILES_DIR.iterdir():
        if not profile_dir.is_dir():
            continue
        
        profile_name = profile_dir.name
        status = get_profile_status(profile_name)
        
        if status['running']:
            # 检查最后活动时间
            last_active = state.get('last_wake', {}).get(profile_name, 0)
            idle_seconds = now - last_active
            idle_hours = idle_seconds / 3600
            
            if idle_hours > threshold_hours:
                print(f"  {profile_name} 空闲 {idle_hours:.1f}小时，休眠中...")
                sleep_profile(profile_name)
                state['last_wake'][profile_name] = 0

def list_profiles():
    """列出所有profile及其状态"""
    print("\nProfile状态:")
    print("=" * 60)
    print(f"{'Profile':<20} {'状态':<10} {'内存':<10} {'运行时间':<20}")
    print("-" * 60)
    
    for profile_dir in sorted(PROFILES_DIR.iterdir()):
        if not profile_dir.is_dir():
            continue
        
        profile_name = profile_dir.name
        status = get_profile_status(profile_name)
        
        if status['running']:
            status_str = "运行中"
            mem_str = f"{status['mem_mb']:.0f}MB"
            since_str = status['since'] or '未知'
        else:
            status_str = "休眠"
            mem_str = "-"
            since_str = "-"
        
        print(f"{profile_name:<20} {status_str:<10} {mem_str:<10} {since_str:<20}")
    
    print("=" * 60)

def main():
    import argparse
    parser = argparse.ArgumentParser(description='Profile休眠管理器')
    parser.add_argument('action', choices=['list', 'sleep', 'wake', 'auto-sleep'], help='操作')
    parser.add_argument('profile', nargs='?', help='Profile名称')
    parser.add_argument('--force', action='store_true', help='强制终止')
    
    args = parser.parse_args()
    
    if args.action == 'list':
        list_profiles()
    elif args.action == 'sleep':
        if not args.profile:
            print("请指定profile名称")
            sys.exit(1)
        print(f"休眠 {args.profile}...")
        sleep_profile(args.profile, force=args.force)
    elif args.action == 'wake':
        if not args.profile:
            print("请指定profile名称")
            sys.exit(1)
        wake_profile(args.profile)
    elif args.action == 'auto-sleep':
        print("检查空闲profile...")
        auto_sleep_idle_profiles()

if __name__ == "__main__":
    main()
