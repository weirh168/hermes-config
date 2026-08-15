#!/usr/bin/env python3
"""
Event Bus v2 - 高性能事件总线（精简版）
"""
import json
import sqlite3
import time
import hashlib
from pathlib import Path
from typing import Optional, List, Dict, Callable

BASE_DIR = Path.home() / ".hermes"
DB_PATH = BASE_DIR / "shared_events" / "event_bus.db"

class EventBus:
    def __init__(self):
        self.db_path = DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()
    
    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute('''
            CREATE TABLE IF NOT EXISTS events (
                id TEXT PRIMARY KEY,
                type TEXT NOT NULL,
                sender TEXT NOT NULL,
                content TEXT NOT NULL,
                priority INTEGER DEFAULT 2,
                status TEXT DEFAULT 'pending',
                created_at REAL NOT NULL,
                retry_count INTEGER DEFAULT 0,
                max_retries INTEGER DEFAULT 3,
                error_message TEXT,
                handler_skill TEXT
            )
        ''')
        c.execute('CREATE INDEX IF NOT EXISTS idx_status ON events(status)')
        c.execute('CREATE INDEX IF NOT EXISTS idx_type ON events(type)')
        c.execute('CREATE INDEX IF NOT EXISTS idx_priority ON events(priority)')
        conn.commit()
        conn.close()
    
    def publish(self, event_type: str, sender: str, content: dict, priority: int = 2) -> str:
        event_id = hashlib.md5(f"{event_type}-{sender}-{json.dumps(content)}-{time.time()}".encode()).hexdigest()[:12]
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute('''
            INSERT OR REPLACE INTO events (id, type, sender, content, priority, status)
            VALUES (?, ?, ?, ?, ?, 'pending')
        ''', (event_id, event_type, sender, json.dumps(content), priority))
        conn.commit()
        conn.close()
        return event_id
    
    def consume(self, event_type: str = None, sender: str = None, limit: int = 10) -> List[dict]:
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        query = "SELECT * FROM events WHERE status = 'pending'"
        params = []
        if event_type:
            query += " AND type = ?"
            params.append(event_type)
        if sender:
            query += " AND sender != ?"
            params.append(sender)
        query += " ORDER BY priority DESC, created_at ASC LIMIT ?"
        params.append(limit)
        c.execute(query, params)
        rows = c.fetchall()
        conn.close()
        return [{"id": r[0], "type": r[1], "sender": r[2], "content": json.loads(r[3]), 
                 "priority": r[4], "created_at": r[6]} for r in rows]
    
    def mark_done(self, event_id: str):
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute("UPDATE events SET status = 'done', processed_at = ? WHERE id = ?", 
                  (time.time(), event_id))
        conn.commit()
        conn.close()
    
    def get_stats(self) -> dict:
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute("SELECT status, COUNT(*) FROM events GROUP BY status")
        stats = dict(c.fetchall())
        conn.close()
        return stats

def publish(event_type, sender, content, priority=2):
    return EventBus().publish(event_type, sender, content, priority)

def consume(event_type=None, limit=10):
    return EventBus().consume(event_type=event_type, limit=limit)