#!/usr/bin/env python3
"""C盘空间分析"""
import os
import psutil
from pathlib import Path

def get_dir_size(path):
    """Get directory size in GB"""
    total = 0
    try:
        for dirpath, dirnames, filenames in os.walk(path):
            for f in filenames:
                fp = os.path.join(dirpath, f)
                try:
                    total += os.path.getsize(fp)
                except:
                    pass
    except:
        pass
    return total / (1024**3)

# Key directories
dirs = [
    ('C:/Users/P15/AppData/Local/Temp', 'Temp缓存'),
    ('C:/Users/P15/AppData/Local/hermes', 'Hermes配置'),
    ('C:/Users/P15/Desktop', '桌面'),
    ('C:/Users/P15/Documents', '文档'),
    ('C:/Users/P15/Downloads', '下载'),
    ('C:/Users/P15/AppData/Local/Google', 'Chrome缓存'),
]

print("=" * 60)
print("C盘空间分析")
print("=" * 60)

for path, name in dirs:
    if os.path.exists(path):
        size = get_dir_size(path)
        print(f"{name:20s}: {size:.2f} GB")
    else:
        print(f"{name:20s}: N/A")

# Total C: drive
c = psutil.disk_usage('C:')
print("=" * 60)
print(f"C盘总容量: {c.total/1024**3:.2f} GB")
print(f"已使用: {c.used/1024**3:.2f} GB ({c.percent}%)")
print(f"空闲: {c.free/1024**3:.2f} GB")
print("=" * 60)

# Check for potential cleanup
print("\n可清理项目:")
print("1. Temp缓存 (~1.6 GB)")
print("2. Chrome缓存 (~1.1 GB)")
print("3. 下载文件夹（按需清理）")
print("4. 系统更新缓存 (Windows/SoftwareDistribution)")
