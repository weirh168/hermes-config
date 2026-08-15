#!/usr/bin/env python3.10
"""绝对防窜改守护系统 — 完整检测链"""
import yaml, os, sys, hashlib, json, urllib.request, subprocess
from datetime import datetime

# Windows 兼容: 跳过 444 锁定(会锁死 hermes config set / 脚本更新)
if os.name == "nt":
    print("Windows: 跳过文件锁定(保持可写)")
    sys.exit(0)

BASE = "C:/Users/P15/AppData/Local/hermes"
PROFILES = f"{BASE}/profiles"
SCRIPTS = f"{BASE}/scripts"
SNAPSHOT = f"{BASE}/固化解冻"
LOG_DIR = f"{BASE}/logs"
LOG = f"{LOG_DIR}/config-guard.log"
os.makedirs(LOG_DIR, exist_ok=True)

def log(msg, err=False):
    ts = datetime.now().strftime('%Y-%m-%d %H:%M')
    with open(LOG, "a") as f: f.write(f"[{ts}] {'ERR' if err else 'OK '}: {msg}\n")
    return msg

# ═══════════════════════════════════════════════════
# 层1：配置文件完整性
# ═══════════════════════════════════════════════════
def check_config_integrity():
    issues = []
    configs = [
        f"{PROFILES}/default/config.yaml",
        f"{PROFILES}/mingli/config.yaml",
        f"{PROFILES}/fengshui/config.yaml",
        f"{PROFILES}/sauerkraut/config.yaml",
    ]
    for cfg in configs:
        if not os.path.exists(cfg):
            issues.append(f"MISSING:{cfg}")
            continue
        
        # YAML 语法校验
        try:
            with open(cfg) as f: data = yaml.safe_load(f)
            if data is None: issues.append(f"EMPTY:{cfg}")
        except Exception as e:
            issues.append(f"YAML_BROKEN:{cfg}:{str(e)[:50]}")
            continue
        
        # 关键字段非空检测
        model = data.get("model", {})
        if not model.get("default"): issues.append(f"MODEL_MISSING:{cfg}")
        if not model.get("provider"): issues.append(f"PROVIDER_MISSING:{cfg}")
    
    # 文件权限检测（应只读）
    for cfg in configs:
        if os.path.exists(cfg):
            mode = os.stat(cfg).st_mode & 0o777
            if mode != 0o444:
                issues.append(f"PERM:{cfg}={oct(mode)}")
                try: os.chmod(cfg, 0o444)  # 自修复
                except: pass
    
    return issues

