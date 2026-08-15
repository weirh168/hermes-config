#!/usr/bin/env python3
"""Deerflow MCP Server — stdio模式"""
import sys, json, urllib.request, os

DF = "http://localhost:8002"
AGENT = "deep-researcher"

def run_deerflow(question):
    data = json.dumps({"agent_name": AGENT, "input": question}).encode()
    req = urllib.request.Request(
        f"{DF}/api/runs/wait", data=data,
        headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            out = json.loads(r.read()).get("output", "")
    except Exception as e:
        out = f"Error: {e}"
    return out[:10000]

def send(msg):
    data = json.dumps(msg)
    sys.stdout.write(f"Content-Length: {len(data)}\r\n\r\n{data}")
    sys.stdout.flush()

send({"jsonrpc":"2.0","result":{"protocolVersion":"2024-11-05","capabilities":{"tools":{}},"serverInfo":{"name":"deerflow","version":"1.0"}},"id":0})

buf = ""
while True:
    line = sys.stdin.readline()
    if not line: break
    buf += line
    if line.strip() == "":
        cl = 0
        for h in buf.split("\n"):
            if h.lower().startswith("content-length:"):
                cl = int(h.split(":")[1].strip())
        if cl > 0:
            body = sys.stdin.read(cl)
            try:
                req = json.loads(body)
                rid = req.get("id")
                method = req.get("method")
                params = req.get("params", {})
                if method == "tools/list":
                    send({"jsonrpc":"2.0","result":{"tools":[{
                        "name":"deep_analysis",
                        "description":"深度分析 — 调用Deerflow多Agent引擎处理复杂任务",
                        "inputSchema":{"type":"object","properties":{
                            "question":{"type":"string","description":"分析问题"}
                        },"required":["question"]}
                    }]},"id":rid})
                elif method == "tools/call":
                    t = params.get("name")
                    a = params.get("arguments", {})
                    if t == "deep_analysis":
                        r = run_deerflow(a.get("question",""))
                        send({"jsonrpc":"2.0","result":{"content":[{"type":"text","text":r}]},"id":rid})
            except:
                pass
        buf = ""
