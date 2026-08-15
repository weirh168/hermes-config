#!/usr/bin/env python3
"""clawBot API — 前缀路由"""
import subprocess, json, os
from http.server import HTTPServer, BaseHTTPRequestHandler

PORT = 8651
PREFIXES = {"命理": "mingli", "风水": "fengshui", "酸菜": "fengshui"}

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(b"clawBot API OK")
    
    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(n)) if n else {}
        msg = body.get("message", "")
        
        profile = "fengshui"
        clean = msg
        for prefix, p in PREFIXES.items():
            if msg.startswith(prefix):
                profile = p
                clean = msg[len(prefix):].strip()
                break
        
        try:
            ag = open('C:/Users/P15/AppData/Local/hermes/agnes.env').read().split('=',1)[1].strip().strip(chr(34)).strip(chr(39))
            r = subprocess.run(["hermes","-p",profile,"-z",clean],
                capture_output=True, text=True, timeout=60,
                env={**os.environ, "AGNES_API_KEY": ag, "PAGER": "cat"})
            resp = r.stdout[-500:] or r.stderr[-200:] or "无响应"
        except Exception as e:
            resp = f"错误: {str(e)[:60]}"
        
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({"response": resp[:200], "profile": profile}).encode())
    
    def log_message(self, *a):
        pass

print(f"[clawBot] API :{PORT}")
print(f"前缀: 风水/fengshui, 酸菜/fengshui, 命理/mingli")
HTTPServer(("0.0.0.0", PORT), H).serve_forever()