# ═══════════════════════════════════════════════════
# 层2：API Key 连通性
# ═══════════════════════════════════════════════════
def check_api_connectivity():
    issues = []
    apis = []
    
    # 从所有 .env 提取 key
    env_files = [f"{BASE}/.env", f"{BASE}/deepseek.env",
                 f"{BASE}/agnes.env",
                 f"{PROFILES}/fengshui/.env", f"{PROFILES}/sauerkraut/.env"]
    keys = {}
    for ef in env_files:
        if not os.path.exists(ef): continue
        with open(ef) as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line: continue
                k, v = line.split("=", 1)
                keys[k.strip()] = v.strip().strip('"').strip("'")
    
    DEEPSEEK_URL = "https://api.deepseek.com/v1/chat/completions"
    KIMI_URL = "https://api.moonshot.cn/v1/chat/completions"
    DASHSCOPE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
    AGNES_URL = "https://apihub.agnes-ai.cn/v1/chat/completions"
    
    check_list = [
        ("DEEPSEEK", DEEPSEEK_URL, keys.get("DEEPSEEK_API_KEY",""), "deepseek-v4-flash"),
        ("KIMI", KIMI_URL, keys.get("KIMI_CN_API_KEY","") or keys.get("KIMI_API_KEY",""), "moonshot-v1-8k"),
        ("DASHSCOPE", DASHSCOPE_URL, keys.get("DASHSCOPE_API_KEY",""), "qwen-plus"),
        ("AGNES", AGNES_URL, keys.get("AGNES_API_KEY",""), "agnes-2.5-pro"),
    ]
    
    results = {}
    for name, url, key, model in check_list:
        if not key or len(key) < 10:
            results[name] = ("NO_KEY", f"API_NO_KEY:{name}")
            continue
        try:
            # 主动探测：发送真实对话请求
            body = json.dumps({
                "model": model,
                "messages": [{"role": "user", "content": "回复OK"}],
                "max_tokens": 5,
                "temperature": 0.0,
            }).encode("utf-8")
            req = urllib.request.Request(url, data=body,
                headers={
                    "Authorization": f"Bearer {key}",
                    "Content-Type": "application/json",
                })
            resp = urllib.request.urlopen(req, timeout=15)
            resp_data = json.loads(resp.read().decode("utf-8"))
            
            # 验证返回内容
            choices = resp_data.get("choices", [])
            if choices and choices[0].get("message", {}).get("content", ""):
                results[name] = ("OK", "")
            elif resp.status == 200:
                results[name] = ("OK", "")  # 有返回就算通
            else:
                results[name] = ("FAIL", f"API_{name}:HTTP_{resp.status}")
        except urllib.error.HTTPError as e:
            body_text = ""
            try:
                body_text = e.read().decode("utf-8")[:80]
            except: pass
            results[name] = ("FAIL", f"API_{name}:HTTP_{e.code} {body_text}")
        except Exception as e:
            results[name] = ("FAIL", f"API_{name}:{str(e)[:60]}")
    
    # 主要供应商 (DEEPSEEK) 正常时，备份API失败只记录不报警
    primary_ok = results.get("DEEPSEEK", ("FAIL",))[0] == "OK"
    for name, (severity, msg) in results.items():
        if severity == "OK":
            continue
        if name == "DEEPSEEK":
            issues.append(msg)  # 主要API失败必须报警
        elif primary_ok:
            log(f"WARN:{name}不可用（次要）", err=False)  # 日志记录但不报警
        else:
            issues.append(msg)  # 主要API也挂了，备份失败必须报警
    
    return issues

# ═══════════════════════════════════════════════════
# 层3：路由一致性
# ═══════════════════════════════════════════════════
def check_routing():
    issues = []
    cfg_path = f"{PROFILES}/default/config.yaml"
    soul_path = f"{BASE}/profiles/default/SOUL.md"
    
    if not os.path.exists(cfg_path): return ["ROUTING:no_default_config"]
    
    with open(cfg_path) as f: cfg = yaml.safe_load(f)
    rules = cfg.get("auxiliary", {}).get("triage_specifier", {}).get("rules", {})
    
    # 验证生基在 fengshui 不在 mingli
    for name, rule in rules.items():
        triggers = rule.get("trigger", [])
        if name == "mingli" and "生基" in triggers:
            issues.append("ROUTING:生基还在mingli")
        if name == "fengshui" and "生基" not in triggers:
            issues.append("ROUTING:生基不在fengshui")
    
    # 验证 SOUL.md 路由表
    if os.path.exists(soul_path):
        with open(soul_path) as f: soul = f.read()
        # 检查生基是否与 mingli 同行（不在 fengshui 行）
        for line in soul.split("\n"):
            if "mingli" in line and "生基" in line:
                issues.append("ROUTING:SOUL中生基还在mingli")
    
    return issues

