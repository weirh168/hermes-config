#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
激进清理脚本 - 限制每个数据库的消息数量
"""

import sqlite3
from pathlib import Path
import os

HERMES_HOME = Path.home() / "AppData" / "Local" / "hermes"

def aggressive_cleanup(profile_name, max_messages=50000):
    """激进清理：限制消息数量"""
    db_path = HERMES_HOME / "profiles" / profile_name / "state.db"
    if not db_path.exists():
        print(f"{profile_name}: 数据库不存在")
        return
    
    before_size = db_path.stat().st_size / 1024 / 1024
    print(f"\n清理 {profile_name} (限制 {max_messages:,} 条消息)...")
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # 获取当前消息数
        cursor.execute("SELECT COUNT(*) FROM messages")
        total = cursor.fetchone()[0]
        print(f"  当前消息: {total:,}")
        
        if total > max_messages:
            # 删除最早的消息，保留最新的
            delete_count = total - max_messages
            cursor.execute("""
                DELETE FROM messages 
                WHERE id IN (
                    SELECT id FROM messages 
                    ORDER BY timestamp ASC 
                    LIMIT ?
                )
            """, (delete_count,))
            
            deleted = cursor.rowcount
            print(f"  删除: {deleted:,} 条")
            
            # 清理孤立session
            cursor.execute("DELETE FROM sessions WHERE id NOT IN (SELECT DISTINCT session_id FROM messages)")
            sessions_deleted = cursor.rowcount
            if sessions_deleted > 0:
                print(f"  删除孤立session: {sessions_deleted} 个")
            
            # 优化FTS
            try:
                cursor.execute("INSERT INTO messages_fts(messages_fts) VALUES('optimize')")
            except:
                pass
            
            conn.commit()
            print(f"  提交成功")
        
        # 删除重复的三igram FTS表
        tables_to_drop = [
            'messages_fts_trigram',
            'messages_fts_trigram_data',
            'messages_fts_trigram_idx',
            'messages_fts_trigram_content',
            'messages_fts_trigram_docsize',
            'messages_fts_trigram_config',
        ]
        for table in tables_to_drop:
            try:
                cursor.execute(f"DROP TABLE IF EXISTS {table}")
            except:
                pass
        
        conn.commit()
        
    except Exception as e:
        print(f"  错误: {e}")
        conn.rollback()
    finally:
        conn.close()
    
    after_size = db_path.stat().st_size / 1024 / 1024
    print(f"  大小: {before_size:.1f} MB → {after_size:.1f} MB (节省 {before_size - after_size:.1f} MB)")

def main():
    print("=" * 60)
    print("激进数据库清理")
    print("=" * 60)
    
    # 清理各个profile
    profiles = [
        ("mingli", 50000),
        ("fengshui", 20000),
        ("marketing", 10000),
        ("weixin-bazi", 10000),
    ]
    
    for profile, max_msgs in profiles:
        aggressive_cleanup(profile, max_msgs)
    
    print("\n" + "=" * 60)
    print("清理完成!")
    print("=" * 60)

if __name__ == "__main__":
    main()
