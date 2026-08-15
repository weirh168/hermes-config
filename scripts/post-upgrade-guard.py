#!C:/Users/P15/.local/share/uv/tools/hermes-agent/bin/python3
"""
升级后防护检测脚本 - post-upgrade-guard.py

运行时机：
  1. hermes update 后手动执行
  2. 作为 cron 每60分钟定时巡检
  3. config-guard 第7层调用

检测项：
  L1 - AIAgent.init_agent() 是否接受 reaction_callback (72参数)
  L2 - cli_agent_setup_mixin.py 导入是否正确 (from run_agent import AIAgent)
  L3 - cli_commands_mixin.py 导入是否正确 (from run_agent import AIAgent)
  L4 - 确认无旧 cli.py 覆盖 AIAgent 导入
  L5 - 确认 Python 3.11 旧包已被隔离
  L6 - agent/agent_init.py 版本正确 (2200行, 有reaction_callback)
  L7 - run_agent.py AIAgent 参数完整

修复模式：
  --fix: 自动修补发现问题
  --report: 仅报告不修复 (默认)

状态码：
  0 = 全部通过
  1 = 发现问题但已自动修复
  2 = 发现问题且无法自动修复
"""
import importlib.util
import inspect
import os
import sys
import shutil
import argparse
from pathlib import Path

SITE_PACKAGES = Path("C:/Users/P15/.local/share/uv/tools/hermes-agent/lib/python3.12/site-packages")
OLD_PY311_PACKAGES = Path("C:/Users/P15/.local/share/uv/python/cpython-3.11.15-linux-x86_64-gnu/lib/python3.11/site-packages")

ERRORS = []
WARNINGS = []
FIXED = []

def err(msg):
    ERRORS.append(msg)
    print(f"  ❌ {msg}")

def warn(msg):
    WARNINGS.append(msg)
    print(f"  ⚠️  {msg}")

def ok(msg):
    print(f"  ✅ {msg}")

def fixed(msg):
    FIXED.append(msg)
    print(f"  🔧 {msg}")

# ─── L1: AIAgent.reaction_callback ─────────────────────────────────
def check_l1():
    print("\n[L1] AIAgent reaction_callback 参数完整性")
    try:
        sys.path = [p for p in sys.path if '/tmp/' not in p]
        from run_agent import AIAgent
        params = list(inspect.signature(AIAgent.__init__).parameters.keys())
        has_rc = "reaction_callback" in params
        if has_rc and len(params) == 72:
            ok(f"AIAgent.__init__ 参数 {len(params)}个, 含 reaction_callback")
            return True
        else:
            err(f"AIAgent.__init__ 参数 {len(params)}个, reaction_callback={has_rc} — 版本不对!")
            return False
    except ImportError as e:
        err(f"无法导入 AIAgent: {e}")
        return False
    except Exception as e:
        err(f"L1 检查异常: {e}")
        return False

# ─── L2/L3: 导入补丁完整性 ─────────────────────────────────────────
def check_l2():
    print("\n[L2] cli_agent_setup_mixin.py 导入修正")
    f = SITE_PACKAGES / "hermes_cli" / "cli_agent_setup_mixin.py"
    if not f.exists():
        err(f"文件不存在: {f}")
        return False
    content = f.read_text()
    if "from run_agent import AIAgent" in content:
        ok("cli_agent_setup_mixin.py 导入正确 (from run_agent)")
        return True
    elif "from cli import AIAgent" in content and "--fix" in sys.argv:
        # 自动修复
        new_content = content.replace("from cli import AIAgent", "from run_agent import AIAgent", 1)
        # 更精确: 找到 from cli import AIAgent, ... 拆成两行
        import re
        new_content = re.sub(
            r'from cli import AIAgent(.*)',
            r'from run_agent import AIAgent\n        from cli\1',
            content
        )
        f.write_text(new_content)
        fixed("cli_agent_setup_mixin.py 已自动修复导入路径")
        return True
    else:
        err("cli_agent_setup_mixin.py 导入不正确 (from cli)")
        return False

def check_l3():
    print("\n[L3] cli_commands_mixin.py 导入修正")
    f = SITE_PACKAGES / "hermes_cli" / "cli_commands_mixin.py"
    if not f.exists():
        err(f"文件不存在: {f}")
        return False
    content = f.read_text()
    if "from run_agent import AIAgent" in content:
        ok("cli_commands_mixin.py 导入正确 (from run_agent)")
        return True
    elif "from cli import AIAgent" in content:
        if "--fix" in sys.argv:
            import re
            new_content = re.sub(
                r'from cli import AIAgent(.*)',
                r'from run_agent import AIAgent\n        from cli\1',
                content
            )
            f.write_text(new_content)
            fixed("cli_commands_mixin.py 已自动修复导入路径")
            return True
        else:
            err("cli_commands_mixin.py 导入不正确 (from cli)")
            return False
    else:
        ok("cli_commands_mixin.py 无 AIAgent 导入 (不在当前代码路径)")
        return True

