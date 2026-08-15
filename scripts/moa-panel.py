#!/usr/bin/env python3
"""MOA 三模型并行推理面板 — DeepSeek + Qwen + Kimi 同时分析"""
import asyncio, json, time, sys, os

# ── 模型配置 ──
MODELS = {
    "DeepSeek V4": {
        "url": "https://api.deepseek.com/v1/chat/completions",
        "key": "sk-7ce75c2a9b88466da92499905dad6848",
        "model": "deepseek-chat",
    },
    "通义千问 Qwen-Plus": {
        "url": "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
        "key": "sk-ws-H.REHYMEE.lS6h.MEYCIQCyz-YkIxMAcmZKehxKziYOT2WSW2rMtMkkeA0br3_BIgIhAIYjGeGGmNAPAiPOcsR4FgsvpgJ2NNx93_Cj4z3o7CRh",
        "model": "qwen-plus",
    },
    "Kimi Moonshot": {
        "url": "https://api.moonshot.cn/v1/chat/completions",
        "key": "sk-NWJ6QC1mgM6OenyCGqhMFoYptrdW2F8SfWZNsaxJP9cLSNsw",
        "model": "moonshot-v1-128k",
    },
}

async def call_model(name, cfg, prompt, max_tokens=800):
    start = time.time()
    payload = json.dumps({
        "model": cfg["model"],
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens, "temperature": 0.3
    })
    proc = await asyncio.create_subprocess_exec(
        "curl", "-s", cfg["url"],
        "-H", "Content-Type: application/json",
        "-H", f"Authorization: Bearer {cfg['key']}",
        "-d", payload,
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
    )
    stdout, _ = await proc.communicate()
    elapsed = time.time() - start
    try:
        data = json.loads(stdout)
        if "choices" in data:
            content = data["choices"][0]["message"]["content"]
            tokens = data.get("usage", {}).get("total_tokens", "?")
            return {"name": name, "content": content, "time": elapsed, "tokens": tokens, "ok": True}
        else:
            return {"name": name, "content": f"API ERROR: {json.dumps(data, ensure_ascii=False)[:300]}", "time": elapsed, "tokens": 0, "ok": False}
    except Exception as e:
        return {"name": name, "content": f"PARSE ERROR: {e}", "time": elapsed, "tokens": 0, "ok": False}

async def panel(prompt, max_tokens=800):
    print(f"🚀 三模型并行启动...\n")
    tasks = [call_model(name, cfg, prompt, max_tokens) for name, cfg in MODELS.items()]
    results = await asyncio.gather(*tasks)
    
    ok_count = sum(1 for r in results if r["ok"])
    total_time = max(r["time"] for r in results)
    
    for i, r in enumerate(results):
        status = "✅" if r["ok"] else "❌"
        print(f"{'='*60}")
        print(f"【{i+1}】{status} {r['name']}  |  {r['time']:.1f}s  |  {r['tokens']} tokens")
        print(f"{'='*60}")
        print(r['content'][:2000])
        print()
    
    print(f"{'='*60}")
    print(f"📊 汇总：{ok_count}/3 成功 | 总耗时 {total_time:.1f}s")
    
    return results

if __name__ == "__main__":
    prompt = sys.argv[1] if len(sys.argv) > 1 else sys.stdin.read().strip()
    if not prompt:
        print("用法: python3 moa-panel.py '你的问题'")
        sys.exit(1)
    asyncio.run(panel(prompt))
