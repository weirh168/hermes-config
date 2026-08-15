#!/usr/bin/env python3
"""通义万相文生图 — 一键生成"""
import os, sys, json, time, requests, base64

DASHSCOPE_KEY_FILE = os.path.expanduser("~/.hermes/dashscope.env")

def get_key():
    with open(DASHSCOPE_KEY_FILE) as f:
        for line in f:
            if line.startswith("export DASHSCOPE_API_KEY"):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit("❌ dashscope.env 中未找到 API Key")

def generate(prompt, size="1024*1024", output="wanx_output.png"):
    key = get_key()
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}

    # 提交任务
    r = requests.post(
        "https://dashscope.aliyuncs.com/api/v1/services/aigc/text2image/image-synthesis",
        headers={**headers, "X-DashScope-Async": "enable"},
        json={"model": "wanx-v1", "input": {"prompt": prompt}, "parameters": {"size": size, "n": 1}},
        timeout=30
    )
    data = r.json()
    task_id = data.get("output", {}).get("task_id", "")
    if not task_id:
        print(f"❌ 提交失败: {json.dumps(data, ensure_ascii=False)}")
        return None

    print(f"⏳ 任务已提交: {task_id}")

    # 轮询结果
    for i in range(20):
        time.sleep(3)
        r = requests.get(f"https://dashscope.aliyuncs.com/api/v1/tasks/{task_id}",
                         headers=headers, timeout=15)
        data = r.json()
        status = data.get("output", {}).get("task_status", "")
        print(f"  [{i+1}] {status}")
        if status == "SUCCEEDED":
            url = data.get("output", {}).get("results", [{}])[0].get("url", "")
            if url:
                img = requests.get(url, timeout=30).content
                with open(output, "wb") as f: f.write(img)
                print(f"✅ 图片已保存: {output} ({len(img)//1024}KB)")
                return output
            break
        elif status == "FAILED":
            print(f"❌ 失败: {data.get('output', {}).get('message', '')}")
            return None
    return None

if __name__ == "__main__":
    prompt = " ".join(sys.argv[1:]) or "一只红苹果，白色背景"
    out = sys.argv[sys.argv.index("-o") + 1] if "-o" in sys.argv else "wanx_output.png"
    generate(prompt, output=out)
