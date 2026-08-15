#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据库优化脚本 - 删除重复FTS索引 + 限制消息数量
"""

import sqlite3
from pathlib import Path
from datetime import datetime

HERMES_HOME = Path.home() / "AppData" / "Local" / "hermes"

def optimize_mingli():
    """优化mingli数据库"""
    db_path = HERMES_HOME / "profiles" / "mingli" / "state.db"
    if not db_path.exists():
        print("mingli数据库不存在")
        return
    
    print("优化mingli数据库...")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # 1. 删除旧的三igram FTS索引（只保留标准FTS）
    print("  删除重复的三igram FTS索引...")
    try:
        cursor.execute("DROP TABLE IF EXISTS messages_fts_trigram")
        cursor.execute("DROP TABLE IF EXISTS messages_fts_trigram_data")
        cursor.execute("DROP TABLE IF EXISTS messages_fts_trigram_idx")
        cursor.execute("DROP TABLE IF EXISTS messages_fts_trigram_content")
        cursor.execute("DROP TABLE IF EXISTS messages_fts_trigram_docsize")
        cursor.execute("DROP TABLE IF EXISTS messages_fts_trigram_config")
        print("    已删除 messages_fts_trigram* 表")
    except Exception as e:
        print(f"    删除失败: {e}")
    
    # 2. 限制消息数量为最近10万条
    print("  限制消息数量...")
    try:
        cursor.execute("SELECT COUNT(*) FROM messages")
        total = cursor.fetchone()[0]
        
        if total > 100000:
            # 删除最早的消息，保留最新的10万条
            cursor.execute("""
                DELETE FROM messages 
                WHERE id IN (
                    SELECT id FROM messages 
                    ORDER BY timestamp ASC 
                    LIMIT ?
                )
            """, (total - 100000,))
            deleted = cursor.rowcount
            print(f"    删除 {deleted:,} 条旧消息")
            
            # 更新FTS索引
            cursor.execute("INSERT INTO messages_fts(messages_fts) VALUES('optimize')")
        
        # 清理孤立session
        cursor.execute("DELETE FROM sessions WHERE id NOT IN (SELECT DISTINCT session_id FROM messages)")
        
        conn.commit()
    except Exception as e:
        print(f"    清理失败: {e}")
        conn.rollback()
    
    conn.close()
    print("完成!")

def optimize_other_dbs():
    """优化其他数据库"""
    profiles = [
        ("fengshui", HERMES_HOME / "profiles" / "fengshui" / "state.db"),
        ("marketing", HERMES_HOME / "profiles" / "marketing" / "state.db"),
        ("weixin-bazi", HERMES_HOME / "profiles" / "weixin-bazi" / "state.db"),
    ]
    
    for name, db_path in profiles:
        if not db_path.exists():
            continue
        
        print(f"优化{name}数据库...")
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        try:
            # 删除三igram FTS
            cursor.execute("DROP TABLE IF EXISTS messages_fts_trigram")
            cursor.execute("DROP TABLE IF EXISTS messages_fts_trigram_data")
            cursor.execute("DROP TABLE IF EXISTS messages_fts_trigram_idx")
            cursor.execute("DROP TABLE IF EXISTS messages_fts_trigram_content")
            cursor.execute("DROP TABLE IF EXISTS messages_fts_trigram_docsize")
            cursor.execute("DROP TABLE IF EXISTS messages_fts_trigram_config")
            
            # 优化FTS
            cursor.execute("INSERT INTO messages_fts(messages_fts) VALUES('optimize')")
            
            conn.commit()
            print(f"  {name}优化完成")
        except Exception as e:
            print(f"  {name}优化失败: {e}")
            conn.rollback()
        finally:
            conn.close()

if __name__ == "__main__":
    print("=" * 50)
    print("数据库优化脚本")
    print("=" * 50)
    optimize_mingli()
    optimize_other_dbs()
    print("=" * 50)
