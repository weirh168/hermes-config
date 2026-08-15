#!/usr/bin/env python3
"""福运堂 · 知识库变更监控 — 每3小时扫描，有新增才推送"""
import json, os
from datetime import datetime, timedelta
from pathlib import Path

KB = Path("E:/课程/命理知识库")
STATE = Path("C:/Users/P15/AppData/Local/hermes/profiles/mingli/cron/state")
STATE.mkdir(parents=True, exist_ok=True)
SNAPSHOT = STATE / "kb_snapshot.json"

def scan_kb():
    """扫描知识库，返回 {路径: 修改时间}"""
    files = {}
    if not KB.exists():
        return files
    for f in KB.rglob("*.md"):
        try:
            st = f.stat()
            files[str(f.relative_to(KB))] = st.st_mtime
        except:
            pass
    return files

def main():
    now_files = scan_kb()
    old_snapshot = {}
    if SNAPSHOT.exists():
        try:
            with open(SNAPSHOT) as f:
                old_snapshot = json.load(f)
        except:
            pass
    
    # 找新增或修改的文件
    new_files = []
    modified_files = []
    
    for path, mtime in now_files.items():
        if path not in old_snapshot:
            new_files.append(path)
        elif mtime != old_snapshot.get(path):
            modified_files.append(path)
    
    # 保存新快照
    with open(SNAPSHOT, "w") as f:
        json.dump(now_files, f, indent=2)
    
    if not new_files and not modified_files:
        return  # 静默
    
    lines = [f"📚 知识库变更  {datetime.now().strftime('%m-%d %H:%M')}"]
    if new_files:
        lines.append(f"\n新增 {len(new_files)} 篇:")
        for nf in new_files[:10]:
            lines.append(f"  + {nf}")
        if len(new_files) > 10:
            lines.append(f"  ...共{len(new_files)}篇")
    if modified_files:
        lines.append(f"\n更新 {len(modified_files)} 篇:")
        for mf in modified_files[:5]:
            lines.append(f"  ~ {mf}")
    
    print("\n".join(lines))

if __name__ == "__main__":
    main()
