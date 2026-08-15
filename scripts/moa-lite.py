#!/usr/bin/env python3
"""
MoA-Lite: 多模型多视角推理引擎
DeepSeek + Agnes + Kimi 三模型交叉推理 → 聚合裁决
"""
import json, os, sys, time, urllib.request, urllib.error

# ── 模型配置 ──────────────────────────────────────
MODELS = {
    "deepseek": {
        "url": "https://api.deepseek.com/v1/chat/completions",
        "model": "deepseek-v4-flash",
        "key": os.environ.get("DEEPSEEK_API_KEY", ""),
        "key_env": "~/.hermes/.env", "key_var": "DEEPSEEK_API_KEY",
        "supports_temp": True,
    },
    "agnes": {
        "url": "https://apihub.agnes-ai.cn/v1/chat/completions",
        "model": "agnes-2.5-flash",
        "key": os.environ.get("AGNES_API_KEY", ""),
        "key_env": "~/.hermes/agnes.env", "key_var": "AGNES_API_KEY",
        "supports_temp": True,
    },
    "kimi": {
        "url": "https://api.moonshot.cn/v1/chat/completions",
        "model": "moonshot-v1-auto",
        "key": os.environ.get("KIMI_API_KEY") or os.environ.get("KIMI_CN_API_KEY", ""),
        "key_env": "~/.hermes/.env", "key_var": "KIMI_CN_API_KEY",
        "supports_temp": True,
        "max_tokens": 8192,
    },
    "volc": {
        "url": "https://ark.cn-beijing.volces.com/api/v3/chat/completions",
        "model": "ep-20260701234516-d2ptp",
        "key": os.environ.get("VOLC_API_KEY") or os.environ.get("ARK_API_KEY") or os.environ.get("VOLC_AK", "ark-588fdf8f-83cb-4c47-b55b-6c538ddd7917-d5a7b"),
        "key_env": "~/.hermes/.env", "key_var": "VOLC_API_KEY",
        "supports_temp": True,
    },
}

for name, cfg in MODELS.items():
    if not cfg["key"] or cfg["key"] == "***":
        env_path = os.path.expanduser(cfg["key_env"])
        if os.path.exists(env_path):
            with open(env_path) as f:
                for line in f:
                    if cfg["key_var"] in line and "=" in line:
                        k = line.strip().split("=", 1)[1].strip().strip("'\"")
                        if k and k != "***" and not k.startswith("$"):
                            MODELS[name]["key"] = k
                            break

PERSPECTIVES = [
    {"name": "技术方案", "prompt": "你是一个资深技术架构师。从技术实现角度分析以下问题，给出具体的技术方案、架构设计、技术选型和实现路径。回答要务实、可落地。", "temp": 0.6},
    {"name": "风险评估", "prompt": "你是一个谨慎的风险分析师。从风险和问题角度审视以下问题，识别潜在陷阱、边界情况、兼容性问题和失败场景。指出可能出问题的地方。", "temp": 0.4},
    {"name": "执行策略", "prompt": "你是一个实战型项目经理。从执行落地角度分析以下问题，给出具体操作步骤、优先级排序、时间评估和资源需求。回答要可操作。", "temp": 0.7},
    {"name": "创意思维", "prompt": "你是一个创新顾问。从创新和突破角度思考以下问题，提供非常规思路、跨界灵感和差异化方案。大胆但不失逻辑。", "temp": 0.8},
    {"name": "用户视角", "prompt": "你是一个用户研究员。从最终用户体验角度分析以下问题，考虑可用性、学习成本、情感感受和实际使用场景。", "temp": 0.6},
]

AGG_MODEL_PRIORITY = ["kimi", "deepseek", "agnes"]
TIMEOUT = 60


