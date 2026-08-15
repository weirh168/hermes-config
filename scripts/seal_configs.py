#!/usr/bin/env python3
"""
封印系统 — 配置永久锁定三层保护
  L1: 文件权限锁定   L2: 封印签名校验+自恢复   L3: 漂移检测+修复
  用法: seal_configs.py [seal|check|restore]
"""
import os, sys, hashlib, shutil, stat, json, yaml
from datetime import datetime
from pathlib import Path

BASE = "C:/Users/P15/AppData/Local/hermes"
SEAL_DIR = f"{BASE}/seal"       # 封印备份目录
SEAL_DB = f"{SEAL_DIR}/manifest.json"  # 封印清单
LOG = f"{BASE}/logs/seal.log"

# Windows 兼容: 封印=chmod 锁定, 会锁死 hermes config set / 脚本更新, 禁用
if os.name == "nt":
    print("Windows: 封印系统禁用(保持可写)")
    sys.exit(0)

# ═══════════════ 受保护文件清单 ═══════════════
PROTECTED = {
    # (路径, 权限, 描述)
    f"{BASE}/config.yaml":                        (0o444, "主配置(微信/gateway)"),
    f"{BASE}/profiles/mingli/config.yaml":        (0o444, "mingli配置"),
    f"{BASE}/profiles/default/config.yaml":       (0o444, "default配置"),
    f"{BASE}/profiles/fengshui/config.yaml":      (0o444, "fengshui配置"),
    f"{BASE}/profiles/sauerkraut/config.yaml":    (0o444, "sauerkraut配置"),
    f"{BASE}/profiles/marketing/config.yaml":     (0o444, "marketing配置"),
    f"{BASE}/profiles/weixin-bazi/config.yaml":   (0o444, "weixin-bazi配置"),
    f"{BASE}/profiles/coding/config.yaml":        (0o444, "coding配置"),
    f"{BASE}/.env":                               (0o400, "主密钥"),
    f"{BASE}/deepseek.env":                       (0o400, "DeepSeek密钥"),
    f"{BASE}/kimi.env":                           (0o400, "KIMI密钥"),
    f"{BASE}/agnes.env":                          (0o400, "Agnes密钥"),
    f"{BASE}/dashscope.env":                      (0o400, "通义密钥"),
    f"{BASE}/doubao.env":                         (0o400, "豆包密钥"),
    f"{BASE}/scripts/engine.py":                  (0o444, "命理引擎"),
    f"{BASE}/scripts/bazi.py":                    (0o444, "排盘引擎"),
}

os.makedirs(SEAL_DIR, exist_ok=True)
os.makedirs(os.path.dirname(LOG), exist_ok=True)

def log(msg):
    ts = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    with open(LOG, 'a') as f:
        f.write(f"[{ts}] {msg}\n")
    print(f"  {msg}")

