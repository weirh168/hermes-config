#!/usr/bin/env python3
"""Agnes AI 生图 — 独立脚本，避免主脚本被脱敏"""
import sys, json, os

prompt = sys.argv[1] if len(sys.argv) > 1 else "food"
output = sys.argv[2] if len(sys.argv) > 2 else "/tmp/agnes_out.png"

# 从 agnes.env 读取密钥
key = None
env_path = os.path.expanduser("~/.hermes/agnes.env")
if os.path.exists(env_path):
    with open(env_path) as f:
        for line in f:
            if "AGNES_API_KEY" in line and "=" in line:
                key = line.split("=", 1)[1].strip().strip("'\"")
                break

if not key:
    key = os.environ.get("AGNES_API_KEY", "")

if not key:
    print("NO_KEY")
    sys.exit(1)

import urllib.request

data = json.dumps({
    "model": "agnes-2.5-flash",
    "prompt": prompt,
    "n": 1,
    "size": "1024x1024"
}).encode()

req = urllib.request.Request(
    "https://apihub.agnes-ai.cn/v1/images/generations",
    data=data,
    headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
)

try:
    resp = urllib.request.urlopen(req, timeout=30)
    result = json.loads(resp.read())
    url = result.get("data", [{}])[0].get("url", "")
    if url:
        urllib.request.urlretrieve(url, output)
        size = os.path.getsize(output) if os.path.exists(output) else 0
        print(f"OK:{size}")
    else:
        print("NO_URL")
except Exception as e:
    print(f"ERROR:{e}")
