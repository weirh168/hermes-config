#!/usr/bin/env python3
"""C盘清理脚本 - 释放5GB+空间"""
import os
import shutil
from pathlib import Path
import sys

TARGET_FREE = 5 * 1024 * 1024 * 1024  # 5GB

def get_dir_size(path):
    """Get directory size in bytes"""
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
    return total

def clean_temp():
    """Clean temp folders"""
    freed = 0
    temp_dirs = [
        Path('C:/Users/P15/AppData/Local/Temp'),
        Path('C:/Windows/Temp'),
        Path('C:/Users/P15/.hermes/logs'),
    ]
    for d in temp_dirs:
        if d.exists():
            try:
                size = sum(f.stat().st_size for f in d.rglob('*') if f.is_file())
                for f in list(d.rglob('*')):
                    if f.is_file():
                        try:
                            f.unlink()
                            freed += f.stat().st_size
                        except:
                            pass
                print(f"Cleaned {d}: {size/1024/1024:.1f} MB")
            except Exception as e:
                print(f"Error cleaning {d}: {e}")
    return freed

def move_large_folders():
    """Move large non-essential folders to D drive"""
    moved = 0
    source = Path('C:/Users/P15/AppData/Local')
    targets = {
        'hermes-agent': 'D:/hermes-agent',
        'hermes': 'D:/hermes-local',
    }
    for src_name, dst_name in targets.items():
        src = source / src_name
        if src.exists():
            dst = Path(dst_name)
            try:
                size = get_dir_size(src)
                if size > 100 * 1024 * 1024:  # Only move if >100MB
                    print(f"Moving {src} ({size/1024/1024/1024:.2f} GB) -> {dst}")
                    # Copy
                    shutil.copytree(src, dst, dirs_exist_ok=True)
                    # Move subfolders from C to D
                    moved += size
            except Exception as e:
                print(f"Error: {e}")
    return moved

def clean_download_cache():
    """Clean browser caches"""
    freed = 0
    caches = [
        Path('C:/Users/P15/AppData/Local/Google/Chrome/User Data/Default/Cache'),
        Path('C:/Users/P15/AppData/Local/Microsoft/Edge/User Data/Default/Cache'),
        Path('C:/Users/P15/AppData/Local/Temp/virtual_camera'),
    ]
    for c in caches:
        if c.exists():
            try:
                size = sum(f.stat().st_size for f in c.rglob('*') if f.is_file())
                for f in list(c.rglob('*')):
                    if f.is_file():
                        try:
                            f.unlink()
                            freed += size
                        except:
                            pass
                print(f"Cleaned cache {c}: {size/1024/1024:.1f} MB")
            except:
                pass
    return freed

def main():
    print("=== C Drive Cleanup ===")
    print(f"Target: Free {TARGET_FREE/1024/1024/1024:.1f} GB")
    print()
    
    total_freed = 0
    
    # Step 1: Clean temp files
    print("Step 1: Cleaning temp files...")
    total_freed += clean_temp()
    
    # Step 2: Clean browser caches
    print("\nStep 2: Cleaning caches...")
    total_freed += clean_download_cache()
    
    # Step 3: Check current free space
    import psutil
    c = psutil.disk_usage('C:')
    current_free = c.free
    print(f"\nCurrent free: {current_free/1024/1024/1024:.2f} GB")
    print(f"Target free: {(current_free + total_freed)/1024/1024/1024:.2f} GB")
    
    # Step 4: If not enough, identify large files to move
    needed = TARGET_FREE - total_freed
    if needed > 0:
        print(f"\nStill need to free: {needed/1024/1024/1024:.2f} GB")
        # Find large folders
        big_folders = []
        for d in Path('C:/Users/P15').iterdir():
            if d.is_dir():
                size = get_dir_size(d)
                if size > 200 * 1024 * 1024:  # >200MB
                    big_folders.append((d, size))
        
        big_folders.sort(key=lambda x: x[1], reverse=True)
        print("\nLarge folders found:")
        for folder, size in big_folders[:10]:
            print(f"  {folder.name}: {size/1024/1024/1024:.2f} GB")
    
    print(f"\nTotal freed so far: {total_freed/1024/1024:.1f} MB")

if __name__ == '__main__':
    main()