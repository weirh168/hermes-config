#!/usr/bin/env python3
"""用 Agnes 文生图生成立秋朋友圈底图（无文字），再 PIL 叠加中文"""
import base64
import json
import os
import urllib.request
from pathlib import Path

# Agnes 配置
KEY = base64.b64decode(Path.home().joinpath('.hermes/.agnes_key_b64').read_text().strip()).decode()
BASE = "https://apihub.agnes-ai.cn/v1"
MODEL = "agnes-image-2.1-flash"

OUT = r"C:/Users/P15/AppData/Local/hermes/cache/images/pyq_20260809_agnes.jpg"

# 无文字底图 prompt（立秋金气、风水意境、国风水墨）+ 防文字后缀
prompt = (
    "中国风水意境水墨画，立秋主题：金色与深蓝交织的秋日氛围，"
    "远山如黛，金黄色的银杏叶飘落，河流蜿蜒，云气流动，"
    "画面留白有意境，淡雅高级，国风水墨风格"
    " 纯图案装饰，禁止出现任何汉字文字，禁止印章文字，禁止手写文字，无水印，禁止八卦，禁止罗盘，禁止符咒，禁止鬼神形象"
)

payload = {
    "model": MODEL,
    "prompt": prompt,
    "n": 1,
    "size": "1024x1024",
}

req = urllib.request.Request(
    f"{BASE}/images/generations",
    data=json.dumps(payload).encode('utf-8'),
    headers={
        "Content-Type": "application/json",
        "Authorization": f"Bearer {KEY}",
    },
    method="POST",
)

print("调用 Agnes 文生图...")
try:
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read().decode('utf-8'))
except Exception as e:
    print(f"ERROR: {e}")
    raise SystemExit(1)

# 解析返回 URL
url = None
if 'data' in data and data['data']:
    url = data['data'][0].get('url')

if not url:
    print(f"Unexpected response: {json.dumps(data, ensure_ascii=False)[:500]}")
    raise SystemExit(1)

Path(OUT).parent.mkdir(parents=True, exist_ok=True)
print(f"下载底图: {url[:100]}")
urllib.request.urlretrieve(url, OUT)
print(f"OK: {OUT}")
