#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
内存清理脚本 - 清理Hermes无用进程和缓存
"""

import psutil
import subprocess
import time
from pathlib import Path

def get_hermes_processes():
    """获取Hermes相关进程"""
    hermes_procs = []
    for p in psutil.process_iter(['pid', 'name', 'memory_info', 'cmdline', 'create_time']):
        try:
            cmdline = ' '.join(p.info['cmdline'] or [])
            if 'hermes' in cmdline.lower() or 'gateway' in cmdline.lower():
                mem = p.info['memory_info']
                hermes_procs.append({
                    'pid': p.info['pid'],
                    'name': p.info['name'],
                    'mem_mb': mem.rss / 1024 / 1024,
                    'cmd': cmdline[:100],
                    'created': p.info['create_time']
                })
        except:
            pass
    return hermes_procs

def get_python_tasks():
    """获取长时间运行的Python任务"""
    tasks = []
    for p in psutil.process_iter(['pid', 'name', 'memory_info', 'cmdline', 'create_time']):
        try:
            if p.info['name'] == 'python.exe':
                cmdline = ' '.join(p.info['cmdline'] or [])
                mem = p.info['memory_info']
                # 过滤掉小进程
                if mem.rss > 50 * 1024 * 1024:  # > 50MB
                    tasks.append({
                        'pid': p.info['pid'],
                        'mem_mb': mem.rss / 1024 / 1024,
                        'cmd': cmdline[:100],
                        'running_seconds': time.time() - p.info['create_time']
                    })
        except:
            pass
    return sorted(tasks, key=lambda x: x['mem_mb'], reverse=True)

def clean_temp_files():
    """清理临时文件"""
    cache_dirs = [
        Path.home() / 'AppData/Local/hermes/cache',
        Path.home() / 'AppData/Local/hermes/logs',
    ]
    
    cleaned = 0
    for cache_dir in cache_dirs:
        if cache_dir.exists():
            for f in cache_dir.rglob('*'):
                if f.is_file() and f.stat().st_mtime < time.time() - 86400 * 7:  # 7天前
                    try:
                        f.unlink()
                        cleaned += f.stat().st_size
                    except:
                        pass
    
    return cleaned / 1024 / 1024

def restart_large_process(pid, reason):
    """重启大内存进程"""
    try:
        p = psutil.Process(pid)
        print(f'  终止进程 {pid}: {reason}')
        p.terminate()
        p.wait(timeout=5)
        return True
    except Exception as e:
        print(f'  终止失败 {pid}: {e}')
        return False

def main():
    print("=" * 60)
    print("内存清理脚本")
    print("=" * 60)
    
    # 1. 显示当前状态
    mem = psutil.virtual_memory()
    print(f"\n当前内存状态:")
    print(f"  已用: {mem.used / 1024**3:.1f} GB ({mem.percent}%)")
    print(f"  可用: {mem.available / 1024**3:.1f} GB")
    
    # 2. 分析Hermes进程
    print(f"\n分析Hermes进程...")
    hermes_procs = get_hermes_processes()
    hermes_total = sum(p['mem_mb'] for p in hermes_procs)
    print(f"  Hermes进程数: {len(hermes_procs)}")
    print(f"  Hermes总内存: {hermes_total:.1f} MB")
    
    # 3. 分析大内存Python任务
    print(f"\n分析大内存Python任务...")
    tasks = get_python_tasks()
    for t in tasks[:10]:
        hours = t['running_seconds'] / 3600
        print(f"  PID {t['pid']}: {t['mem_mb']:.1f} MB, 运行 {hours:.1f}h")
        print(f"    {t['cmd']}")
    
    # 4. 清理临时文件
    print(f"\n清理临时文件...")
    cleaned = clean_temp_files()
    print(f"  清理: {cleaned:.1f} MB")
    
    # 5. 建议
    print(f"\n建议操作:")
    if hermes_total > 1000:
        print(f"  ⚠️ Hermes占用 {hermes_total:.0f} MB，建议重启gateway")
    if tasks and tasks[0]['mem_mb'] > 300:
        print(f"  ⚠️ 大任务PID {tasks[0]['pid']} 占用 {tasks[0]['mem_mb']:.0f} MB")
    
    # 6. 检查vmmem
    vmmem = None
    for p in psutil.process_iter(['pid', 'name', 'memory_info']):
        if p.info['name'] == 'vmmem.exe':
            vmmem = p.info['memory_info'].rss / 1024 / 1024
            break
    if vmmem:
        print(f"\n  ⚠️ WSL内存 (vmmem): {vmmem:.0f} MB")
        print(f"     建议: wsl --shutdown 然后重新启动WSL")
    
    print("\n" + "=" * 60)

if __name__ == "__main__":
    main()
