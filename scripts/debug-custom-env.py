#!/usr/bin/env python3
"""调试: 打印 cron 环境里的 CUSTOM 配置前缀 (不含完整密钥)"""
import os

key = os.environ.get("CUSTOM_API_KEY", "")
base = os.environ.get("CUSTOM_BASE_URL", "")
print(f"env CUSTOM_API_KEY: {'(空)' if not key else key[:10] + '...' + key[-4:] + f' (len={len(key)})'}")
print(f"env CUSTOM_BASE_URL: {base or '(空)'}")
print(f"env HTTP_PROXY: {os.environ.get('HTTP_PROXY', '(无)')}")
print(f"env HTTPS_PROXY: {os.environ.get('HTTPS_PROXY', '(无)')}")
