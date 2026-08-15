#!/usr/bin/env python3
"""
一键同步 .env 中的 API Key 到 config.yaml
用法: python3 sync_keys.py          # 预览差异
用法: python3 sync_keys.py --apply # 实际写入
用法: python3 sync_keys.py --check # 验证所有 key 是否有效
"""
import os, re, sys, json, httpx
from pathlib import Path

CONFIG_PATH = os.path.expanduser("~/.hermes/config.yaml")
ENV_PATH = os.path.expanduser("~/.hermes/.env")
STATE_PATH = os.path.expanduser("~/.hermes/.key_mapping.json")


def load_env(path: str) -> dict:
    """读取 .env，解析 key=value"""
    env = {}
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip("\"'")
    return env


def load_config(path: str) -> tuple[str, list[str]]:
    """读取 config.yaml，返回 (原始文本, 所有 api_key 值列表)"""
    with open(path) as f:
        text = f.read()
    keys = re.findall(r'api_key:\s*(\S+)', text)
    return text, keys


def detect_mappings(env: dict, config_keys: list[str]) -> dict:
    """
    自动检测 env 变量 → config 中对应 key 的映射。
    匹配策略：按 key 长度 + 前缀归类
    """
    # 先对 config key 聚类
    clusters = {}  # (length, prefix) → [key_value, ...]
    for k in config_keys:
        key = (len(k), k[:6])
        clusters.setdefault(key, []).append(k)
    
    # 从 env 中挑出 API Key 类变量
    api_env = {k: v for k, v in env.items() if 'API_KEY' in k or 'TOKEN' in k}
    
    # 尝试匹配
    mappings = {}
    used_clusters = set()
    
    for env_name, env_val in api_env.items():
        if not env_val:
            continue
        elen = len(env_val)
        
        # 找长度最接近的 cluster
        best = None
        best_diff = 999
        for (clen, cpre), ckeys in clusters.items():
            if (clen, cpre) in used_clusters:
                continue
            diff = abs(clen - elen)
            if diff < best_diff:
                best_diff = diff
                best = (clen, cpre, ckeys)
        
        if best and best_diff <= 2:
            used_clusters.add((best[0], best[1]))
            mappings[env_name] = {
                "env_value": env_val,
                "config_value": best[2][0],  # 用第一个代表
                "count": len(best[2]),
                "length": best[0],
            }
    
    return mappings


def sync(mappings: dict, config_text: str, dry_run: bool = True) -> tuple[str, list]:
    """执行替换，返回 (新文本, 变更记录)"""
    changes = []
    new_text = config_text
    
    for env_name, m in mappings.items():
        old = m["config_value"]
        new = m["env_value"]
        if old == new:
            continue
        if new_text.count(old) == 0:
            changes.append(f"  ⚠ {env_name}: config 中未找到 '{old[:10]}...'")
            continue
        count = new_text.count(old)
        new_text = new_text.replace(old, new)
        changes.append(f"  ✅ {env_name}: {old[:8]}... → {new[:8]}... ({count} 处)")
    
    if dry_run:
        return config_text, changes
    return new_text, changes


def verify_keys(mappings: dict) -> list:
    """验证 key 是否有效"""
    results = []
    for env_name, m in mappings.items():
        key = m["env_value"]
        name_lower = env_name.lower()
        
        if "deepseek" in name_lower:
            url = "https://api.deepseek.com/v1/chat/completions"
            model = "deepseek-chat"
        elif "dashscope" in name_lower:
            url = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
            model = "qwen-turbo"
        elif "kimi" in name_lower:
            url = "https://api.moonshot.cn/v1/chat/completions"
            model = "moonshot-v1-8k"
        else:
            results.append(f"  ⏭ {env_name}: 跳过（未知 API）")
            continue
        
        try:
            r = httpx.post(url,
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                json={"model": model, "messages": [{"role":"user","content":"hi"}], "max_tokens": 5},
                timeout=15)
            if r.status_code == 200:
                results.append(f"  ✅ {env_name}: 有效")
            else:
                err = r.json().get("error", {}).get("message", str(r.text[:80]))
                results.append(f"  ❌ {env_name}: {err[:60]}")
        except Exception as e:
            results.append(f"  ❌ {env_name}: 连接失败 {e}")
    
    return results


def main():
    dry_run = "--apply" not in sys.argv
    check = "--check" in sys.argv
    
    if not os.path.exists(CONFIG_PATH):
        print(f"❌ 找不到 {CONFIG_PATH}")
        sys.exit(1)
    if not os.path.exists(ENV_PATH):
        print(f"❌ 找不到 {ENV_PATH}")
        sys.exit(1)
    
    print(f"{'─' * 50}")
    if dry_run:
        print("🔍 预览模式（加 --apply 执行同步）")
    else:
        print("⚡ 执行同步模式")
    print(f"{'─' * 50}")
    
    env = load_env(ENV_PATH)
    config_text, config_keys = load_config(CONFIG_PATH)
    mappings = detect_mappings(env, config_keys)
    
    print(f"\n📋 检测到 config.yaml 中 {len(config_keys)} 处 api_key，{len(mappings)} 个 env 变量匹配:\n")
    for env_name, m in mappings.items():
        status = "✅" if m["env_value"] == m["config_value"] else "🔄"
        print(f"  {status} {env_name}")
        print(f"     .env:     {m['env_value'][:10]}...{m['env_value'][-4:]}")
        print(f"     config:   {m['config_value'][:10]}...{m['config_value'][-4:]}")
        print(f"     匹配 {m['count']} 处")
    
    # 执行同步
    new_text, changes = sync(mappings, config_text, dry_run=dry_run)
    
    if changes:
        print(f"\n{'─' * 50}")
        print("📝 变更:")
        print(f"{'─' * 50}")
        for c in changes:
            print(c)
        
        if not dry_run:
            # 备份
            backup = CONFIG_PATH + ".bak"
            with open(CONFIG_PATH) as f:
                with open(backup, 'w') as fb:
                    fb.write(f.read())
            # 写入
            with open(CONFIG_PATH, 'w') as f:
                f.write(new_text)
            print(f"\n  💾 已写入 {CONFIG_PATH}")
            print(f"  📦 备份: {backup}")
            
            # 保存映射状态
            with open(STATE_PATH, 'w') as f:
                json.dump(mappings, f, indent=2, ensure_ascii=False)
    else:
        print("\n✅ config.yaml 已与 .env 一致，无需变更")
    
    # 验证 key
    if check:
        print(f"\n{'─' * 50}")
        print("🔐 验证 Key 有效性:")
        print(f"{'─' * 50}")
        results = verify_keys(mappings)
        for r in results:
            print(r)
    
    if dry_run and changes:
        print(f"\n💡 运行 python3 sync_keys.py --apply 执行同步")
        print(f"💡 运行 python3 sync_keys.py --check 验证有效性")


if __name__ == "__main__":
    main()
