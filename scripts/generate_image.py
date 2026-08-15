#!/usr/bin/env python3
"""
统一生图脚本 — 豆包 Seedream 5.0 Pro（火山引擎）
用法:
  python generate_image.py "prompt" /path/to/output.png [size]
  python generate_image.py --batch prompts.json
"""
import json, requests, os, sys

KEY = ""
for env_path in ["C:/Users/P15/AppData/Local/hermes/doubao.env", "C:/Users/P15/.env"]:
    if os.path.exists(env_path):
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if line.startswith("DOUBAO_API_KEY="):
                    KEY = line.split("=", 1)[1].strip('"').strip("'")
                    break
    if KEY:
        break

if not KEY:
    print("ERROR: 找不到 DOUBAO_API_KEY"); sys.exit(1)

API_URL = "https://ark.cn-beijing.volces.com/api/v3/images/generations"
MODEL = "doubao-seedream-5-0-pro-260628"
headers = {"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"}

def generate(prompt, output_path, size="1024x1536"):
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    try:
        r = requests.post(API_URL, headers=headers, json={
            "model": MODEL, "prompt": prompt, "n": 1, "size": size
        }, timeout=120)
        data = r.json()
        if r.status_code == 200 and "data" in data:
            img_r = requests.get(data["data"][0]["url"], timeout=60)
            with open(output_path, "wb") as f:
                f.write(img_r.content)
            print(f"OK ({os.path.getsize(output_path)//1024}KB)")
            # 自动去除水印
            try:
                wm_script = os.path.join(os.path.dirname(__file__), "remove_watermark.py")
                import subprocess
                result = subprocess.run(["python3", wm_script, output_path, output_path],
                                       capture_output=True, timeout=15, text=True)
                # 如果去水印后变为.jpg，删除原.png
                if result.returncode == 0 and output_path.endswith('.png'):
                    jpg_path = output_path.rsplit('.', 1)[0] + '.jpg'
                    if os.path.exists(jpg_path):
                        os.remove(output_path)
            except Exception:
                pass  # 去水印失败不影响主流程
            return True
        else:
            print(f"FAIL: {data.get('error',{}).get('message', r.text)}")
            return False
    except Exception as e:
        print(f"ERROR: {e}"); return False

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    if sys.argv[1] == "--batch":
        with open(sys.argv[2]) as f:
            for t in json.load(f):
                generate(t["prompt"], t["output"], t.get("size","1024x1536"))
    else:
        generate(sys.argv[1], sys.argv[2] if len(sys.argv)>2 else "output.png",
                 sys.argv[3] if len(sys.argv)>3 else "1024x1536")
