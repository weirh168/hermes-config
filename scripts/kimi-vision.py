#!/usr/bin/env python3
"""Kimi 视觉识别 — base64 直调，不需要文件上传"""
import os, sys, base64, json, urllib.request

API_KEY = os.environ.get("KIMI_CN_API_KEY", "")
API_URL = "https://api.moonshot.cn/v1/chat/completions"
MODEL = "moonshot-v1-32k-vision-preview"

def analyze_image(image_path: str, question: str = "描述这个图片") -> str:
    """用 Kimi Moonshot 视觉模型分析图片（base64方式）"""
    global API_KEY
    if not API_KEY:
        env_path = os.path.expanduser("~/.hermes/.env")
        with open(env_path) as f:
            for line in f:
                if line.startswith("KIMI_CN_API_KEY") and "=" in line:
                    API_KEY = line.split("=", 1)[1].strip().strip('"')
                    break

    # 读图片转 base64
    with open(image_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    
    ext = os.path.splitext(image_path)[1].lower()
    mime = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
            ".gif": "image/gif", ".webp": "image/webp", ".bmp": "image/bmp"}.get(ext, "image/jpeg")
    
    payload = json.dumps({
        "model": MODEL,
        "messages": [{
            "role": "user",
            "content": [
                {"type": "text", "text": question},
                {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}}
            ]
        }],
        "temperature": 0.3,
        "max_tokens": 500,
    })

    req = urllib.request.Request(
        API_URL, data=payload.encode(),
        headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read())["choices"][0]["message"]["content"]

if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "C:/Users/P15/AppData/Local/hermes/cache/images/img_4c871d8492ea.jpg"
    q = sys.argv[2] if len(sys.argv) > 2 else "这个截图是什么内容？描述一下画面"
    result = analyze_image(path, q)
    print(result)