def call_model(model_cfg, system_prompt, user_query, temperature=0.7):
    key = model_cfg["key"]
    if not key or key == "***":
        return None, "Key未配置"

    msgs = []
    if system_prompt:
        msgs.append({"role": "system", "content": system_prompt})
    if user_query:
        msgs.append({"role": "user", "content": user_query})

    payload = {"model": model_cfg["model"], "messages": msgs}
    payload["max_tokens"] = model_cfg.get("max_tokens", 4096)
    if model_cfg.get("supports_temp", True):
        payload["temperature"] = temperature

    data = json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    headers["Authorization"] = "Bearer " + key
    req = urllib.request.Request(
        model_cfg["url"], data=data,
        headers=headers,
        method="POST"
    )
    try:
        resp = urllib.request.urlopen(req, timeout=TIMEOUT)
        body = json.loads(resp.read().decode("utf-8"))
        msg = body["choices"][0]["message"]
        content = msg.get("content") or msg.get("reasoning_content", "")
        return content, None
    except urllib.error.HTTPError as e:
        detail = e.read().decode()[:200]
        return None, f"HTTP {e.code}: {detail}"
    except Exception as e:
        return None, str(e)


def run(user_query, num_perspectives=None, mix_mode=False):
    if num_perspectives is None:
        num_perspectives = 3
    perspectives = PERSPECTIVES[:num_perspectives]
    start = time.time()

    available = [n for n, c in MODELS.items() if c["key"] and c["key"] != "***"]
    if not available:
        return {"success": False, "error": "无可用模型"}

    print(f"🧠 MoA-Lite: {num_perspectives}视角 | {', '.join(available)}", file=sys.stderr)

    def pick_model(i):
        return available[i % len(available)] if mix_mode else available[0]

    results = []
    for i, p in enumerate(perspectives):
        model_name = pick_model(i)
        cfg = MODELS[model_name]
        print(f"  ├─ {p['name']}({cfg['model']})...", file=sys.stderr)
        resp, err = call_model(cfg, p["prompt"], user_query, p["temp"])
        if resp:
            results.append((p["name"], resp, cfg["model"]))
            print(f"  │  ✅ ({len(resp)}字)", file=sys.stderr)
        else:
            print(f"  │  ❌ {err}", file=sys.stderr)

    if not results:
        return {"success": False, "error": "所有视角均失败", "processing_time": round(time.time() - start, 1)}

    agg_name = next((m for m in AGG_MODEL_PRIORITY if m in available), available[0])
    agg_cfg = MODELS[agg_name]
    print(f"  └─ 聚合({agg_cfg['model']})...", file=sys.stderr)

    ctx = "\n\n---\n\n".join([f"【{n}视角 | {m}】\n{r}" for n, r, m in results])
    prompt = f"""你是最终决策者。综合以下多个角度的分析，给出全面、准确、结构化的最终答案。
不要简单拼接，而是交叉验证、去伪存真、形成统一结论。

原始问题:
{user_query}

多视角分析:
{ctx}

请输出:
1. 核心结论(一句话)
2. 详细分析(分点)
3. 推荐行动方案
4. 潜在风险"""

    final, err = call_model(agg_cfg, "", prompt, temperature=0.3)
    elapsed = round(time.time() - start, 1)

    if not final:
        return {"success": False, "error": f"聚合失败: {err}", "processing_time": elapsed}

    return {
        "success": True,
        "final_response": final,
        "perspectives": [{"name": n, "model": m} for n, _, m in results],
        "aggregator": agg_cfg["model"],
        "models_used": list(dict.fromkeys(m for _, _, m in results)),
        "processing_time": elapsed,
        "mode": "mix" if mix_mode else "single",
    }


if __name__ == "__main__":
    args = sys.argv[1:]
    num_p = 3
    mix = "--mix" in args

    if "--perspectives" in args:
        i = args.index("--perspectives")
        if i + 1 < len(args):
            try: num_p = min(int(args[i+1]), len(PERSPECTIVES))
            except: pass
            args = args[:i] + args[i+2:]
    if "--mix" in args:
        args.remove("--mix")

    q = " ".join(args) if args else (sys.stdin.read().strip() if not sys.stdin.isatty() else "")
    if not q:
        print("用法: moa-lite.py [--perspectives N] [--mix] '问题'", file=sys.stderr); sys.exit(1)

    print(json.dumps(run(q, num_p, mix), ensure_ascii=False, indent=2))
