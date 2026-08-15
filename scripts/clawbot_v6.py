#!/usr/bin/env python3
"""clawBot API v6 — 走Hermes网关，与电脑端完全一致"""
import subprocess, json, os, sys, signal
from http.server import HTTPServer, BaseHTTPRequestHandler
from socketserver import ThreadingMixIn

PORT = 8651
VERSION = "v6"
PREFIXES = {"@命理": "mingli", "@风水": "fengshui", "@酸菜": "sauerkraut",
             "命理": "mingli", "风水": "fengshui", "酸菜": "sauerkraut"}
DEFAULT_PROFILE = "fengshui"

class ThreadedHTTPServer(ThreadingMixIn, HTTPServer):
    allow_reuse_address = True
    daemon_threads = True

class H(BaseHTTPRequestHandler):
    def _json(self, data, code=200):
        self.send_response(code)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))

    def do_OPTIONS(self):
        self._json({})

    def do_GET(self):
        if self.path in ("/", "/health"):
            self._json({"status": "ok", "service": "clawBot", "version": VERSION})
        elif self.path == "/api/profiles":
            self._json({
                "profiles": ["fengshui", "mingli", "sauerkraut"],
                "prefixes": PREFIXES,
                "gateway": True  # 走网关
            })
        else:
            self._json({"error": "not found"}, 404)

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(n)) if n else {}
        msg = body.get("message", "")
        profile = body.get("profile", "")

        if self.path == "/api/chat":
            if not profile:
                profile, msg = self._detect(msg)
        else:
            profile, msg = self._detect(msg)

        if not msg:
            self._json({"response": "请输入消息", "profile": profile})
            return

        resp = self._call_hermes(profile, msg)
        self._json({"response": resp[:1000], "profile": profile, "version": VERSION})

    def _detect(self, msg):
        """前缀路由检测"""
        for pfx, pr in sorted(PREFIXES.items(), key=lambda x: -len(x[0])):
            if msg.startswith(pfx):
                return pr, msg[len(pfx):].strip()
        return DEFAULT_PROFILE, msg

    def _call_hermes(self, profile, message):
        """通过Hermes网关调用（与电脑端完全一致）"""
        try:
            r = subprocess.run(
                ["hermes", "-p", profile, "-z", message],
                capture_output=True, text=True, timeout=120,
                env={**os.environ, "PAGER": "cat", "PYTHONUNBUFFERED": "1"}
            )
            if r.returncode == 0 and r.stdout.strip():
                return r.stdout.strip()[:1000]
            elif r.stderr.strip():
                err = r.stderr.strip()
                if "no API key" in err:
                    return f"[{profile}] API key 未配置，请检查provider配置"
                return f"[{profile}] {err[:200]}"
            return f"[{profile}] 处理完成"
        except subprocess.TimeoutExpired:
            return f"[{profile}] 处理超时(>120s)"
        except FileNotFoundError:
            return f"[{profile}] hermes CLI 不可用"
        except Exception as e:
            return f"[{profile}] 错误: {str(e)[:80]}"

    def log_message(self, *a):
        pass

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else PORT
    server = ThreadedHTTPServer(("0.0.0.0", port), H)
    print(f"[clawBot {VERSION}] 启动 :{port}")
    print(f"  走Hermes网关，与电脑端一致")
    print(f"  前缀路由: {PREFIXES}")
    server.serve_forever()
