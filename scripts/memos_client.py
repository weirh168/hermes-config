#!/usr/bin/env python3
"""MemOS 记忆系统客户端 — 独立使用，不共享

通过 JSON-RPC 2.0 over stdio 与 MemOS bridge 通信。
用法：
  python3 memos_client.py search "关键词"      # 搜索记忆
  python3 memos_client.py add "标题" "内容"     # 添加记忆
  python3 memos_client.py list                  # 列出最近记忆
  python3 memos_client.py get <id>              # 获取单条记忆
"""

import sys, os, json, subprocess, uuid, time

PLUGIN_ROOT = os.path.join(os.environ.get("HERMES_HOME", os.path.expanduser("~/.hermes")), "memos-plugin")

def _node():
    p = os.path.join(os.environ.get("HERMES_HOME", ""), "node", "node.exe")
    if os.path.exists(p):
        return p
    return "node"

def _bridge_script():
    for c in ["dist/bridge.mjs", "dist/bridge.cjs", "bridge.mts", "bridge.cts"]:
        p = os.path.join(PLUGIN_ROOT, c)
        if os.path.exists(p):
            return p
    raise RuntimeError("MemOS bridge script not found")

class MemosClient:
    def __init__(self):
        self._req_id = 0
        self._proc = None
        self._start()

    def _start(self):
        script = _bridge_script()
        self._proc = subprocess.Popen(
            [_node(), script, "--agent=hermes", "--stdio", f"--home={PLUGIN_ROOT}"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            cwd=PLUGIN_ROOT, text=True, bufsize=1
        )
        time.sleep(1.5)

    def _call(self, method, params=None):
        self._req_id += 1
        req = {"jsonrpc": "2.0", "id": self._req_id, "method": method}
        if params:
            req["params"] = params
        self._proc.stdin.write(json.dumps(req) + "\n")
        self._proc.stdin.flush()
        while True:
            line = self._proc.stdout.readline()
            if not line:
                raise RuntimeError("MemOS bridge closed")
            line = line.strip()
            if not line.startswith("{"):
                continue  # skip bridge log lines on stdout
            try:
                resp = json.loads(line)
            except json.JSONDecodeError:
                continue
            if "error" in resp and resp.get("error"):
                raise RuntimeError(f"MemOS RPC error: {resp['error']}")
            return resp.get("result")

    def search(self, query, limit=5):
        return self._call("memory.search", {"query": query, "limit": limit})

    def add(self, title, content, tags=None):
        return self._call("retrieval.query", {
            "text": f"{title}\n\n{content}",
            "tags": tags or [],
            "source": "agent"
        })

    def add_trace(self, title, content, tags=None):
        """写入 L1 trace（基础记忆层）"""
        return self._call("memory.search", {
            "query": f"store: {title}",
            "context": content
        })

    def list_recent(self, limit=10):
        return self._call("memory.list_traces", {"limit": limit})

    def get(self, memos_id):
        return self._call("memory.get_trace", {"id": memos_id})

    def health(self):
        return self._call("core.health", {})

    def timeline(self, limit=10):
        return self._call("memory.timeline", {"limit": limit})

    def close(self):
        if self._proc:
            self._proc.terminate()
            self._proc.wait(timeout=3)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    cmd = sys.argv[1]
    client = MemosClient()
    try:
        if cmd == "search":
            if len(sys.argv) < 3:
                print("用法: memos_client.py search <关键词>")
                sys.exit(1)
            results = client.search(sys.argv[2])
            if not results:
                print("（无结果）")
            else:
                for r in results:
                    tid = r.get("id", "?")
                    title = r.get("title", "")
                    content = r.get("content", "")[:80]
                    score = r.get("score", 0)
                    print(f"[{tid}] 🔖 {title}  (score={score})")
                    print(f"      {content}")
                    print()

        elif cmd == "add":
            if len(sys.argv) < 4:
                print("用法: memos_client.py add <标题> <内容>")
                sys.exit(1)
            result = client.add(sys.argv[2], sys.argv[3])
            print(f"✅ 已添加: {result}")

        elif cmd == "list":
            results = client.list_recent()
            if not results:
                print("（无记忆）")
            else:
                for r in results:
                    tid = r.get("id", "?")
                    ts = r.get("created_at", "")[:19]
                    title = r.get("title", "")
                    content = r.get("content", "")[:60]
                    print(f"[{tid}] {ts} | {title}")
                    print(f"      {content}")
                    print()

        elif cmd == "get":
            if len(sys.argv) < 3:
                print("用法: memos_client.py get <id>")
                sys.exit(1)
            r = client.get(sys.argv[2])
            if r:
                print(f"📌 {r.get('title', '')}")
                print(f"    {r.get('content', '')}")
                print(f"    标签: {r.get('tags', [])}")
            else:
                print("（未找到）")
        else:
            print(f"未知命令: {cmd}")
    finally:
        client.close()


if __name__ == "__main__":
    main()
