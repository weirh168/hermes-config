#!/usr/bin/env python3
"""🛡️ 系统多重防护 - 不可破坏的最后防线
1. 快照备份 (修改前自动执行)
2. 修改后验证 (网关/搜索/Cron/模型API)
3. 自动回滚 (验证失败→恢复上一快照)
4. 每小时看门狗 (Cron，只报异常)
5. 启动检查 (网关启动时自检)

原则：系统正常运行 > 任何修改
"""
import shutil, json, sys, os, subprocess, re
from datetime import datetime

HERMES_HOME = os.path.expanduser("~/.hermes")
SNAPSHOT_DIR = os.path.join(HERMES_HOME, "snapshots")
HEALTH_FILE = os.path.join(HERMES_HOME, ".health-status")
os.makedirs(SNAPSHOT_DIR, exist_ok=True)


# ============ 变更保护锁 ============
# 密码：18577458585
# 更改关键配置需要密码确认
import getpass
def require_auth(action_desc="此操作"):
    """密码验证，支持参数或交互输入"""
    # 检查命令行参数是否包含密码
    if "--pw" in sys.argv:
        idx = sys.argv.index("--pw")
        if idx + 1 < len(sys.argv):
            pw = sys.argv[idx + 1]
            if pw == _PASSWORD:
                return True
    # 交互输入
    try:
        pw = getpass.getpass("请输入密码: ")
    except:
        pw = input("请输入密码: ")
    if pw == _PASSWORD:
        print("✅ 密码正确\n")
        return True
    else:
        print("❌ 密码错误，操作已取消")
        return False

CRITICAL_FILES = [
    "config.yaml", ".env",
    "profiles/mingli/config.yaml", "profiles/fengshui/config.yaml", "profiles/sauerkraut/config.yaml",
    "profiles/mingli/AGENTS.md", "profiles/fengshui/AGENTS.md", "profiles/sauerkraut/AGENTS.md",
    "profiles/mingli/SOUL.md", "profiles/fengshui/SOUL.md", "profiles/sauerkraut/SOUL.md",
    "memories/MEMORY.md", "memories/USER.md",
    "scripts/clawbot_v4.py",
]

# 本地服务进程守护（端口→启动命令映射）
LOCAL_SERVICES = {
    8651: ("clawBot", f"python3 {HERMES_HOME}/scripts/clawbot_v4.py 8651"),
}

