#!/usr/bin/env python3
"""clawBot API v2 — 消息前缀自动路由"""
import subprocess, json, os
from http.server import HTTPServer, BaseHTTPRequestHandler

# 前缀 → profile 映射
PREFIX_MAP = {
    "风水": "fengshui", "@风水": "fengshui",
    "酸菜": "sauerkraut", "@酸菜": "sauerkraut",
    "命理": "mingli", "@命理": "mingli",
}
DEFAULT_PROFILE = "fengshui"

def detect_profile(msg):
    for prefix, profile in sorted(PREFIX_MAP.items(), key=lambda x: -len(x[0])):
        if msg.startswith(prefix):
            return profile, msg[len(prefix):].strip()
    return DEFAULT_PROFILE, msg

class H(BaseHTTPRequestHandler):
    def _h(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
    
    def do_OPTIONS(self):
        self.send_response(200); self._h(); self.end_headers()
    
    def do_GET(self):
        if self.path == "/api/profiles":
            self.send_response(200)
            self._h()
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps([
                {"name":"fengshui","prefix":"@风水","desc":"风水内容+酸菜营销"},
                {"name":"mingli","prefix":"@命理","desc":"命理八字"}
            ]).encode())
        else:
            self.send_response(404); self.end_headers()
    
    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        b = json.loads(self.rfile.read(n)) if n else {}
        msg = b.get("message", "")
        
        if self.path == "/api/chat":
            profile, clean_msg = detect_profile(msg)
            
            # 注入API密钥
            ag = open('C:/Users/P15/AppData/Local/hermes/agnes.env').read().split('=',1)[1].strip().strip(chr(34)).strip(chr(39))
            ds = open('C:/Users/P15/AppData/Local/hermes/deepseek.env').read().split('=',1)[1].strip().strip(chr(34)).strip(chr(39))
            km = open('C:/Users/P15/AppData/Local/hermes/kimi.env').read().split('=',1)[1].strip().strip(chr(34)).strip(chr(39))
            
            try:
                r = subprocess.run(
                    ["hermes", "-p", profile, "-z", clean_msg],
                    capture_output=True, text=True, timeout=120,
                    env={**os.environ, "AGNES_API_KEY": ag, "DEEPSEEK_API_KEY": ds,
                         "KIMI_CN_API_KEY": km, "PAGER": "cat"}
                )
                resp = r.stdout[-1000:] or r.stderr[-200:] or "无响应"
            except Exception as e:
                resp = f"错误: {str(e)[:60]}"
            
            self.send_response(200)
            self._h()
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"response": resp, "profile": profile}).encode())
        else:
            self.send_response(404); self.end_headers()
    
    def log_message(self, *a):
        print(f"[api] {a[0]} {a[1]}")

port = 8651
print(f"clawBot API v2 :{port}")
print('使用方式: POST /api/chat {"message":"@命理 分析八字"}')
HTTPServer(("0.0.0.0", port), H).serve_forever()
