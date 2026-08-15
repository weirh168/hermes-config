#!/usr/bin/env python3
"""
MetaSkill Workflow Runner — 确定性工作流执行器
读 YAML → 构建依赖图 → 按序执行 → 强制校验

用法:
  python3 workflow-runner.py sauerkraut-article
  python3 workflow-runner.py fengshui-article
  python3 workflow-runner.py sauerkraut-article topic='我的酸菜怎么火'
"""

import sys, os, re, json, yaml, subprocess, time, pathlib
from pathlib import Path
from datetime import datetime
from string import Template
import shlex

def slugify(text: str, max_len: int = 60) -> str:
    """中文文本转安全文件名：去特殊字符，截断"""
    # 去掉引号（ASCII + 中文全角）、括号、问号等特殊字符
    safe = re.sub(r'[\\/*?:"<>|\'\"\u201c\u201d\u2018\u2019\u300c\u300d\u300e\u300f（）()【】\[\]！!？?，,。.、\s\u3000]+', '_', text)
    # 去头尾下划线，合并连续下划线
    safe = re.sub(r'_+', '_', safe).strip('_')
    # 取前 max_len 字符
    return safe[:max_len].rstrip('_')

WORKFLOWS_DIR = Path(os.path.expanduser("~/.hermes/workflows"))
OUTPUT_DIR = Path(os.path.expanduser("~/.hermes/workflow-outputs"))
LOG_FILE = OUTPUT_DIR / "workflow-runner.log"

# ============ API 调用 ============
# 使用 OpenAI 兼容接口调 Agnes/DeepSeek
AGNES_BASE = "https://apihub.agnes-ai.cn/v1"
AGNES_KEY = os.environ.get("AGNES_API_KEY", "")

# DeepSeek 从 deepseek.env 读取
import pathlib
_deepseek_env = pathlib.Path.home() / ".hermes" / "deepseek.env"
DEEPSEEK_KEY = os.environ.get("DEEPSEEK_API_KEY", "")
if not DEEPSEEK_KEY and _deepseek_env.exists():
    for _line in _deepseek_env.read_text().split("\n"):
        if "DEEPSEEK_API_KEY" in _line and "=" in _line:
            _key = _line.split("=", 1)[1].strip().strip('"').strip("'")
            if _key:
                DEEPSEEK_KEY = _key
                break

DEEPSEEK_BASE = "https://api.deepseek.com"

def call_llm(model: str, prompt: str, system: str = "") -> str:
    """调用 LLM，支持重试+模型降级"""
    # 模型配置：优先级排列
    model_chain = [
        ("agnes", AGNES_BASE, AGNES_KEY, "agnes-2.5-flash"),
        ("deepseek", DEEPSEEK_BASE, DEEPSEEK_KEY, "deepseek-v4-flash"),
    ]

    # 根据请求的 model 决定调用链起始位置
    if model.startswith("deepseek"):
        model_chain = model_chain[1:]  # 只用 DeepSeek
    elif model.startswith("agnes"):
        model_chain = model_chain  # 全部

    for provider_name, base, key, model_name in model_chain:
        if not key:
            continue
        for attempt in range(3):
            try:
                import urllib.request
                headers = {
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {key}"
                }
                messages = []
                if system:
                    messages.append({"role": "system", "content": system})
                messages.append({"role": "user", "content": prompt})

                data = json.dumps({
                    "model": model_name,
                    "messages": messages,
                    "temperature": 0.7,
                    "max_tokens": 4096
                }).encode()

                req = urllib.request.Request(
                    f"{base}/chat/completions",
                    data=data,
                    headers=headers,
                    method="POST"
                )

                with urllib.request.urlopen(req, timeout=120) as resp:
                    result = json.loads(resp.read())
                    content = result["choices"][0]["message"]["content"]
                    return content
            except Exception as e:
                if attempt < 2:
                    import time
                    time.sleep(2 ** attempt)
                    continue
                # 尝试下一个 provider
                break

    return f"[LLM ERROR] All providers failed for model={model}"

# ============ 变量插值 ============
def interpolate(text: str, context: dict) -> str:
    """替换 {{key}} 占位符"""
    def replacer(m):
        key = m.group(1).strip()
        # 支持 steps.step_id.output 语法
        if key.startswith("steps."):
            parts = key.split(".")
            step_id = parts[1]
            field = parts[2] if len(parts) > 2 else "output"
            val = context.get("steps", {}).get(step_id, {}).get(field, "")
            # 安全转换为字符串
            if isinstance(val, list):
                return "\n".join(str(v) for v in val)
            if isinstance(val, dict):
                return json.dumps(val, ensure_ascii=False)
            return str(val) if val else ""
        # 顶层变量
        if key in context.get("vars", {}):
            return str(context["vars"][key])
        # 会话变量
        if key in context:
            return str(context[key])
        return ""
    return re.sub(r"\{\{(.+?)\}\}", replacer, text)


