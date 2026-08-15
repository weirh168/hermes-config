#!/usr/bin/env python3
"""
通义万相 (Tongyi Wanxiang) Image Generation via Alibaba DashScope API
Usage: python tongyi-image.py "prompt" [output_path]
"""
import sys, json, os, time, uuid, requests

def get_api_key():
    # Check env first
    key = os.environ.get("DASHSCOPE_API_KEY", "")
    if key:
        return key
    # Try reading from dedicated env file (WSL absolute path)
    for env_path in ["C:/Users/P15/AppData/Local/hermes/dashscope.env", os.path.expanduser("~/.hermes/dashscope.env")]:
        if os.path.exists(env_path):
            with open(env_path) as f:
                for line in f:
                    line = line.strip()
                    if line.startswith("export DASHSCOPE_API_KEY="):
                        parts = line.split("=", 1)
                        if len(parts) > 1:
                            key = parts[1].strip().strip('"').strip("'")
                            return key
    # Try reading from .bashrc (legacy)
    bashrc = os.path.expanduser("~/.bashrc")
    if os.path.exists(bashrc):
        with open(bashrc) as f:
            for line in f:
                line = line.strip()
                if line.startswith("export DASHSCOPE_API_KEY="):
                    parts = line.split("=", 1)
                    if len(parts) > 1:
                        key = parts[1].strip().strip('"').strip("'")
                        return key
    return ""

API_KEY = get_api_key()
if not API_KEY:
    print(json.dumps({"error": "DASHSCOPE_API_KEY not found in env or .bashrc"}, ensure_ascii=False))
    sys.exit(1)

prompt = sys.argv[1] if len(sys.argv) > 1 else "一碗香脆酸菜"
output_path = sys.argv[2] if len(sys.argv) > 2 else ""

headers = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json",
    "X-DashScope-Async": "enable",
}

# Submit task
resp = requests.post(
    "https://dashscope.aliyuncs.com/api/v1/services/aigc/text2image/image-synthesis",
    headers=headers,
    json={"model": "wanx2.1-t2i-turbo", "input": {"prompt": prompt}, "parameters": {"size": "1024*1024", "n": 1}},
    timeout=30,
)
if resp.status_code != 200:
    print(json.dumps({"error": f"API error: {resp.status_code} {resp.text[:200]}"}, ensure_ascii=False))
    sys.exit(1)

task_id = resp.json().get("output", {}).get("task_id", "")
if not task_id:
    print(json.dumps({"error": "No task_id returned"}, ensure_ascii=False))
    sys.exit(1)

# Poll
for _ in range(30):
    time.sleep(2)
    sr = requests.get(f"https://dashscope.aliyuncs.com/api/v1/tasks/{task_id}", headers=headers, timeout=10)
    data = sr.json()
    status = data.get("output", {}).get("task_status", "")
    if status == "SUCCEEDED":
        results = data.get("output", {}).get("results", [])
        if results:
            img_url = results[0]["url"]
            img_data = requests.get(img_url, timeout=30).content
            out = output_path or os.path.expanduser(f"~/tongyi_{uuid.uuid4().hex[:8]}.png")
            with open(out, "wb") as f:
                f.write(img_data)
            print(json.dumps({"success": True, "path": out, "size": len(img_data), "url": img_url}, ensure_ascii=False))
            sys.exit(0)
    elif status == "FAILED":
        msg = data.get("output", {}).get("message", "unknown")
        print(json.dumps({"error": f"Task failed: {msg}"}, ensure_ascii=False))
        sys.exit(1)

print(json.dumps({"error": "Timeout"}, ensure_ascii=False))