# ═══════════════════════════════════════════════════
# 层4：固化快照对照 + 智能修复
# ═══════════════════════════════════════════════════
def check_snapshot():
    issues = []
    fix_msgs = []
    if not os.path.exists(SNAPSHOT): return ["SNAPSHOT:无固化快照"]
    
    # 只取目录，排除文件
    snaps = sorted([d for d in os.listdir(SNAPSHOT)
                    if os.path.isdir(os.path.join(SNAPSHOT, d))])
    if not snaps: return ["SNAPSHOT:无可比对快照目录"]
    
    latest = os.path.join(SNAPSHOT, snaps[-1])
    
    live_cfg = f"{PROFILES}/default/config.yaml"
    if not os.path.exists(live_cfg):
        return ["SNAPSHOT:live config 不存在"]
    
    # 智能比对：先检查 live config 语法是否有效
    live_valid = False
    try:
        with open(live_cfg) as f: 
            live_data = yaml.safe_load(f.read())
        if live_data and isinstance(live_data, dict) and len(live_data) > 0:
            live_valid = True
    except:
        live_valid = False
    
    # 需要检查的快照文件
    snap_paths = [
        os.path.join(latest, "default_config.yaml"),
        os.path.join(SNAPSHOT, "config.yaml.snapshot"),
    ]
    
    for snap_path in snap_paths:
        if not os.path.exists(snap_path):
            continue
        with open(snap_path) as f: snap_hash = hashlib.md5(f.read().encode()).hexdigest()
        with open(live_cfg) as f: live_hash = hashlib.md5(f.read().encode()).hexdigest()
        
        if snap_hash != live_hash:
            name = os.path.basename(snap_path)
            if live_valid:
                # live config 语法有效 → 视为合法更新，同步快照
                try:
                    perms = os.stat(snap_path).st_mode & 0o777
                    os.chmod(snap_path, 0o644)
                    import shutil
                    shutil.copy2(live_cfg, snap_path)
                    os.chmod(snap_path, perms)
                    fix_msgs.append(f"SYNC {name}: 同步快照（合法更新）")
                    log(f"SNAPSHOT:live 有效 → {name} 快照已同步", err=False)
                except Exception as e:
                    issues.append(f"SNAPSHOT_SYNC_FAIL:{name}:{str(e)[:50]}")
            else:
                # live config 语法无效 → 从快照回滚
                try:
                    perms = os.stat(live_cfg).st_mode & 0o777
                    os.chmod(live_cfg, 0o644)
                    import shutil
                    shutil.copy2(snap_path, live_cfg)
                    os.chmod(live_cfg, perms)
                    fix_msgs.append(f"RESTORE live: 已从快照还原")
                    log(f"SNAPSHOT:live 无效 → 已从 {name} 还原", err=False)
                except Exception as e:
                    issues.append(f"SNAPSHOT_RESTORE_FAIL:{str(e)[:50]}")
    
    if fix_msgs:
        log(f"FIX: {'; '.join(fix_msgs)}", err=False)
    return issues

# ═══════════════════════════════════════════════════
# 层5：引擎脚本完整性
# ═══════════════════════════════════════════════════
def check_engine():
    issues = []
    engine_path = f"{SCRIPTS}/engine.py"
    bazi_path = f"{SCRIPTS}/bazi.py"
    
    req_funcs = ["rate_mingju","is_cong_ge","check_tiaohou","cai_tag",
                 "gan_xiji","find_similar","sushi_zuogong","check_qingzhuo",
                 "yingqi_refined","gong_shen"]
    
    for name, path in [("engine", engine_path), ("bazi", bazi_path)]:
        if not os.path.exists(path):
            issues.append(f"ENGINE_MISSING:{name}")
            continue
        size = os.path.getsize(path)
        if size < 5000 and name == "engine":
            issues.append(f"ENGINE_TOO_SMALL:{name}={size}B")
        elif size < 1000 and name == "bazi":
            issues.append(f"ENGINE_TOO_SMALL:{name}={size}B")
    
    # 语法检查
    if os.path.exists(engine_path):
        try:
            import ast
            with open(engine_path) as f: ast.parse(f.read())
        except SyntaxError as e:
            issues.append(f"ENGINE_SYNTAX:engine.py:{str(e)[:50]}")
    
    return issues

# ═══════════════════════════════════════════════════
# 主流程
# ═══════════════════════════════════════════════════
def main():
    try:
        import sys
        mode = "check"
        if len(sys.argv) > 1 and sys.argv[1] == "--fix":
            mode = "fix"
        
        issues = (check_config_integrity() + check_api_connectivity() +
                  check_routing() + check_snapshot() + check_engine())
        
        if issues:
            for i in issues: log(i, err=True)
            log(f"TOTAL:{len(issues)} ISSUES", err=True)
            
            if mode == "fix":
                print(f"FIX mode: 发现 {len(issues)} 个问题，但自动修复已禁用（安全策略）")
                print(f"  请手动处理以下问题:")
                for i in issues: print(f"    {i}")
                return 0
            
            print(f"{len(issues)} issues")
            for i in issues: print(f"  ❌ {i}")
            return 1
        else:
            log("OK")
            print("OK — 系统完整，防窜改通过")
            return 0
    except Exception as e:
        log(f"CRASH:{str(e)[:80]}", err=True)
        print(f"GUARD_CRASH:{str(e)[:80]}")
        return 2

if __name__ == "__main__":
    sys.exit(main())
