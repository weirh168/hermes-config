#!/usr/bin/env python3
"""
通义万相图片生成 — 风水文章自动配图
当本地图库找不到匹配图片时，根据文章主题AI生成
"""
import json, urllib.request, os, sys, time, hashlib
from pathlib import Path

# DashScope API
API_KEY = os.environ.get("DASHSCOPE_API_KEY", "")
BASE_URL = "https://dashscope.aliyuncs.com/api/v1/services/aigc/text2image/image-synthesis"
OUTPUT = "F:/风水/采集图片/ai_generated"

STYLES = {
    "风水": "Chinese traditional fengshui illustration, clean layout, educational diagram style, ink wash painting aesthetic, warm earthy tones, simple line art",
    "现代": "Modern interior design photography, natural lighting, minimalist Chinese style, warm wood tones, professional architectural photography",
    "古建": "Traditional Chinese architecture, ink painting style, mountain landscape, ancient buildings, misty atmosphere",
    "图解": "Clean infographic style, fengshui diagram, clear labels, educational illustration, minimalist design",
}

def generate(prompt, style="风水", size="1024*1024"):
    """调用通义万相生成图片"""
    full_prompt = f"{prompt}, {STYLES.get(style, STYLES['风水'])}"
    
    payload = {
        "model": "wanx2.1-t2i-turbo",
        "input": {"prompt": full_prompt},
        "parameters": {"size": size, "n": 1}
    }
    
    req = urllib.request.Request(
        BASE_URL,
        data=json.dumps(payload).encode(),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {API_KEY}",
            "X-DashScope-Async": "enable"
        },
        method="POST"
    )
    
    with urllib.request.urlopen(req, timeout=60) as resp:
        result = json.loads(resp.read())
    
    # Get task ID and poll for result
    task_id = result["output"]["task_id"]
    return poll_task(task_id)

def poll_task(task_id):
    """轮询异步任务结果"""
    url = f"https://dashscope.aliyuncs.com/api/v1/tasks/{task_id}"
    
    for _ in range(30):
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {API_KEY}"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            result = json.loads(resp.read())
        
        status = result["output"]["task_status"]
        if status == "SUCCEEDED":
            return result["output"]["results"][0]["url"]
        elif status == "FAILED":
            raise RuntimeError(f"生成失败: {result}")
        
        time.sleep(2)
    
    raise TimeoutError("生成超时")

def download_image(url, save_dir):
    """下载图片到本地"""
    os.makedirs(save_dir, exist_ok=True)
    data = urllib.request.urlopen(url).read()
    h = hashlib.md5(data).hexdigest()[:12]
    path = os.path.join(save_dir, f"ai_{h}.png")
    with open(path, 'wb') as f:
        f.write(data)
    return path

def generate_for_article(topic, count=4):
    """为文章主题生成配图"""
    if not API_KEY:
        print("❌ DASHSCOPE_API_KEY 未设置")
        return []
    
    os.makedirs(OUTPUT, exist_ok=True)
    prompts = [
        f"{topic}风水布局示意图，传统中国风水图解，简洁标注",
        f"{topic}实际场景照片，现代中式风格，自然光",
        f"{topic}建筑外观，山水环境，传统建筑",
        f"{topic}室内细节图，温馨氛围，中式装饰",
    ]
    
    results = []
    for i, prompt in enumerate(prompts[:count]):
        style = "风水" if i == 0 else ("现代" if i == 1 else ("古建" if i == 2 else "图解"))
        print(f"  [{i+1}/{count}] {style}: {prompt[:40]}...")
        try:
            url = generate(prompt, style)
            path = download_image(url, OUTPUT)
            results.append(path)
            print(f"    ✅ {os.path.basename(path)}")
        except Exception as e:
            print(f"    ❌ {e}")
        time.sleep(1)
    
    return results

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python tongyi_image.py <主题> [数量]")
        sys.exit(1)
    
    topic = sys.argv[1]
    count = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    results = generate_for_article(topic, count)
    print(f"\n生成 {len(results)} 张 → {OUTPUT}")
