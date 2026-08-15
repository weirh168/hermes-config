#!/usr/bin/env python3
"""clawBot API v3 — 直连API不走hermes CLI"""
import json, os, base64
from http.server import HTTPServer, BaseHTTPRequestHandler
import requests

PORT = 8651

def read_key(path, is_b64=False):
    try:
        with open(path, 'rb') as f:
            data = f.read().strip()
            return base64.b64decode(data).decode('utf-8').strip() if is_b64 else data.decode('utf-8').strip()
    except:
        return None

AG_KEY = read_key(os.path.expanduser('~/.hermes/.agnes_key_b64'), is_b64=True)
DS_KEY = None
try:
    with open(os.path.expanduser('~/.hermes/.env')) as f:
        for line in f:
            import re
            m = re.match(r'^DEEPSEEK_API_KEY=(\S+)', line.strip())
            if m: DS_KEY = m.group(1).strip('"').strip("'"); break
except: pass

def call_ai(profile, message):
    if profile == "mingli":
        url, model, key = "https://api.deepseek.com/v1/chat/completions", "deepseek-chat", DS_KEY or ""
    else:
        url, model, key = "https://apihub.agnes-ai.cn/v1/chat/completions", "agnes-2.5-flash", AG_KEY or ""
    
    if not key:
        return "API key 未配置"
    try:
        r = requests.post(url, headers={"Authorization": f"Bearer {key}"},
            json={"model": model, "messages": [{"role":"user","content":message}], "max_tokens": 1024}, timeout=60)
        return r.json()["choices"][0]["message"]["content"] if r.status_code == 200 else f"HTTP {r.status_code}"
    except Exception as e:
        return f"错误: {str(e)[:80]}"

PREFIXES = {"命理": "mingli", "风水": "fengshui", "酸菜": "sauerkraut"}

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.end_headers()
        self.wfile.write(b"clawBot v3 running")
    
    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(n)) if n else {}
        msg = body.get("message", "")
        profile, clean = "fengshui", msg
        for p, pr in PREFIXES.items():
            if msg.startswith(p): profile, clean = pr, msg[len(p):].strip(); break
        
        resp = call_ai(profile, clean)
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({"response": resp[:500], "profile": profile}).encode())
    
    def log_message(self, *a): pass

print(f"clawBot v3 on 127.0.0.1:{PORT}")
HTTPServer(("127.0.0.1", PORT), H).serve_forever()
