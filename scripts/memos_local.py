#!/usr/bin/env python3
"""MemOS 记忆系统本地客户端 — 直接操作 SQLite 数据库

绕过 HTTP auth，直接在本地读写 MemOS 的 SQLite 记忆数据库。
用法：
  python3 memos_local.py search "关键词"      # 搜索记忆
  python3 memos_local.py add "标题" "内容"     # 添加记忆
  python3 memos_local.py list                  # 列出最近记忆
  python3 memos_local.py tags                  # 列出所有标签
"""

import sys, os, json, sqlite3, uuid, datetime, time

DB_PATH = os.path.join(os.environ.get("HERMES_HOME", os.path.expanduser("~/.hermes")), "memos-plugin", "data", "memos.db")

class MemosLocal:
    def __init__(self):
        self.conn = sqlite3.connect(DB_PATH)
        self.conn.row_factory = sqlite3.Row
        self._ensure_tables()

    def _ensure_tables(self):
        c = self.conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = {r[0] for r in c.fetchall()}
        if "memos" not in tables:
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS memos (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    content TEXT NOT NULL,
                    tags TEXT DEFAULT '[]',
                    source TEXT DEFAULT 'agent',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            self.conn.execute("CREATE INDEX IF NOT EXISTS idx_memos_created ON memos(created_at DESC)")
            self.conn.execute("CREATE INDEX IF NOT EXISTS idx_memos_tags ON memos(tags)")
            self.conn.commit()

    def add(self, title, content, tags=None):
        """添加一条记忆"""
        memos_id = str(uuid.uuid4())[:8]
        now = datetime.datetime.now(datetime.timezone.utc).isoformat()
        tags_json = json.dumps(tags or [], ensure_ascii=False)
        self.conn.execute(
            "INSERT INTO memos (id, title, content, tags, source, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (memos_id, title, content, tags_json, "agent", now, now)
        )
        self.conn.commit()
        return memos_id

    def search(self, query, limit=10):
        """FTS5 全文搜索"""
        try:
            c = self.conn.execute(
                "SELECT id, title, substr(content,1,200) as content_preview, tags, created_at FROM memos WHERE content LIKE ? OR title LIKE ? ORDER BY created_at DESC LIMIT ?",
                (f"%{query}%", f"%{query}%", limit)
            )
        except:
            c = self.conn.execute(
                "SELECT id, title, substr(content,1,200) as content_preview, tags, created_at FROM memos ORDER BY created_at DESC LIMIT ?",
                (limit,)
            )
        return [dict(r) for r in c.fetchall()]

    def list_recent(self, limit=20):
        """列出最近记忆"""
        c = self.conn.execute(
            "SELECT id, title, substr(content,1,100) as content_preview, tags, created_at FROM memos ORDER BY created_at DESC LIMIT ?",
            (limit,)
        )
        return [dict(r) for r in c.fetchall()]

    def get(self, memos_id):
        """获取单条记忆"""
        c = self.conn.execute("SELECT * FROM memos WHERE id = ?", (memos_id,))
        r = c.fetchone()
        if r:
            d = dict(r)
            try:
                d["tags"] = json.loads(d.get("tags", "[]"))
            except:
                d["tags"] = []
            return d
        return None

    def delete(self, memos_id):
        """删除记忆"""
        self.conn.execute("DELETE FROM memos WHERE id = ?", (memos_id,))
        self.conn.commit()

    def update(self, memos_id, title=None, content=None, tags=None):
        """更新记忆"""
        now = datetime.datetime.now(datetime.timezone.utc).isoformat()
        fields = []
        values = []
        if title is not None:
            fields.append("title = ?")
            values.append(title)
        if content is not None:
            fields.append("content = ?")
            values.append(content)
        if tags is not None:
            fields.append("tags = ?")
            values.append(json.dumps(tags, ensure_ascii=False))
        if fields:
            fields.append("updated_at = ?")
            values.append(now)
            values.append(memos_id)
            self.conn.execute(f"UPDATE memos SET {', '.join(fields)} WHERE id = ?", values)
            self.conn.commit()

    def count(self):
        c = self.conn.execute("SELECT COUNT(*) FROM memos")
        return c.fetchone()[0]

    def close(self):
        self.conn.close()


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    cmd = sys.argv[1]
    client = MemosLocal()
    try:
        if cmd == "search":
            if len(sys.argv) < 3:
                print("用法: memos_local.py search <关键词>")
                sys.exit(1)
            results = client.search(sys.argv[2])
            if not results:
                print("（无结果）")
            else:
                print(f"找到 {len(results)} 条:\n")
                for r in results:
                    print(f"[{r['id']}] 📌 {r['title']}")
                    print(f"     {r['content_preview']}")
                    print(f"     🏷️ {r['tags']}  📅 {r['created_at'][:19]}")
                    print()

        elif cmd == "add":
            if len(sys.argv) < 4:
                print("用法: memos_local.py add <标题> <内容>")
                sys.exit(1)
            tags = sys.argv[4].split(",") if len(sys.argv) > 4 else []
            memos_id = client.add(sys.argv[2], sys.argv[3], tags)
            print(f"✅ 已添加 [id={memos_id}]: {sys.argv[2]}")

        elif cmd == "list":
            results = client.list_recent()
            print(f"共 {client.count()} 条记忆，最近 {len(results)} 条:\n")
            for r in results:
                print(f"[{r['id']}] {r['created_at'][:19]} | {r['title']}")
                print(f"     {r['content_preview']}")
                print()

        elif cmd == "get":
            if len(sys.argv) < 3:
                print("用法: memos_local.py get <id>")
                sys.exit(1)
            r = client.get(sys.argv[2])
            if r:
                print(f"📌 {r['title']}")
                print(f"    {r['content']}")
                print(f"    标签: {r['tags']}")
                print(f"    时间: {r['created_at']}")
                print(f"    来源: {r['source']}")
            else:
                print("（未找到）")

        elif cmd == "tags":
            # 列出所有唯一标签
            c = client.conn.execute("SELECT DISTINCT tags FROM memos")
            all_tags = set()
            for r in c.fetchall():
                try:
                    for t in json.loads(r[0]):
                        all_tags.add(t)
                except:
                    pass
            print(f"标签列表 ({len(all_tags)}):")
            for t in sorted(all_tags):
                cnt = client.conn.execute(
                    "SELECT COUNT(*) FROM memos WHERE tags LIKE ?", (f"%{t}%",)
                ).fetchone()[0]
                print(f"  #{t} ({cnt}条)")

        else:
            print(f"未知命令: {cmd}")
    finally:
        client.close()


if __name__ == "__main__":
    main()
