#!/usr/bin/env python3
"""
酸菜每日内容生成 — Cron脚本
每天 08:00 自动运行，生成当日营销内容
"""
import subprocess, os, sys
from datetime import datetime

today = datetime.now().strftime("%Y-%m-%d")
output_dir = f"E:/课程/每日内容/{today}"
os.makedirs(output_dir, exist_ok=True)

# 1. KB检索
print("📚 检索知识库...")
kb_result = subprocess.run(
    ["python3", "E:/课程/知识库/kb_search.py", "--write", "酸菜营销 食品安全 溯源"],
    capture_output=True, text=True, timeout=30
)
kb_context = kb_result.stdout[:3000]

# 2. 输出摘要（供Agent读取）
print("===KB_CONTEXT_START===")
print(kb_context)
print("===KB_CONTEXT_END===")
print(f"===OUTPUT_DIR==={output_dir}")
print("===TODAY===" + today)
print("===PRODUCT===" + "丰润一品酸菜,香脆可口,零添加,可溯源,中高端")
print("===REQUIREMENT===" + "生成3条抖音脚本+3条快手脚本+2条小红书文案+1条公众号推文+1条视频号脚本+1篇知乎回答,含分镜+即梦Prompt,保存MD+DOCX,微信推送摘要")
