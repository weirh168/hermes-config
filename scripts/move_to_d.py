#!/usr/bin/env python3
"""Move large folders from C to D drive"""
import os
import shutil
from pathlib import Path
import psutil

# Current state
c = psutil.disk_usage('C:')
print(f"Before: C: {c.free/1024**3:.2f} GB free")

# Move large non-essential folders
moves = [
    # (source, destination)
    ('C:/Users/P15/AppData/Local/hermes/hermes-agent', 'D:/hermes-agent'),
    ('C:/Users/P15/AppData/Local/hermes/cache', 'D:/hermes-cache'),
]

total_moved = 0
for src, dst in moves:
    src_path = Path(src)
    dst_path = Path(dst)
    if src_path.exists():
        try:
            size = sum(f.stat().st_size for f in src_path.rglob('*') if f.is_file())
            print(f"Moving {src} ({size/1024**3:.2f} GB) -> {dst}")
            if dst_path.exists():
                shutil.rmtree(dst_path)
            shutil.move(str(src_path), str(dst_path))
            total_moved += size
            print(f"  Done: {size/1024**3:.2f} GB moved")
        except Exception as e:
            print(f"  Error: {e}")

# Check result
c2 = psutil.disk_usage('C:')
print(f"\nAfter: C: {c2.free/1024**3:.2f} GB free")
print(f"Freed: {total_moved/1024**3:.2f} GB")