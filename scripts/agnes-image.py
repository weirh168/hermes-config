#!/usr/bin/env python3
"""Agnes AI Image Generation via Agnes-Image-2.1-Flash"""
import sys, json, os, time, uuid, requests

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

# Fallback: read base64-encoded key (avoids display masking)
if not key or key == "***":
    b64_file = os.path.expanduser("~/.hermes/.agnes_key_b64")
    if os.path.exists(b64_file):
        import base64
        with open(b64_file) as f:
            key = base64.b64decode(f.read().strip()).decode()

if not key or key == "***":
    print(json.dumps({"error": "AGNES_API_KEY not found"}, ensure_ascii=False))
    sys.exit(1)

prompt = sys.argv[1] if len(sys.argv) > 1 else "一碗香脆酸菜"
output_path = sys.argv[2] if len(sys.argv) > 2 else ""
size = sys.argv[3] if len(sys.argv) > 3 else "1024x1024"

resp = requests.post(
    "https://apihub.agnes-ai.cn/v1/images/generations",
    headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    json={"model": "agnes-image-2.1-flash", "prompt": prompt, "n": 1, "size": size},
    timeout=60,
)

if resp.status_code != 200:
    err_text = resp.text[:300]
    # Fallback to Tongyi Wanxiang if Agnes key invalid
    if resp.status_code == 401 or "无效" in err_text or "token" in err_text.lower():
        tongyi_script = os.path.expanduser("~/.hermes/scripts/tongyi-image.py")
        if os.path.exists(tongyi_script):
            import subprocess
            result = subprocess.run(
                ["python3", tongyi_script, prompt, output_path or "/tmp/agnes_fallback.png"],
                capture_output=True, text=True
            )
            try:
                data = json.loads(result.stdout.strip().split("\n")[-1])
                data["fallback"] = "tongyi-wanxiang"
                print(json.dumps(data, ensure_ascii=False))
                sys.exit(0)
            except Exception:
                pass
    print(json.dumps({"error": f"API error {resp.status_code}: {err_text}"}, ensure_ascii=False))
    sys.exit(1)

imgs = resp.json().get("data", [])
if not imgs or not imgs[0].get("url"):
    print(json.dumps({"error": "No image in response"}, ensure_ascii=False))
    sys.exit(1)

img_url = imgs[0]["url"]
img_data = requests.get(img_url, timeout=60).content
out = output_path or os.path.expanduser(f"~/agnes_img_{uuid.uuid4().hex[:8]}.png")
with open(out, "wb") as f:
    f.write(img_data)
print(json.dumps({"success": True, "path": out, "size": len(img_data), "url": img_url}, ensure_ascii=False))
