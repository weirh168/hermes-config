#!/usr/bin/env python3
"""Hermes API代理 — 自动登录，clawBot直接调用"""
import requests, json
from http.server import HTTPServer, BaseHTTPRequestHandler

HERMES = "http://127.0.0.1:8648"
CRED = {"provider": "self_hosted", "username": "admin", "password": "vIWP4gTyv6I"}
S = requests.Session()
OK = False

def login():
    global OK
    if not OK:
        r = S.post(f"{HERMES}/auth/password-login", json=CRED)
        if r.status_code == 200:
            OK = True
            print("[proxy] 登录成功")
        else:
            print(f"[proxy] 登录失败: {r.status_code}")

class H(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
    
    def do_OPTIONS(self):
        self.send_response(200)
        self._cors()
        self.end_headers()
    
    def do_GET(self):
        login()
        if self.path == "/api/profiles":
            r = S.get(f"{HERMES}/api/profiles")
            self.send_response(r.status_code)
            self._cors()
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(r.content)
        else:
            self.send_response(404)
            self.end_headers()
    
    def do_POST(self):
        login()
        n = int(self.headers.get("Content-Length", 0))
        b = json.loads(self.rfile.read(n)) if n else {}
        
        if self.path == "/api/chat":
            p = b.get("profile", "fengshui")
            S.post(f"{HERMES}/api/profiles/active", json={"profile": p})
            r = S.post(f"{HERMES}/api/chat", json={"message": b.get("message","")})
            self.send_response(r.status_code)
            self._cors()
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(r.content)
        elif self.path.startswith("/switch/"):
            p = self.path.split("/")[-1]
            S.post(f"{HERMES}/api/profiles/active", json={"profile": p})
            self.send_response(200)
            self._cors()
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": True, "profile": p}).encode())
        else:
            self.send_response(404)
            self.end_headers()
    
    def log_message(self, *a):
        print(f"[proxy] {a[0]} {a[1]}")

port = 8650
print(f"Proxy running on :{port}")
print(f"GET  /api/profiles")
print(f"POST /switch/profilename")
print('POST /api/chat  {"profile":"...", "message":"..."}')
HTTPServer(("0.0.0.0", port), H).serve_forever()