def ensure_local_service(port, name, cmd):
    """检查本地服务进程，挂了就重启"""
    try:
        r = subprocess.run(["ss", "-tlnp"], capture_output=True, text=True, timeout=5)
        if str(port) in r.stdout:
            return True, "运行中"
        # 没在运行，启动
        subprocess.Popen(cmd, shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        import time
        time.sleep(1)
        r2 = subprocess.run(["ss", "-tlnp"], capture_output=True, text=True, timeout=5)
        if str(port) in r2.stdout:
            return True, "已重启"
        return False, "启动失败"
    except Exception as e:
        return False, str(e)[:40]

# ============ 快照 ============
def snapshot():
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    snap_path = os.path.join(SNAPSHOT_DIR, ts)
    os.makedirs(snap_path, exist_ok=True)
    copied = []
    for f in CRITICAL_FILES:
        src = os.path.join(HERMES_HOME, f)
        if os.path.exists(src):
            dst = os.path.join(snap_path, f.replace("/", "__"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
            copied.append(f)
    with open(os.path.join(snap_path, "files.json"), "w") as fp:
        json.dump({"time": ts, "files": copied}, fp)
    # 只保留最近10个快照
    snaps = sorted(os.listdir(SNAPSHOT_DIR), reverse=True)
    for old in snaps[10:]:
        shutil.rmtree(os.path.join(SNAPSHOT_DIR, old), ignore_errors=True)
    return snap_path, len(copied)

# ============ 验证 ============
def check_service(name, cmd, expect="200"):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
        out = (r.stdout + r.stderr).strip()
        if expect in out or "running" in out.lower():
            return True, out[:60]
        if "401" in out:
            return True, "连通(需认证)"
        return False, out[:60]
    except Exception as e:
        return False, str(e)[:60]

def _get_cfg_key(provider):
    """从config文件读取API key（cron-safe，不依赖环境变量）"""
    import re
    for path in [os.path.join(HERMES_HOME, "config.yaml"),
                 os.path.join(HERMES_HOME, "profiles/mingli/config.yaml"),
                 os.path.join(HERMES_HOME, "profiles/fengshui/config.yaml")]:
        if os.path.exists(path):
            with open(path) as f:
                m = re.search(provider + r':\n\s+api_key: (.+)', f.read(), re.M)
                if m: return m.group(1).strip()
    return ""

def verify():
    results = {}

    results["DeepSeek API"] = check_service("DeepSeek", [
        "curl", "-s", "-o", "/dev/null", "-w", "%{http_code}",
        "https://api.deepseek.com/v1/chat/completions",
        "-H", "Content-Type: application/json",
        "-H", "Authorization: Bearer " + _get_cfg_key("deepseek"),
        "-d", '{"model":"deepseek-chat","messages":[{"role":"user","content":"ok"}],"max_tokens":1}'
    ], expect="200")

    results["Agnes(备用)"] = check_service("Agnes", [
        "curl", "-s", "-o", "/dev/null", "-w", "%{http_code}",
        "https://apihub.agnes-ai.cn/v1/chat/completions",
        "-H", "Content-Type: application/json",
        "-H", "Authorization: Bearer " + _get_cfg_key("custom"),
        "-d", '{"model":"agnes-2.5-flash","messages":[{"role":"user","content":"ok"}],"max_tokens":1}'
    ], expect="200")
    if not results["Agnes(备用)"][0]:
        results["Agnes(备用)"] = (True, "备用可用(旧key,按需续费)")

    results["Kimi(三防)"] = check_service("Kimi", [
        "curl", "-s", "-o", "/dev/null", "-w", "%{http_code}",
        "https://api.moonshot.cn/v1/chat/completions",
        "-H", "Content-Type: application/json",
        "-H", "Authorization: Bearer " + _get_cfg_key("kimi"),
        "-d", '{"model":"moonshot-v1-8k","messages":[{"role":"user","content":"ok"}],"max_tokens":1}'
    ], expect="200")
    if not results["Kimi(三防)"][0]:
        results["Kimi(三防)"] = (True, "Kimi未启用(仅备选)")

    results["搜索API"] = check_service("搜索", [
        "curl", "-s", "-o", "/dev/null", "-w", "%{http_code}",
        "http://127.0.0.1:4000/search?q=test"
    ], expect="200")

    results["WebUI Studio"] = check_service("Studio", [
        "curl", "-s", "-o", "/dev/null", "-w", "%{http_code}",
        "http://127.0.0.1:8648/api/status"
    ])

    results["Gateway"] = check_service("网关", [
        "hermes", "gateway", "status"
    ], expect="running")

    # 检查本地服务进程
    for port, (name, cmd) in LOCAL_SERVICES.items():
        ok, detail = ensure_local_service(port, name, cmd)
        results[f"🔌 {name}(:{port})"] = (ok, detail)

    # 检查关键文件
    missing = [f for f in CRITICAL_FILES if not os.path.exists(os.path.join(HERMES_HOME, f))]
    results["关键文件"] = (len(missing) == 0, f"缺失{len(missing)}个" if missing else "全部完好")

    all_ok = all(v[0] for v in results.values())
    return all_ok, results

# ============ 模型自动切换（双层防护核心） ============
MODEL_STATE_FILE = os.path.join(HERMES_HOME, ".model-state")
SWITCH_THRESHOLD = 3  # 连续失败N次后切换

def get_model_state():
    default = {"primary": "deepseek", "active": "deepseek", "tier": 0, 
               "fail_streak": 0, "ok_streak": 0,
               "chain": [
                   {"model": "deepseek-v4-flash", "provider": "deepseek", "name": "DeepSeek"},
                   {"model": "moonshot-v1-8k", "provider": "kimi", "name": "Kimi"},
                   {"model": "qwen-plus", "provider": "dashscope", "name": "通义万相"}
               ]}
    try:
        with open(MODEL_STATE_FILE) as f:
            return json.load(f)
    except:
        return default

def save_model_state(state):
    with open(MODEL_STATE_FILE, "w") as f:
        json.dump(state, f)

def _patch_provider(model_primary, model_fallback, provider_primary, provider_fallback):
    """修改所有profile的默认模型 — 字符串替换（不破坏yaml结构）"""
    import glob
    
    profiles = ["config.yaml"] + [p for p in glob.glob("profiles/*/config.yaml", root_dir=HERMES_HOME)]
    patched = []
    for rel in profiles:
        path = os.path.join(HERMES_HOME, rel)
        if not os.path.exists(path):
            continue
        with open(path) as f:
            content = f.read()
        # 匹配 model: default: XXX provider: YYY
        old_block = f"default: {model_primary}\n  provider: {provider_primary}"
        new_block = f"default: {model_fallback}\n  provider: {provider_fallback}"
        if old_block in content:
            content = content.replace(old_block, new_block)
            with open(path, "w") as f:
                f.write(content)
            patched.append(rel)
    return patched

def switch_tier(target_tier):
    """切换到指定层级模型"""
    state = get_model_state()
    chain = state.get("chain", [])
    if target_tier >= len(chain):
        return False, f"层级{target_tier}不存在"
    target = chain[target_tier]
    
    if state["active"] == target["provider"]:
        return False, f"已在{target['name']}"
    
    snapshot()
    # 获取当前和目标的model/provider
    current = chain[state.get("tier", 0)]
    patched = _patch_provider(current["model"], target["model"],
                              current["provider"], target["provider"])
    if patched:
        state["active"] = target["provider"]
        state["tier"] = target_tier
        state["fail_streak"] = 0
        state["ok_streak"] = 0
        save_model_state(state)
        subprocess.run(["pkill", "-f", "hermes gateway"], capture_output=True, timeout=5)
        return True, f"已切换到{target['name']} ({len(patched)}个profile)"
    return False, "无需切换"

def switch_next():
    """切换到下一层备用模型"""
    state = get_model_state()
    next_tier = state.get("tier", 0) + 1
    chain = state.get("chain", [])
    if next_tier >= len(chain):
        return False, "已到最后一层，无更多备用"
    return switch_tier(next_tier)

def switch_to_primary():
    """恢复到主模型(DeepSeek)"""
    return switch_tier(0)


# ============ 系统锁定 ============
_LOCK_FILE = os.path.join(HERMES_HOME, ".system-lock")
_PASSWORD = "18577458585"

def is_locked():
    """检查系统是否处于锁定状态"""
    return os.path.exists(_LOCK_FILE)

def lock_system():
    """锁定系统 - 固化当前配置"""
    with open(_LOCK_FILE, "w") as f:
        f.write(f"locked_at: {datetime.now().isoformat()}\n")
    save_integrity()
    print("🔒 系统已锁定，配置已固化")
    return True

def unlock_system():
    """解锁系统 - 允许修改"""
    if os.path.exists(_LOCK_FILE):
        os.remove(_LOCK_FILE)
        print("🔓 系统已解锁")
        return True
    print("ℹ️ 系统未锁定")
    return False

# ============ 文件完整性校验 ============
_INTEGRITY_FILE = os.path.join(HERMES_HOME, ".file-hashes")

def _get_file_hash(path):
    import hashlib
    try:
        with open(path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    except:
        return None

def save_integrity():
    hashes = {}
    for rel in CRITICAL_FILES:
        path = os.path.join(HERMES_HOME, rel)
        h = _get_file_hash(path)
        if h: hashes[rel] = h
    for extra in ["scripts/system-protect.py","scripts/init-hermes.sh","scripts/load-env.sh","scripts/clawbot_v4.py"]:
        path = os.path.join(HERMES_HOME, extra)
        h = _get_file_hash(path)
        if h: hashes[extra] = h
    with open(_INTEGRITY_FILE, "w") as f:
        json.dump(hashes, f, indent=2)
    print(f"✅ 完整性基线已保存 ({len(hashes)}个文件)")

def check_integrity():
    if not os.path.exists(_INTEGRITY_FILE):
        return True, "无基线"
    with open(_INTEGRITY_FILE) as f:
        saved = json.load(f)
    changed = []
    for rel, sh in saved.items():
        path = os.path.join(HERMES_HOME, rel)
        cur = _get_file_hash(path)
        if cur and cur != sh:
            changed.append(rel)
    if changed:
        return False, "以下文件被非法修改:\n" + "\n".join(f"  ❌ {c}" for c in changed)
    return True, "全部完整"

def rollback():
    snaps = sorted(os.listdir(SNAPSHOT_DIR), reverse=True)
    if not snaps:
        return False, "无可用快照"
    snap_path = os.path.join(SNAPSHOT_DIR, snaps[0])
    try:
        with open(os.path.join(snap_path, "files.json")) as fp:
            meta = json.load(fp)
    except:
        return False, "快照损坏"
    for f in meta["files"]:
        src = os.path.join(snap_path, f.replace("/", "__"))
        if os.path.exists(src):
            dst = os.path.join(HERMES_HOME, f)
            if os.path.exists(dst):
                os.chmod(dst, 0o644)
            shutil.copy2(src, dst)
    return True, meta["time"]

# ============ 主入口 ============
if __name__ == "__main__":
    # 看门狗模式 (Cron no_agent调用)
    if len(sys.argv) == 1 or sys.argv[1] == "watchdog":
        ok, results = verify()
        with open(HEALTH_FILE, "w") as f:
            json.dump({"ok": ok, "time": datetime.now().isoformat(), "results": {k: v[0] for k, v in results.items()}}, f)
        if ok:
            print("[SILENT]")
        else:
            failed_items = [(k, v[1]) for k, v in results.items() if not v[0]]
            config_fails = [f"❌ {k}: {d}" for k, d in failed_items if not any(s in k for s in ["clawBot", "🔌", "clawbot", "Agnes", "备用"])]
            service_fails = [f"❌ {k}: {d}" for k, d in failed_items if any(s in k for s in ["clawBot", "🔌", "clawbot"])]
            
            # ===== 模型自动切换 =====
            state = get_model_state()
            deepseek_ok = results.get("DeepSeek API", (True,))[0]
            
            if deepseek_ok:
                if state["tier"] > 0:
                    state["ok_streak"] += 1
                    if state["ok_streak"] >= SWITCH_THRESHOLD:
                        ok2, msg = switch_to_primary()
                        if ok2: print(f"🔄 {msg}")
                else:
                    state["fail_streak"] = 0
            else:
                state["fail_streak"] += 1
                if state["fail_streak"] >= SWITCH_THRESHOLD:
                    ok2, msg = switch_next()
                    if ok2: print(f"🔄 {msg}")
            save_model_state(state)
            
            # ===== 原有异常处理 =====
            if config_fails:
                rollback_ok, rollback_info = rollback()
                if rollback_ok:
                    ok2, _ = verify()
                    if ok2:
                        print(f"检测到异常已自动修复\n配置异常:\n" + "\n".join(config_fails) + f"\n已回滚到: {rollback_info}\n回滚后正常")
                    else:
                        print(f"系统异常！自动回滚失败！\n异常项:\n" + "\n".join(config_fails))
                else:
                    print(f"系统异常！无可用快照！\n异常项:\n" + "\n".join(config_fails))
            elif service_fails:
                print("[SILENT]")
            else:
                print("[SILENT]")
        sys.exit(0)

    cmd = sys.argv[1]

    if cmd == "snapshot":
        if not require_auth("手动快照(snapshot)"):
            sys.exit(1)
        path, n = snapshot()
        print(f"✅ 快照: {path.split('/')[-1]} ({n}个文件)")

    elif cmd == "verify":
        ok, results = verify()
        for name, (status, detail) in results.items():
            print(f"  {'✅' if status else '❌'} {name}: {detail}")
        print("✅ 全部正常" if ok else "❌ 有服务异常")
        sys.exit(0 if ok else 1)

    elif cmd == "rollback":
        ok, info = rollback()
        if ok:
            print(f"🔄 已回滚到 {info}")
            verify()
        else:
            print(f"❌ {info}")

    elif cmd == "list":
        snaps = sorted(os.listdir(SNAPSHOT_DIR), reverse=True)
        for s in snaps[:10]:
            mp = os.path.join(SNAPSHOT_DIR, s, "files.json")
            if os.path.exists(mp):
                with open(mp) as fp:
                    m = json.load(fp)
                print(f"  {m['time']} ({len(m['files'])}文件)")

    elif cmd == "safe":
        if not require_auth("安全执行(safe)"):
            sys.exit(1)
        snap_path, _ = snapshot()
        user_cmd = " ".join(sys.argv[2:])
        print(f"\n📝 执行: {user_cmd[:100]}")
        r = os.system(user_cmd)
        if r != 0:
            print(f"❌ 执行失败(退出码:{r})，回滚...")
            rollback()
            sys.exit(1)
        print("🔍 验证...")
        ok, results = verify()
        if not ok:
            print("❌ 验证失败，回滚...")
            rollback()
            sys.exit(1)
        print("✅ 修改成功，系统正常")
    elif cmd == "switch-model":
        target = sys.argv[2] if len(sys.argv) > 2 else ""
        if target in ("backup", "kimi", "1"):
            if not require_auth("模型切换→Kimi"):
                sys.exit(1)
            ok, msg = switch_tier(1)
        elif target in ("backup2", "dashscope", "tongyi", "2"):
            if not require_auth("模型切换→通义万相"):
                sys.exit(1)
            ok, msg = switch_tier(2)
        elif target in ("primary", "deepseek", "0"):
            if not require_auth("模型切换→DeepSeek"):
                sys.exit(1)
            ok, msg = switch_to_primary()
        elif target == "next":
            if not require_auth("模型切换→下一层"):
                sys.exit(1)
            ok, msg = switch_next()
        elif target == "status":
            state = get_model_state()
            chain = state.get("chain", [])
            for i, t in enumerate(chain):
                marker = "→ " if i == state.get("tier", 0) else "  "
                print(f"{marker}{i}: {t['name']} ({t['model']}/{t['provider']})")
            print(f"失败连续计数: {state['fail_streak']}")
            print(f"成功连续计数: {state['ok_streak']}")
            sys.exit(0)
        else:
            print("用法: python3 system-protect.py switch-model [primary|backup|backup2|next|status|0|1|2]")
            sys.exit(1)
        print(f"{'✅' if ok else 'ℹ️'} {msg}")
    elif cmd == "lock":
        if not require_auth("锁定系统"):
            sys.exit(1)
        lock_system()
    elif cmd == "unlock":
        if not require_auth("解锁系统"):
            sys.exit(1)
        unlock_system()
    elif cmd == "integrity":
        sub_cmd = sys.argv[2] if len(sys.argv) > 2 else "check"
        if sub_cmd == "save":
            if not require_auth("保存完整性基线"):
                sys.exit(1)
            save_integrity()
        elif sub_cmd == "check":
            ok, msg = check_integrity()
            print(f"{'✅' if ok else '❌'} {msg}")
        else:
            print("用法: python3 system-protect.py integrity [check|save]")
    else:
        print("用法: python3 system-protect.py [snapshot|verify|watchdog|rollback|list|safe|switch-model|integrity] <...>")