# ============ 执行器 ============
class WorkflowRunner:
    def __init__(self, workflow_name: str, overrides: dict = None):
        self.workflow_name = workflow_name
        self.overrides = overrides or {}
        self.steps_output = {}  # step_id -> {output, ...}
        self.session_key = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.aborted = False

        # 加载 YAML
        yaml_path = WORKFLOWS_DIR / f"{workflow_name}.yaml"
        if not yaml_path.exists():
            raise FileNotFoundError(f"Workflow not found: {yaml_path}")
        with open(yaml_path) as f:
            self.config = yaml.safe_load(f)

        # 准备输出目录
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    def _context(self) -> dict:
        """当前上下文（含所有步骤输出 + meta）"""
        ctx = {
            "steps": self.steps_output,
            "vars": self.config.get("vars", {}),
            "session_key": self.session_key,
        }
        # 注入 topic_slug 到顶层方便使用
        meta = self.steps_output.get("_meta", {})
        if "topic_slug" in meta:
            ctx["topic_slug"] = meta["topic_slug"]
        return ctx

    def _log(self, msg: str):
        ts = datetime.now().strftime("%H:%M:%S")
        line = f"[{ts}] [{self.workflow_name}] {msg}"
        print(line)
        with open(LOG_FILE, "a") as f:
            f.write(line + "\n")

    def _resolve_step(self, step: dict) -> dict:
        """解析步骤配置中的模板变量"""
        resolved = dict(step)
        for key in ["prompt", "context", "command", "output_to_file"]:
            if key in resolved and isinstance(resolved[key], str):
                resolved[key] = interpolate(resolved[key], self._context())
        return resolved

    def _execute_agent_step(self, step: dict) -> str:
        """执行 agent 步骤：调 LLM"""
        config = self._resolve_step(step)
        prompt = config.get("prompt", "")
        context = config.get("context", "")
        system = config.get("system", "")
        model = config.get("model", "agnes-2.5-flash")

        # 组合完整 prompt
        full_prompt = prompt
        if context:
            full_prompt = f"{context}\n\n---\n\n{prompt}"

        self._log(f"  → 调 {model}...")
        result = call_llm(model, full_prompt, system)
        self._log(f"  → 返回 {len(result)} 字符")

        # 写入文件（如果指定）
        file_path = config.get("output_to_file", "")
        if file_path:
            file_path = interpolate(file_path, self._context())
            Path(file_path).parent.mkdir(parents=True, exist_ok=True)
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(result)
                f.flush()
                os.fsync(f.fileno())
            self._log(f"  → 已写入 {os.path.getsize(file_path)} bytes → {file_path}")
            # WSL/Windows 文件系统需要让写操作落盘
            import time
            time.sleep(0.5)

        # 校验
        validate = config.get("validate", "")
        if validate and "输出至少包含" in validate:
            lines = [l for l in result.strip().split("\n") if l.strip()]
            count = sum(1 for l in lines if re.match(r"^\d+[.、)]", l.strip()))
            if count < 3:
                self._log(f"  ⚠ 校验警告: 期望≥3项, 仅检测到{count}项")

        return result

    def _execute_tool_step(self, step: dict) -> str:
        """执行 tool 步骤：跑脚本"""
        config = self._resolve_step(step)
        command = config.get("command", "")
        validate_codes = config.get("validate_exit_code", [0])
        # 支持单个值或逗号分隔列表
        if isinstance(validate_codes, (int, float)):
            validate_codes = [int(validate_codes)]
        elif isinstance(validate_codes, str):
            validate_codes = [int(c.strip()) for c in validate_codes.split(",") if c.strip()]
        else:
            validate_codes = list(validate_codes)

        # 变量插值（command 已插值，再确保一次）
        command = interpolate(command, self._context())

        self._log(f"  → 执行: {command}")
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=300
        )

        output = result.stdout.strip()
        error = result.stderr.strip()

        self._log(f"  → rc={result.returncode}, stdout={len(output)}, stderr={len(error)}")

        if result.returncode not in validate_codes:
            err_msg = f"  ✗ 退出码 {result.returncode} (期望 {validate_codes})"
            if output:
                err_msg += f"\n  stdout: {output[:300]}"
            if error:
                err_msg += f"\n  stderr: {error[:300]}"
            self._log(err_msg)
            return f"[TOOL ERROR] exit_code={result.returncode}\n{output}\n{error}"
        else:
            self._log(f"  → 成功 ({len(output)} bytes)")

        # 如果 command 中有 output path，尝试提取
        return output or f"[done] exit_code={result.returncode}"

    def _execute_user_confirm_step(self, step: dict) -> str:
        """用户确认步骤：打印提示，读用户输入"""
        config = self._resolve_step(step)
        prompt = config.get("prompt", "")

        print("\n" + "=" * 60)
        print("【用户确认】")
        print(prompt)
        print("=" * 60)

        # 从命令行参数获取
        override = self.overrides.get("topic", "")
        if override:
            self._log(f"  → 使用命令行覆盖: {override}")
            return override

        # 等待用户输入
        try:
            user_input = input("\n请输入选题（或 Enter 用第一个）: ").strip()
            if user_input:
                return user_input
        except (EOFError, KeyboardInterrupt):
            pass

        # 默认取第一个
        topic_list = self.steps_output.get("topic_selection", {}).get("output", "")
        first_topic = ""
        for line in topic_list.split("\n"):
            m = re.match(r"^\d+[.、)]\s*(.+)", line.strip())
            if m:
                first_topic = m.group(1)
                break
        self._log(f"  → 默认使用: {first_topic or '系统默认选题'}")
        return first_topic or "默认选题"

    def run(self):
        """执行完整工作流"""
        self._log(f"🚀 启动工作流: {self.workflow_name}")
        self._log(f"   输出目录: {OUTPUT_DIR}")

        steps = self.config.get("steps", [])
        executed = set()

        # 构建依赖图 + 拓扑排序
        def get_deps(step):
            return set(step.get("depends_on", []))

        # 简单拓扑排序
        remaining = {s["id"]: s for s in steps}
        order = []
        while remaining:
            ready = [sid for sid, s in remaining.items()
                     if get_deps(s).issubset(executed)]
            if not ready:
                self._log(f"  ✗ 依赖循环或缺失: {list(remaining.keys())}")
                self.aborted = True
                break
            for sid in ready:
                order.append(remaining.pop(sid))
                executed.add(sid)

        # 按序执行
        for step in order:
            if self.aborted:
                break

            sid = step["id"]
            kind = step["kind"]
            self._log(f"\n▶ [{sid}] ({kind})")

            try:
                if kind == "agent":
                    result = self._execute_agent_step(step)
                elif kind == "tool":
                    result = self._execute_tool_step(step)
                elif kind == "user_confirm":
                    result = self._execute_user_confirm_step(step)
                else:
                    result = f"[UNKNOWN STEP TYPE: {kind}]"
                    self._log(f"  ✗ {result}")

                self.steps_output[sid] = {"output": result}
                executed.add(sid)

                # 如果是 confirm_topic，自动生成 topic_slug
                if sid == "confirm_topic":
                    topic_slug = slugify(result)
                    self.steps_output["_meta"] = {"topic_slug": topic_slug}
                    self._log(f"  → topic_slug: {topic_slug}")

                # 检查 tool 错误
                if isinstance(result, str) and result.startswith("[TOOL ERROR]"):
                    self._log(f"  ✗ 步骤 {sid} 失败，终止工作流")
                    self.aborted = True

            except Exception as e:
                self._log(f"  ✗ 步骤 {sid} 异常: {e}")
                self.steps_output[sid] = {"output": f"[ERROR] {e}"}
                self.aborted = True

        # 总结
        success = not self.aborted
        self._log("\n" + "=" * 50)
        if success:
            self._log(f"✅ 工作流完成: {self.workflow_name}")
        else:
            self._log(f"❌ 工作流中止: {self.workflow_name}")

        # 输出结果
        result = {
            "workflow": self.workflow_name,
            "success": success,
            "session_key": self.session_key,
            "timestamp": datetime.now().isoformat(),
            "steps": {sid: {"output": data.get("output", "")[:200]}
                      for sid, data in self.steps_output.items()}
        }

        result_path = OUTPUT_DIR / f"{self.workflow_name}_{self.session_key}.json"
        with open(result_path, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        self._log(f"   结果保存: {result_path}")

        return result


# ============ 入口 ============
if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="MetaSkill Workflow Runner")
    parser.add_argument("workflow", help="Workflow name (without .yaml)")
    parser.add_argument("overrides", nargs="*", help="变量覆盖 key=value")
    args = parser.parse_args()

    overrides = {}
    for ov in args.overrides:
        if "=" in ov:
            k, v = ov.split("=", 1)
            overrides[k.strip()] = v.strip()

    runner = WorkflowRunner(args.workflow, overrides)
    result = runner.run()

    if result["success"]:
        print(f"\n✅ 完成！结果文件: {OUTPUT_DIR / f'{args.workflow}_{runner.session_key}.json'}")
    else:
        print(f"\n❌ 未完成，出错步骤已标记。")
        sys.exit(1)
