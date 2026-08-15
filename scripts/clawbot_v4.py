#!/usr/bin/env python3
"""clawBot API v4 — 多线程版，微信端API代理"""
import subprocess, json, os, sys, signal
from http.server import HTTPServer, BaseHTTPRequestHandler
from socketserver import ThreadingMixIn

PORT = 8651
PREFIXES = {"命理": "mingli", "风水": "fengshui", "酸菜": "sauerkraut"}
DEFAULT_PROFILE = "fengshui"

class ThreadedHTTPServer(ThreadingMixIn, HTTPServer):
    """多线程HTTP服务器，不阻塞其他请求"""
    allow_reuse_address = True
    daemon_threads = True

class H(BaseHTTPRequestHandler):
    def _ok(self, data):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode("utf-8"))
    
    def do_GET(self):
        if self.path == "/":
            self._ok({"status": "ok", "service": "clawBot", "version": "v4"})
        elif self.path == "/api/profiles":
            self._ok({"profiles": list(set(PREFIXES.values()) | {DEFAULT_PROFILE}), "prefixes": PREFIXES})
        elif self.path == "/health":
            self._ok({"status": "ok"})
        else:
            self.send_response(404)
            self.end_headers()
    
    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(n)) if n else {}
        msg = body.get("message", "")
        
        profile = DEFAULT_PROFILE
        clean = msg
        for prefix, p in sorted(PREFIXES.items(), key=lambda x: -len(x[0])):
            if msg.startswith(prefix):
                profile = p
                clean = msg[len(prefix):].strip()
                break
        
        if not clean:
            self._ok({"response": "请输入消息", "profile": profile})
            return
        
        try:
            r = subprocess.run(
                ["hermes", "-p", profile, "-z", clean],
                capture_output=True, text=True, timeout=60,
                env={**os.environ, "PAGER": "cat", "PYTHONUNBUFFERED": "1"}
            )
            resp = (r.stdout or r.stderr or "").strip()[:1000]
            if not resp:
                resp = f"[{profile}] OK"
        except subprocess.TimeoutExpired:
            resp = f"[{profile}] 超时(>60s)"
        except Exception as e:
            resp = f"[{profile}] 错误: {str(e)[:80]}"
        
        self._ok({"response": resp[:500], "profile": profile})
    
    def log_message(self, *a):
        pass

    # 禁用超时继承
    def handle_one_request(self):
        try:
            super().handle_one_request()
        except ConnectionError:
            pass

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else PORT
    server = ThreadedHTTPServer(("0.0.0.0", port), H)
    print(f"[clawBot v4] 启动 :{port} (多线程)")
    print(f"  前缀路由: {PREFIXES}  默认: {DEFAULT_PROFILE}")
    server.serve_forever()
