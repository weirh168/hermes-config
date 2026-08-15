#!/usr/bin/env python3
"""Agnes AI Image Generation via Agnes-Image-2.1-Flash (urllib version, no pip needed)"""
import sys, json, os, time, uuid, urllib.request, urllib.error

# Load API key
key = os.environ.get("AGNES_API_KEY", "")
if not key:
    env_file = os.path.expanduser("~/.hermes/agnes.env")
    if os.path.exists(env_file):
        with open(env_file) as f:
            for line in f:
                if "AGNES_API_KEY" in line and "=" in line:
                    parts = line.split("=", 1)
                    if len(parts) > 1:
                        key = parts[1].strip().strip('"').strip("'")

if not key or key == "***":
    print(json.dumps({"error": "AGNES_API_KEY not found"}, ensure_ascii=False))
    sys.exit(1)

prompt = sys.argv[1] if len(sys.argv) > 1 else "一碗香脆酸菜"
output_path = sys.argv[2] if len(sys.argv) > 2 else ""
size = sys.argv[3] if len(sys.argv) > 3 else "1024x1024"

data = json.dumps({"model": "agnes-image-2.1-flash", "prompt": prompt, "n": 1, "size": size}).encode()
req = urllib.request.Request(
    "https://apihub.agnes-ai.cn/v1/images/generations",
    data=data,
    headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
)

try:
    with urllib.request.urlopen(req, timeout=60) as resp:
        resp_json = json.loads(resp.read().decode())
except urllib.error.HTTPError as e:
    err_text = e.read().decode()[:300]
    print(json.dumps({"error": f"API error {e.code}: {err_text}"}, ensure_ascii=False))
    sys.exit(1)

imgs = resp_json.get("data", [])
if not imgs or not imgs[0].get("url"):
    print(json.dumps({"error": "No image in response"}, ensure_ascii=False))
    sys.exit(1)

img_url = imgs[0]["url"]
img_req = urllib.request.Request(img_url, headers={"User-Agent": "Mozilla/5.0"})
with urllib.request.urlopen(img_req, timeout=60) as img_resp:
    img_data = img_resp.read()

out = output_path or os.path.expanduser(f"~/agnes_img_{uuid.uuid4().hex[:8]}.png")
with open(out, "wb") as f:
    f.write(img_data)
print(json.dumps({"success": True, "path": out, "size": len(img_data), "url": img_url}, ensure_ascii=False))