def sha256(path):
    """文件 SHA256"""
    with open(path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()

def load_manifest():
    """加载封印清单"""
    if os.path.exists(SEAL_DB):
        with open(SEAL_DB) as f:
            return json.load(f)
    return {}

def save_manifest(manifest):
    """保存封印清单"""
    with open(SEAL_DB, 'w') as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    os.chmod(SEAL_DB, 0o400)

# ═══════════════ L1: 文件权限锁定 ═══════════════
def seal_permissions():
    """锁定所有受保护文件的权限"""
    issues = []
    for path, (perm, desc) in PROTECTED.items():
        if not os.path.exists(path):
            issues.append(f"MISSING: {path} ({desc})")
            continue
        current = os.stat(path).st_mode & 0o777
        if current != perm:
            os.chmod(path, perm)
            log(f"L1: 锁定 {desc} → {oct(perm)}")

    # 锁定 seal 目录本身
    os.chmod(SEAL_DIR, 0o500)
    return issues

# ═══════════════ L2: 封印签名 + 自恢复 ═══════════════
def seal_create():
    """创建封印：备份所有受保护文件 + 记录 SHA256"""
    log("封 印 创 建")
    manifest = {
        "created": datetime.now().isoformat(),
        "files": {}
    }
    for path, (perm, desc) in PROTECTED.items():
        if not os.path.exists(path):
            log(f"  ⚠️ 跳过缺失: {desc}")
            continue
        h = sha256(path)
        # 用路径的安全名称避免冲突（default_config.yaml, mingli_config.yaml 等）
        safe_name = Path(path).name
        parent = Path(path).parent.name
        if safe_name == "config.yaml":
            safe_name = f"{parent}_{safe_name}"
        seal_path = f"{SEAL_DIR}/{safe_name}"
        shutil.copy2(path, seal_path)
        os.chmod(seal_path, 0o400)
        manifest["files"][path] = {"sha256": h, "desc": desc, "perm": oct(perm)}
        log(f"  ✅ {desc}: {h[:16]}...")

    save_manifest(manifest)
    seal_permissions()
    log("封印完成 ✅")

def seal_check():
    """校验封印：对比 SHA256，不一致自动恢复"""
    manifest = load_manifest()
    if not manifest:
        log("L2: 无封印，请先执行 seal")
        return 1

    violations = 0
    for path, info in manifest["files"].items():
        sealed_hash = info["sha256"]
        desc = info["desc"]
        perm = int(info["perm"], 8)

        if not os.path.exists(path):
            log(f"L2: ⚠️ {desc} 缺失 → 从封印恢复")
            safe_name = Path(path).name
            parent = Path(path).parent.name
            if safe_name == "config.yaml":
                safe_name = f"{parent}_{safe_name}"
            src = f"{SEAL_DIR}/{safe_name}"
            if os.path.exists(src):
                try: os.chmod(path, 0o644)
                except: pass
                shutil.copy2(src, path)
                os.chmod(path, perm)
                violations += 1
            continue

        current_hash = sha256(path)
        if current_hash != sealed_hash:
            log(f"L2: 🚨 {desc} 被篡改！SHA256不匹配 → 自动恢复")
            log(f"     封印: {sealed_hash[:20]}...")
            log(f"     当前: {current_hash[:20]}...")
            safe_name = Path(path).name
            parent = Path(path).parent.name
            if safe_name == "config.yaml":
                safe_name = f"{parent}_{safe_name}"
            src = f"{SEAL_DIR}/{safe_name}"
            if os.path.exists(src):
                try: os.chmod(path, 0o644)
                except: pass
                shutil.copy2(src, path)
                os.chmod(path, perm)
                violations += 1

        # 权限检测
        current_perm = os.stat(path).st_mode & 0o777
        if current_perm != perm:
            os.chmod(path, perm)
            log(f"L2: 权限修复 {desc}: {oct(current_perm)} → {oct(perm)}")

    if violations == 0:
        # 静默 — 一切正常
        pass
    return violations

def seal_restore():
    """强制从封印恢复所有文件"""
    manifest = load_manifest()
    if not manifest:
        log("❌ 无封印")
        return 1
    log("🔧 强制恢复封印")
    for path, info in manifest["files"].items():
        safe_name = Path(path).name
        parent = Path(path).parent.name
        if safe_name == "config.yaml":
            safe_name = f"{parent}_{safe_name}"
        src = f"{SEAL_DIR}/{safe_name}"
        if os.path.exists(src):
            try: os.chmod(path, 0o644)
            except: pass
            shutil.copy2(src, path)
            os.chmod(path, int(info["perm"], 8))
            log(f"  恢复: {info['desc']}")
    seal_permissions()
    return 0

# ═══════════════ L3: 配置漂移检测 ═══════════════
def check_drift():
    """L3 配置漂移检测（轻量版，完整版看 config-guard）"""
    issues = []

    # YAML 语法检测
    for path, (_, desc) in PROTECTED.items():
        if not path.endswith('.yaml'): continue
        if not os.path.exists(path): continue
        try:
            with open(path) as f:
                data = yaml.safe_load(f)
            if data is None:
                issues.append(f"EMPTY:{desc}")
        except Exception as e:
            issues.append(f"YAML_BROKEN:{desc}:{str(e)[:50]}")

    # 关键字段检测
    mingli_cfg = f"{BASE}/profiles/mingli/config.yaml"
    if os.path.exists(mingli_cfg):
        with open(mingli_cfg) as f:
            cfg = yaml.safe_load(f) or {}
        model = cfg.get('model', {})
        if not model.get('default'):
            issues.append("DRIFT: model.default 缺失")
        if not cfg.get('fallback_providers'):
            issues.append("DRIFT: fallback_providers 为空")

    if issues:
        for i in issues:
            log(f"L3: {i}")
        return len(issues)
    return 0

# ═══════════════ 主流程 ═══════════════
def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"

    if cmd == "seal":
        print("🔐 创建封印...")
        seal_create()

    elif cmd == "check":
        # 完整巡检
        l1 = seal_permissions()
        l2 = seal_check()
        if isinstance(l2, int): l2_issues = l2
        else: l2_issues = 0
        l3 = check_drift()

        total = len(l1) + l2_issues + l3
        if total > 0:
            print(f"🚨 {total} 个问题 (L1:{len(l1)} L2:{l2_issues} L3:{l3})")
            return 1
        else:
            return 0  # 静默

    elif cmd == "restore":
        print("🔧 强制恢复封印...")
        return seal_restore()

    elif cmd == "status":
        manifest = load_manifest()
        if not manifest:
            print("❌ 无封印")
            return 1
        print(f"📋 封印创建于: {manifest['created']}")
        print(f"   受保护文件: {len(manifest['files'])} 个")
        for path, info in sorted(manifest["files"].items()):
            exists = "✅" if os.path.exists(path) else "❌"
            match = ""
            if os.path.exists(path):
                current = sha256(path)
                sealed = info["sha256"]
                match = "✓" if current == sealed else "✗ 篡改!"
            print(f"   {exists} {info['desc']}: {match}")

    else:
        print(f"用法: {sys.argv[0]} [seal|check|restore|status]")
        return 1

    return 0

if __name__ == "__main__":
    sys.exit(main())
