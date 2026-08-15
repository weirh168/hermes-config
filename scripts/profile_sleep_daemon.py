#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Profile自动休眠守护进程
每5分钟检查一次，自动休眠空闲profile
"""

import time
import sys
from pathlib import Path

# 添加脚本路径
sys.path.insert(0, str(Path.home() / 'AppData/Local/hermes/scripts'))

from profile_manager import auto_sleep_idle_profiles, get_profile_status
import psutil

def main():
    print("Profile自动休眠守护进程启动...")
    print(f"检查间隔: 5分钟")
    print(f"休眠阈值: 2小时空闲")
    print("=" * 60)
    
    while True:
        try:
            # 检查内存压力
            mem = psutil.virtual_memory()
            if mem.percent > 80:
                print(f"[{time.strftime('%H:%M')}] 内存压力高 ({mem.percent}%)，执行休眠...")
                auto_sleep_idle_profiles(threshold_hours=1)
            else:
                print(f"[{time.strftime('%H:%M')}] 内存正常 ({mem.percent}%)，检查空闲profile...")
                auto_sleep_idle_profiles(threshold_hours=2)
            
            # 打印当前状态
            from pathlib import Path
            profiles_dir = Path.home() / 'AppData/Local/hermes/profiles'
            for profile in sorted(profiles_dir.iterdir()):
                if profile.is_dir():
                    status = get_profile_status(profile.name)
                    if status['running']:
                        print(f"  {profile.name}: 运行中 ({status['mem_mb']:.0f}MB)")
                    else:
                        print(f"  {profile.name}: 休眠")
            
        except Exception as e:
            print(f"错误: {e}")
        
        time.sleep(300)  # 5分钟

if __name__ == "__main__":
    main()
