#!/usr/bin/env python3
"""clawBot API v5 — 统一版，支持 /api/chat + / + 直连API"""
import json, os, base64, re, signal, sys
from http.server import HTTPServer, BaseHTTPRequestHandler
from socketserver import ThreadingMixIn
import requests

PORT = 8651
VERSION = "v5"

# ===== API Keys =====
def _read_b64(path):
    try:
        with open(os.path.expanduser(path), 'rb') as f:
            return base64.b64decode(f.read().strip()).decode('utf-8').strip()
    except: return None

def _read_env(key):
    try:
        with open(os.path.expanduser('~/.hermes/.env')) as f:
            for line in f:
                m = re.match(rf'^{key}=(\S+)', line.strip())
                if m: return m.group(1).strip('"').strip("'")
    except: pass
    # fallback to config.yaml
    try:
        import yaml
        with open(os.path.expanduser('~/.hermes/config.yaml')) as f:
            cfg = yaml.safe_load(f)
        key_map = {
            'AGNES_API_KEY': ('providers', 'custom', 'api_key'),
            'DEEPSEEK_API_KEY': ('providers', 'deepseek', 'api_key'),
        }
        if key in key_map:
            d = cfg
            for k in key_map[key]:
                d = d.get(k, {})
            return d if isinstance(d, str) else None
    except: pass
    return None

AG_KEY = _read_b64('~/.hermes/.agnes_key_b64') or _read_env('AGNES_API_KEY')
DS_KEY = _read_env('DEEPSEEK_API_KEY')

# ===== Profile routing =====
PREFIXES = {"命理": "mingli", "风水": "fengshui", "酸菜": "sauerkraut"}
DEFAULT_PROFILE = "fengshui"
PROFILE_MODELS = {
    "fengshui": ("agnes-2.5-flash", "https://apihub.agnes-ai.cn/v1/chat/completions", AG_KEY),
    "sauerkraut": ("agnes-2.5-flash", "https://apihub.agnes-ai.cn/v1/chat/completions", AG_KEY),
    "mingli": ("deepseek-chat", "https://api.deepseek.com/v1/chat/completions", DS_KEY),
}

def detect_profile(msg):
    for pfx, pr in sorted(PREFIXES.items(), key=lambda x: -len(x[0])):
        if msg.startswith(pfx):
            return pr, msg[len(pfx):].strip()
    return DEFAULT_PROFILE, msg

def call_ai(profile, message):
    model, url, key = PROFILE_MODELS.get(profile, PROFILE_MODELS[DEFAULT_PROFILE])
    if not key:
        return f"[{profile}] API key 未配置"
    try:
        r = requests.post(url,
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json={"model": model, "messages": [{"role":"user","content":message}], "max_tokens": 2048},
            timeout=60)
        if r.status_code == 200:
            return r.json()["choices"][0]["message"]["content"]
        else:
            return f"[{profile}] HTTP {r.status_code}: {r.text[:200]}"
    except requests.Timeout:
        return f"[{profile}] API 超时(>60s)"
    except Exception as e:
        return f"[{profile}] 错误: {str(e)[:80]}"

class ThreadedHTTPServer(ThreadingMixIn, HTTPServer):
    allow_reuse_address = True
    daemon_threads = True

class H(BaseHTTPRequestHandler):
    def _headers(self, json_body=True):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        if json_body:
            self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()

    def _json(self, data):
        self._headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))

    def do_OPTIONS(self):
        self._headers(); self.wfile.write(b"{}")

    def do_GET(self):
        if self.path in ("/", "/health"):
            self._json({"status": "ok", "service": "clawBot", "version": VERSION})
        elif self.path == "/api/profiles":
            self._json({
                "profiles": list(PROFILE_MODELS.keys()),
                "prefixes": PREFIXES,
                "models": {k: v[0] for k, v in PROFILE_MODELS.items()}
            })
        else:
            self.send_response(404); self.end_headers()
            self.wfile.write(b'{"error":"not found"}')

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(n)) if n else {}
        msg = body.get("message", "")
        profile = body.get("profile", "")

        if self.path == "/api/chat":
            # /api/chat with explicit profile or auto-detect
            if not profile:
                profile, msg = detect_profile(msg)
            if not msg:
                self._json({"response": "请输入消息", "profile": profile})
                return
        elif self.path == "/":
            # auto-detect from message prefix
            profile, msg = detect_profile(msg)
            if not msg:
                self._json({"response": "请输入消息", "profile": profile})
                return
        else:
            self.send_response(404); self.end_headers()
            self.wfile.write(b'{"error":"not found"}')
            return

        resp = call_ai(profile, msg)
        self._json({"response": resp[:1000], "profile": profile, "version": VERSION})

    def log_message(self, *a):
        pass  # silent

    def handle_one_request(self):
        try:
            super().handle_one_request()
        except ConnectionError:
            pass

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else PORT
    server = ThreadedHTTPServer(("0.0.0.0", port), H)
    print(f"[clawBot {VERSION}] 启动 :{port} (多线程)")
    print(f"  前缀路由: {PREFIXES}  默认: {DEFAULT_PROFILE}")
    print(f"  端点: POST / (前缀路由) | POST /api/chat (显式profile)")
    print(f"  Agnes KEY: {'✅' if AG_KEY else '❌'}  DeepSeek KEY: {'✅' if DS_KEY else '❌'}")
    server.serve_forever()
