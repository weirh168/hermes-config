#!/tmp/browser-use-venv/bin/python3
"""
酸菜 browser-use 包装脚本
=========================
在 Hermes 终端中调用，让 AI 像人一样操控浏览器。

用法:
  python sauerkraut-browser-task.py "任务描述"
  python sauerkraut-browser-task.py "任务描述" --url https://example.com
  python sauerkraut-browser-task.py "任务描述" --steps 10 --output /path/to/save.md

环境变量（从 .env 自动读取）:
  AGNES_API_KEY   — 驱动 LLM
  DEEPSEEK_API_KEY — 备用 LLM
"""

import argparse
import asyncio
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

# ─── 路径常量 ──────────────────────────────────────────────
VENV_SITE = "/tmp/browser-use-venv/lib/python3.11/site-packages"
CHROME_LIBS = "C:/Users/P15/.local/lib/browser-deps/usr/lib/x86_64-linux-gnu"
PROFILE_HOME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FILE = os.path.join(PROFILE_HOME, ".env")

sys.path.insert(0, VENV_SITE)
os.environ["LD_LIBRARY_PATH"] = CHROME_LIBS + ":" + os.environ.get("LD_LIBRARY_PATH", "")
os.environ["BROWSER_USE_DISABLE_EXTENSIONS"] = "1"


# ─── API Key 读取 ───────────────────────────────────────────
def read_env(key_name: str) -> str | None:
    """从 .env 文件中读取指定 key 的值"""
    if not os.path.exists(ENV_FILE):
        return None
    with open(ENV_FILE) as f:
        for line in f:
            line = line.strip()
            if line.startswith(key_name + "="):
                val = line.split("=", 1)[1].strip().strip('"').strip("'")
                return val
    return None


# ─── 浏览器任务执行 ──────────────────────────────────────────
async def run_browser_task(
    task: str,
    llm_model: str,
    llm_base_url: str,
    api_key: str,
    max_steps: int = 10,
) -> dict:
    """
    用 browser-use 执行浏览器任务。

    返回:
        {
            "success": bool,
            "steps": int,
            "output": str,
            "error": str | None,
            "duration_seconds": float
        }
    """
    from browser_use import Agent, Browser
    from browser_use.browser.profile import BrowserProfile
    from browser_use.llm.openai.chat import ChatOpenAI

    llm = ChatOpenAI(
        model=llm_model,
        api_key=api_key,
        base_url=llm_base_url,
        temperature=0.1,
    )

    profile = BrowserProfile(headless=True)
    browser = Browser(browser_profile=profile)
    agent = Agent(task=task, llm=llm, browser=browser, use_vision=False)

    start = time.time()
    try:
        result = await agent.run(max_steps=max_steps)
        elapsed = time.time() - start
        return {
            "success": True,
            "steps": max_steps,
            "output": str(result),
            "error": None,
            "duration_seconds": round(elapsed, 2),
        }
    except Exception as e:
        elapsed = time.time() - start
        return {
            "success": False,
            "steps": max_steps,
            "output": None,
            "error": str(e),
            "duration_seconds": round(elapsed, 2),
        }
    finally:
        await browser.close()


# ─── 保存结果到文件 ──────────────────────────────────────────
def save_result(result: dict, output_path: str | None = None) -> str:
    """将结果保存为 Markdown 文件，返回文件路径"""
    now = datetime.now()
    date_str = now.strftime("%Y%m%d_%H%M%S")

    if output_path:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
    else:
        base = Path(PROFILE_HOME) / "workspace" / "browser-tasks"
        base.mkdir(parents=True, exist_ok=True)
        path = base / f"browser_task_{date_str}.md"

    lines = []
    lines.append(f"# 浏览器任务结果 - {now.strftime('%Y-%m-%d %H:%M:%S')}\n")
    lines.append(f"- **状态**: {'✅ 成功' if result['success'] else '❌ 失败'}")
    lines.append(f"- **耗时**: {result.get('duration_seconds', 'N/A')} 秒")
    lines.append(f"- **步数上限**: {result.get('steps', 'N/A')}")
    if result.get("error"):
        lines.append(f"- **错误**: {result['error']}")
    lines.append("")
    lines.append("## 输出\n")
    lines.append("```")
    lines.append(result.get("output") or "无输出")
    lines.append("```")
    lines.append("")

    content = "\n".join(lines)
    path.write_text(content, encoding="utf-8")
    return str(path)


# ─── 主入口 ──────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(
        description="酸菜浏览器任务 — 让 AI 操控浏览器"
    )
    parser.add_argument("task", help="任务描述，如：打开百度首页告诉我标题")
    parser.add_argument("--url", "-u", help="要访问的 URL（可选，会注入到任务描述中）")
    parser.add_argument("--steps", "-s", type=int, default=10, help="最大步数 (默认: 10)")
    parser.add_argument("--output", "-o", help="结果保存路径 (默认: workspace/browser-tasks/)")
    parser.add_argument("--model", "-m", default="kimi",
                        choices=["kimi", "agnes", "deepseek"],
                        help="驱动模型: kimi(default) / agnes / deepseek")
    parser.add_argument("--json", "-j", action="store_true", help="以 JSON 格式输出结果")

    args = parser.parse_args()

    # 模型别名 → 实际配置 (agnes 为首选)
    MODEL_MAP = {
        "agnes":   {"model": "agnes-2.5-flash",  "key": "AGNES_API_KEY",   "url": "https://apihub.agnes-ai.cn/v1/"},
        "kimi":    {"model": "moonshot-v1-128k", "key": "KIMI_CN_API_KEY",  "url": "https://api.moonshot.cn/v1"},
        "deepseek": {"model": "deepseek-chat",   "key": "DEEPSEEK_API_KEY","url": "https://api.deepseek.com/v1"},
    }

    # 拼接最终任务描述
    task = args.task
    if args.url:
        task = f"访问 {args.url}，然后 {task}"

    # 解析模型配置
    model_cfg = MODEL_MAP.get(args.model, MODEL_MAP["agnes"])
    api_key = read_env(model_cfg["key"])

    if not api_key:
        # 降级：Agnes → Kimi → DeepSeek
        for fallback in ["agnes", "kimi", "deepseek"]:
            cfg = MODEL_MAP[fallback]
            api_key = read_env(cfg["key"])
            if api_key:
                model_cfg = cfg
                break

    if not api_key:
        print(json.dumps({"success": False, "error": "所有 API Key 均不可用"}))
        return

    # 执行
    result = asyncio.run(run_browser_task(
        task=task,
        llm_model=model_cfg["model"],
        llm_base_url=model_cfg["url"],
        api_key=api_key,
        max_steps=args.steps,
    ))

    # 保存
    saved_path = save_result(result, args.output)
    result["saved_to"] = saved_path

    # 输出
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        icon = "✅" if result["success"] else "❌"
        print(f"\n{icon} 浏览器任务完成")
        print(f"   耗时: {result.get('duration_seconds', '?')}s")
        print(f"   文件: {saved_path}")
        if result.get("error"):
            print(f"   错误: {result['error']}")
        else:
            # 摘取前 500 字符的输出做预览
            out = result.get("output", "")
            if out and len(out) > 500:
                out = out[:500] + "..."
            print(f"   输出预览:\n{out}")


if __name__ == "__main__":
    main()
