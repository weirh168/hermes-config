#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Hermes 出站 Webhook 接收端(本地落盘): 接收事件 → events.log
import json
import os
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer

LOG = os.path.join(os.path.expanduser(r"~\AppData\Local\hermes"), "cache", "hermes_events.log")


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length)
            data = json.loads(body.decode("utf-8"))
        except Exception as e:
            data = {"parse_error": str(e)}
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": datetime.now().isoformat(), "data": data}, ensure_ascii=False) + "\n")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"status":"ok"}')

    def log_message(self, fmt, *args):
        pass  # 静默


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8666))
    print("事件接收端: http://127.0.0.1:%d → %s" % (port, LOG))
    HTTPServer(("127.0.0.1", port), Handler).serve_forever()
