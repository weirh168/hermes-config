#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
快速清理脚本 - 只删除旧消息，不执行VACUUM
"""

import os
import sqlite3
from datetime import datetime
from pathlib import Path

HERMES_HOME = Path.home() / "AppData" / "Local" / "hermes"

def cleanup_old_messages(days=90):
    """清理旧消息"""
    cutoff_date = datetime.now().timestamp() - (days * 86400)
    
    profiles = [
        ("mingli", HERMES_HOME / "profiles" / "mingli" / "state.db"),
        ("fengshui", HERMES_HOME / "profiles" / "fengshui" / "state.db"),
        ("marketing", HERMES_HOME / "profiles" / "marketing" / "state.db"),
        ("weixin-bazi", HERMES_HOME / "profiles" / "weixin-bazi" / "state.db"),
    ]
    
    print("清理旧消息...")
    for name, db_path in profiles:
        if not db_path.exists():
            continue
        
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # 删除旧消息
            cursor.execute("DELETE FROM messages WHERE timestamp < ?", (cutoff_date,))
            deleted = cursor.rowcount
            
            # 删除孤立session
            cursor.execute("DELETE FROM sessions WHERE id NOT IN (SELECT DISTINCT session_id FROM messages)")
            
            # 更新FTS索引
            cursor.execute("INSERT INTO messages_fts(messages_fts) VALUES('merge')")
            
            conn.commit()
            conn.close()
            
            if deleted > 0:
                print(f"  {name}: 删除 {deleted:,} 条消息")
                
        except Exception as e:
            print(f"  {name}: 错误 - {e}")
    
    print("完成!")

if __name__ == "__main__":
    cleanup_old_messages(days=90)
