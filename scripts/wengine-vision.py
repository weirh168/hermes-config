#!/usr/bin/env python3
"""Launch wengine-ai/mcp-visual with Kimi API key from .env"""
import os, subprocess, sys

# Read API key
env_path = "C:/Users/P15/AppData/Local/hermes/profiles/fengshui/.env"
kimi_key = ""
with open(env_path) as f:
    for line in f:
        if "KIMI_CN_API_KEY" in line and not line.strip().startswith("#"):
            kimi_key = line.strip().split("=", 1)[1]
            break

env = os.environ.copy()
env["VISION_PROVIDER"] = "moonshot"
env["VISION_API_KEY"] = kimi_key
env["VISION_MODEL"] = "moonshot-v1-8k-vision-preview"
env["VISION_BASE_URL"] = "https://api.moonshot.cn/v1"

# Launch MCP server
subprocess.run(["npx", "@wengine-ai/mcp-visual"], env=env)
