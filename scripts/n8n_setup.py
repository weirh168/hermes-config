#!/usr/bin/env python3
"""n8n MCP 配置指南"""

import os
from pathlib import Path

# 配置路径
env_path = Path.home() / ".config" / "n8n-mcp" / "env"

# 检查是否已配置
if env_path.exists():
    content = env_path.read_text()
    if "your-api-key-here" in content:
        print("⚠️  n8n MCP 尚未配置 API Key")
        print("\n需要以下步骤:")
        print("1. 访问 https://cloud.n8n.io/")
        print("2. 登录或注册账号")
        print("3. 创建或选择你的工作空间")
        print("4. 进入设置 → API Keys")
        print("5. 生成 API Key")
        print("6. 编辑配置文件:")
        print(f"   {env_path}")
        print("\n修改以下两行:")
        print("  N8N_BASE_URL=https://你的实例.n8n.cloud")
        print("  N8N_API_KEY=你的_api_key")
        exit(1)
    else:
        print("✓ n8n MCP 已配置")
        # 读取配置
        from dotenv import load_dotenv
        load_dotenv(env_path)
        base_url = os.getenv("N8N_BASE_URL", "未设置")
        api_key = os.getenv("N8N_API_KEY", "未设置")
        print(f"  Base URL: {base_url}")
        print(f"  API Key: {api_key[:20]}..." if len(api_key) > 20 else f"  API Key: {api_key}")
else:
    print("⚠️  配置文件不存在")
    print(f"\n创建配置文件: {env_path}")
    exit(1)

print("\n下一步: 配置 Hermes")
print("运行: hermes mcp add n8n --command python --args '-m', 'mcp', 'server', 'stdio', 'C:/Users/P15/AppData/Local/hermes/mcp-installs/n8n/server.py'")