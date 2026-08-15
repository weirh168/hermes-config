#!/usr/bin/env python3
"""n8n MCP 配置检查"""

import os
from pathlib import Path
from dotenv import load_dotenv

env_path = Path.home() / ".config" / "n8n-mcp" / "env"

if not env_path.exists():
    print("❌ 配置文件不存在")
    exit(1)

load_dotenv(env_path)
base_url = os.getenv("N8N_BASE_URL", "")
api_key = os.getenv("N8N_API_KEY", "")

if "your-" in base_url or "your-" in api_key:
    print("⚠️  请先配置 n8n Cloud API Key")
    print("\n步骤:")
    print("1. 访问 https://cloud.n8n.io/")
    print("2. 登录 → Settings → API Keys")
    print("3. 生成 API Key")
    print(f"\n编辑配置文件:")
    print(f"   {env_path}")
    print("\n替换以下值:")
    print("  N8N_BASE_URL=https://你的实例.n8n.cloud")
    print("  N8N_API_KEY=你的_api_key")
    exit(1)

print("✓ n8n MCP 配置就绪")
print(f"  Base URL: {base_url}")
print(f"  API Key: {api_key[:10]}...{api_key[-4:]}" if len(api_key) > 14 else f"  API Key: {api_key}")