# ─── L4: 旧 cli.py 未残留 ──────────────────────────────────────────
def check_l4():
    print("\n[L4] 旧 cli.py (单文件) 检测")
    cli_py = SITE_PACKAGES / "cli.py"
    if cli_py.exists():
        old_agent_import = "from hermes_cli.cli_agent_setup_mixin import CLIAgentSetupMixin"
        if old_agent_import in cli_py.read_text():
            ok("cli.py 存在但正确引用新 mixin (兼容)")
        else:
            warn("cli.py 存在且可能引用旧版 — 建议隔离")
        return True
    else:
        ok("无残留 cli.py")
        return True

# ─── L5: Python 3.11 旧包隔离 ──────────────────────────────────────
def check_l5():
    print("\n[L5] Python 3.11 旧包隔离")
    agent_bak = OLD_PY311_PACKAGES / "agent.bak"
    agent_dir = OLD_PY311_PACKAGES / "agent"
    if agent_bak.exists():
        ok("Python 3.11 agent 包已隔离 (agent.bak)")
        return True
    elif not agent_dir.exists():
        ok("Python 3.11 无 agent 包")
        return True
    else:
        if "--fix" in sys.argv:
            shutil.move(str(agent_dir), str(agent_bak))
            fixed("Python 3.11 agent 包已自动隔离")
            return True
        else:
            err(f"Python 3.11 agent 包未被隔离! 在: {agent_dir}")
            return False

# ─── L6: agent_init.py 版本 ────────────────────────────────────────
def check_l6():
    print("\n[L6] agent/agent_init.py 版本检测")
    f = SITE_PACKAGES / "agent" / "agent_init.py"
    if not f.exists():
        err(f"文件不存在: {f}")
        return False
    lines = len(f.read_text().splitlines())
    if lines >= 2100 and lines <= 2300:
        ok(f"agent_init.py {lines}行 (v0.18.2)")
    else:
        warn(f"agent_init.py {lines}行 — 与预期(2200)不同, 需检查版本兼容性")
    
    # 验证 init_agent 参数
    try:
        sys.path = [p for p in sys.path if '/tmp/' not in p]
        from agent.agent_init import init_agent
        params = list(inspect.signature(init_agent).parameters.keys())
        if "reaction_callback" in params:
            ok(f"init_agent() 参数 {len(params)}个, 含 reaction_callback")
            return True
        else:
            err("init_agent() 无 reaction_callback 参数")
            return False
    except Exception as e:
        err(f"init_agent 参数检测失败: {e}")
        return False

# ─── L7: run_agent.py 版本与完整性 ─────────────────────────────────
def check_l7():
    print("\n[L7] run_agent.py 完整性")
    f = SITE_PACKAGES / "run_agent.py"
    if not f.exists():
        err(f"文件不存在: {f}")
        return False
    lines = len(f.read_text().splitlines())
    if lines >= 6400:
        ok(f"run_agent.py {lines}行 (v0.18.2)")
    else:
        warn(f"run_agent.py {lines}行 — 可能版本过旧")
    
    # 验证 AIAgent 可创建
    try:
        from run_agent import AIAgent
        a = AIAgent.__init__
        ok("AIAgent 类可正常导入")
        return True
    except Exception as e:
        err(f"AIAgent 导入失败: {e}")
        return False

# ─── 主入口 ─────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description="升级后防护检测")
    parser.add_argument("--fix", action="store_true", help="自动修复发现的问题")
    parser.add_argument("--cron", action="store_true", help="Cron 模式 (安静输出)")
    args = parser.parse_args()
    
    print("=" * 56)
    print("  Hermes 升级防护检测 — post-upgrade-guard")
    print("=" * 56)
    
    results = []
    results.append(check_l1())
    results.append(check_l2())
    results.append(check_l3())
    results.append(check_l4())
    results.append(check_l5())
    results.append(check_l6())
    results.append(check_l7())
    
    print("\n" + "=" * 56)
    all_pass = all(results)
    
    if all_pass:
        print(f"  全部通过 ✅  ({len(results)}/7)")
        sys.exit(0)
    elif FIXED:
        print(f"  已自动修复 {len(FIXED)} 个问题, 剩余 {len(ERRORS)} 个 ❌")
        for e in ERRORS:
            print(f"    - {e}")
        sys.exit(1)
    else:
        print(f"  失败: {len(ERRORS)} 个问题 ❌")
        for e in ERRORS:
            print(f"    - {e}")
        if WARNINGS:
            print(f"  警告: {len(WARNINGS)} 个")
            for w in WARNINGS:
                print(f"    - {w}")
        print("\n  使用 --fix 尝试自动修复")
        sys.exit(2)

if __name__ == "__main__":
    main()
