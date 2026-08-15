#!C:/Users/P15/.local/share/uv/tools/hermes-agent/bin/python3
"""
微信端 vs 桌面端 参数/技能一致性检查

检查项：
  1. 模型/Provider
  2. Fallback 链
  3. Skills 清单
  4. 平台路由
  5. 环境变量
  6. 网关配置
"""
import os
import sys
import yaml
from pathlib import Path

HERMES_HOME = Path("C:/Users/P15/AppData/Local/hermes")

def get_profile_config(profile):
    config_path = HERMES_HOME / "profiles" / profile / "config.yaml"
    if not config_path.exists():
        config_path = HERMES_HOME / "config.yaml"
    if config_path.exists():
        with open(config_path) as f:
            return yaml.safe_load(f) or {}
    return {}

def get_profile_skills(profile):
    skills_dir = HERMES_HOME / "profiles" / profile / "skills"
    if not skills_dir.exists():
        skills_dir = HERMES_HOME / "skills"
    if skills_dir.exists():
        return sorted([d.name for d in skills_dir.iterdir() if d.is_dir()])
    return []

def get_profile_env(profile):
    env_path = HERMES_HOME / "profiles" / profile / ".env"
    env = {}
    if env_path.exists():
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    env[k.strip()] = v.strip()
    return env

print("=" * 64)
print("  微信端 vs 桌面端 — 参数/技能一致性检查")
print("=" * 64)

profiles = ["default", "mingli", "fengshui", "sauerkraut"]
weixin_profile = "mingli"  # 微信网关运行在 mingli profile

# ─── 1. 模型/Provider ──────────────────────────────────────
print("\n[1] 模型/Provider")
for p in ["default", "mingli"]:
    cfg = get_profile_config(p)
    model = cfg.get("model", {})
    print(f"  {p:12s} → model={model.get('model','?')} provider={model.get('provider','?')}")

# ─── 2. Fallback ────────────────────────────────────────────
print("\n[2] Fallback 链")
for p in ["default", "mingli"]:
    cfg = get_profile_config(p)
    fb = cfg.get("fallback_providers", [])
    if isinstance(fb, list):
        fb_str = " → ".join([
            f"{f}" if isinstance(f, str) else f"{f.get('provider','?')}({f.get('model','?')})"
            for f in fb
        ]) if fb else "(none)"
    else:
        fb_str = f"(string: {fb})" if fb else "(none)"
    print(f"  {p:12s} → {fb_str}")

# ─── 3. Skills ──────────────────────────────────────────────
print("\n[3] Skills 清单")
for p in ["default", "mingli"]:
    skills = get_profile_skills(p)
    print(f"  {p:12s} ({len(skills)}个):")
    for s in skills:
        print(f"    - {s}")

# ─── 4. 差集 ────────────────────────────────────────────────
print("\n[4] Skills 差异 (mingli vs default)")
default_skills = set(get_profile_skills("default"))
mingli_skills = set(get_profile_skills("mingli"))
only_default = default_skills - mingli_skills
only_mingli = mingli_skills - default_skills
if only_default:
    print(f"  default有但mingli没有 ({len(only_default)}个):")
    for s in sorted(only_default):
        print(f"    🔴 {s}")
if only_mingli:
    print(f"  mingli有但default没有 ({len(only_mingli)}个):")
    for s in sorted(only_mingli):
        print(f"    🟢 {s}")
if not only_default and not only_mingli:
    print("  ✅ 完全一致")

# ─── 5. 环境变量 ────────────────────────────────────────────
print("\n[5] 环境变量 (WEIXIN相关)")
env = get_profile_env("mingli")
print(f"  读取到 {len(env)} 个变量")
wx_envs = {k: v for k, v in env.items() if "WEIXIN" in k or "WX" in k}
if wx_envs:
    for k, v in sorted(wx_envs.items()):
        masked = v[:8] + "..." if len(v) > 20 else v
        print(f"  {k}={masked}")
else:
    print("  (无WEIXIN环境变量)")

# ─── 6. 网关配置 ────────────────────────────────────────────
print("\n[6] 网关配置 (platform)")
for p in ["default", "mingli"]:
    cfg = get_profile_config(p)
    platforms = cfg.get("platforms", {})
    for plat, plat_cfg in platforms.items():
        enabled = plat_cfg.get("enabled", True)
        status = "✅" if enabled else "❌(disabled)"
        port = plat_cfg.get("extra", {}).get("port", "")
        port_str = f" :{port}" if port else ""
        print(f"  {p:12s} → {plat}{port_str} {status}")

print("\n" + "=" * 64)
print("  检查完成")
print("=" * 64)
