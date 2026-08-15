#!/usr/bin/env python3
"""清理缓存目录中超过3天的旧文件"""
import os, time

cache_dir = 'E:/课程/命理知识库/00_采集缓存/'
now = time.time()
deleted = 0
retained = 0

print('=== 缓存文件状态 ===')
for f in sorted(os.listdir(cache_dir)):
    fp = os.path.join(cache_dir, f)
    if os.path.isfile(fp) and f.endswith('.json'):
        age_days = (now - os.path.getmtime(fp)) / 86400
        if age_days > 3:
            os.remove(fp)
            print(f'  [已清理] {f} (已存{age_days:.1f}天)')
            deleted += 1
        else:
            print(f'  [保留]   {f} (已存{age_days:.1f}天)')
            retained += 1

print(f'\n清理完成：删除 {deleted} 个过期文件，保留 {retained} 个有效文件')

print('\n=== 今日新增缓存文件（2026-07-22）===')
for f in sorted(os.listdir(cache_dir)):
    fp = os.path.join(cache_dir, f)
    if os.path.isfile(fp) and '20260722' in f:
        print(f'  ✓ {f}')
