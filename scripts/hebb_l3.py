#!/usr/bin/env python3
"""Hebb Mind L3 — 直接SQLite读写（绕过SDK异步问题）"""
import sqlite3, json, sys, os
from pathlib import Path

DB_PATH = Path.home() / ".hebb" / "hebb.db"

def get_db():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn

def add_memory(content, importance=0.7):
    conn = get_db()
    import uuid
    mem_id = str(uuid.uuid4())
    conn.execute("""
        INSERT INTO memories (id, partition_id, content, importance_score, source, created_at, updated_at)
        VALUES (?, 'default', ?, ?, 'conversation', datetime('now'), datetime('now'))
    """, (mem_id, content, importance))
    conn.commit()
    conn.close()
    return "ok"

def recall(query, limit=10):
    """全文搜索记忆"""
    conn = get_db()
    cur = conn.execute("""
        SELECT content, importance_score, created_at FROM memories
        WHERE content LIKE ?
        ORDER BY importance_score DESC, created_at DESC
        LIMIT ?
    """, (f"%{query}%", limit))
    results = [{"content": r[0], "score": r[1], "time": r[2]} for r in cur.fetchall()]
    conn.close()
    return results

def status():
    conn = get_db()
    cur = conn.execute("SELECT COUNT(*) FROM memories")
    count = cur.fetchone()[0]
    conn.close()
    return f"记忆总数: {count}"

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "add":
        r = add_memory(" ".join(sys.argv[2:]))
        print(f"✅ {r}")
    elif cmd == "recall":
        for r in recall(" ".join(sys.argv[2:]) if len(sys.argv) > 2 else "风水"):
            print(f"  [{r['score']:.1f}] {r['content'][:80]}")
    else:
        print(status())
