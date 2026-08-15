#!/usr/bin/env python3
"""
Deerflow 深度研究桥接 — Hermes调Deerflow做复杂任务
用法: python3 deerflow_bridge.py "你的研究问题"
"""
import sys, json, urllib.request

DEERFLOW_URL = "http://localhost:8002"
AGENT_NAME = "deep-researcher"

def ask_deerflow(question):
    """发送任务到Deerflow并等待结果"""
    data = json.dumps({
        "agent_name": AGENT_NAME,
        "input": question
    }).encode()
    req = urllib.request.Request(
        f"{DEERFLOW_URL}/api/runs/wait",
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            return json.loads(resp.read())
    except Exception as e:
        return {"error": str(e)}

if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "分析当前中国房地产市场的风水格局"
    print(f"🔍 发送到Deerflow深度研究: {question[:50]}...")
    result = ask_deerflow(question)
    output = result.get("output", result.get("error", str(result)))
    print(f"📋 结果:\n{output[:2000]}")
