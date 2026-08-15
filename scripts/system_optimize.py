#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
系统优化脚本 - 清理数据库、优化FTS索引、启用自动清理
"""

import os
import sqlite3
import yaml
from datetime import datetime, timedelta
from pathlib import Path

# 配置路径
HERMES_HOME = Path.home() / "AppData" / "Local" / "hermes"
CONFIG_PATH = HERMES_HOME / "config.yaml"

def check_db_health():
    """检查数据库健康状态"""
    print("=" * 60)
    print("📊 数据库健康检查")
    print("=" * 60)
    
    # 主数据库
    main_db = HERMES_HOME / "state.db"
    if main_db.exists():
        size = main_db.stat().st_size / 1024 / 1024
        print(f"\n主数据库: {size:.1f} MB")
    
    # 检查各profile数据库
    profiles_dir = HERMES_HOME / "profiles"
    for profile in profiles_dir.iterdir():
        db_path = profile / "state.db"
        if db_path.exists():
            size = db_path.stat().st_size / 1024 / 1024
            print(f"{profile.name}/state.db: {size:.1f} MB")
            
            # 检查消息数量
            try:
                conn = sqlite3.connect(db_path)
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM messages")
                count = cursor.fetchone()[0]
                print(f"  消息数: {count:,}")
                
                # 检查FTS索引
                cursor.execute("SELECT COUNT(*) FROM messages_fts")
                fts_count = cursor.fetchone()[0]
                cursor.execute("SELECT COUNT(*) FROM messages_fts_trigram")
                tri_count = cursor.fetchone()[0]
                print(f"  FTS索引: {fts_count:,} (标准) + {tri_count:,} (三igram)")
                
                conn.close()
            except Exception as e:
                print(f"  查询失败: {e}")
    
    print()

def prune_old_messages(days=90):
    """清理旧消息"""
    print("=" * 60)
    print(f"🧹 清理 {days} 天前的消息")
    print("=" * 60)
    
    profiles_dir = HERMES_HOME / "profiles"
    total_deleted = 0
    
    cutoff_date = datetime.now().timestamp() - (days * 86400)
    
    for profile in profiles_dir.iterdir():
        db_path = profile / "state.db"
        if not db_path.exists():
            continue
        
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # 删除旧消息
            cursor.execute("DELETE FROM messages WHERE timestamp < ?", (cutoff_date,))
            deleted = cursor.rowcount
            total_deleted += deleted
            
            # 删除孤立的session
            cursor.execute("DELETE FROM sessions WHERE id NOT IN (SELECT DISTINCT session_id FROM messages)")
            
            # 优化FTS索引
            cursor.execute("INSERT INTO messages_fts(messages_fts) VALUES('optimize')")
            cursor.execute("INSERT INTO messages_fts_trigram(messages_fts_trigram) VALUES('optimize')")
            
            conn.commit()
            conn.close()
            
            if deleted > 0:
                print(f"  {profile.name}: 删除 {deleted:,} 条消息")
                
        except Exception as e:
            print(f"  {profile.name}: 错误 - {e}")
    
    print(f"\n总计删除: {total_deleted:,} 条消息")
    print()
    return total_deleted

def optimize_database():
    """优化数据库"""
    print("=" * 60)
    print("⚡ 数据库优化")
    print("=" * 60)
    
    databases = [
        HERMES_HOME / "state.db",
        HERMES_HOME / "profiles" / "mingli" / "state.db",
        HERMES_HOME / "profiles" / "fengshui" / "state.db",
        HERMES_HOME / "profiles" / "marketing" / "state.db",
        HERMES_HOME / "profiles" / "weixin-bazi" / "state.db",
    ]
    
    for db_path in databases:
        if not db_path.exists():
            continue
        
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # 重建索引
            cursor.execute("REINDEX")
            
            # Vacuum（会重写整个数据库）
            cursor.execute("VACUUM")
            
            conn.close()
            
            new_size = db_path.stat().st_size / 1024 / 1024
            print(f"  {db_path.parent.name}: {new_size:.1f} MB")
            
        except Exception as e:
            print(f"  {db_path.name}: 错误 - {e}")
    
    print()

def update_config():
    """更新配置启用自动清理"""
    print("=" * 60)
    print("⚙️ 更新配置")
    print("=" * 60)
    
    if not CONFIG_PATH.exists():
        print("配置文件不存在")
        return
    
    with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    
    # 更新会话管理配置
    if 'sessions' not in config:
        config['sessions'] = {}
    
    config['sessions']['auto_prune'] = True
    config['sessions']['retention_days'] = 90
    config['sessions']['auto_archive'] = True
    config['sessions']['auto_archive_days'] = 3
    config['sessions']['vacuum_after_prune'] = True
    
    with open(CONFIG_PATH, 'w', encoding='utf-8') as f:
        yaml.dump(config, f, allow_unicode=True, default_flow_style=False)
    
    print("✅ 已启用自动清理")
    print("   - auto_prune: true")
    print("   - retention_days: 90")
    print("   - vacuum_after_prune: true")
    print()

def main():
    """主函数"""
    print("\n" + "=" * 60)
    print("🔧 Hermes 系统优化脚本")
    print("=" * 60 + "\n")
    
    # 1. 检查当前状态
    check_db_health()
    
    # 2. 清理旧消息
    prune_old_messages(days=90)
    
    # 3. 优化数据库
    optimize_database()
    
    # 4. 更新配置
    update_config()
    
    print("=" * 60)
    print("✅ 优化完成！")
    print("=" * 60)

if __name__ == "__main__":
    main()
