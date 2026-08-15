#!/usr/bin/env python3
"""
环境同步守护 — 确保电脑端&微信端共享同一数据源
每次Gateway启动时运行，Cron每30分钟运行
"""
import os, shutil, re, json

# HERMES_HOME-aware 路径助手 (Windows: C:SERSP15APPDATAocalhermes)
def _h(*parts):
    return os.path.join(os.environ.get("hermes_home", os.path.expanduser("~/.hermes")), *parts)

GLOBAL_ENV = _h(".env")
# 独立文件是备用密钥的唯一来源，不从 .env 同步
# 主密钥（DEEPSEEK, KIMI）仍在 .env，正向同步到独立文件方便脚本调用
# 备用密钥（AGNES）仅存在独立文件，.env 中不保留
INDEPENDENT_KEYS = {
    "AGNES_API_KEY": _h("agnes.env"),
}
# 主密钥仍从 .env 同步到独立文件（兼容旧脚本）
SYNCED_KEYS = {
    "DEEPSEEK_API_KEY": _h("deepseek.env"),
    "KIMI_CN_API_KEY": _h("kimi.env"),
}
PROFILE_SKILLS = _h("profiles", "mingli", "skills")
GLOBAL_SKILLS = _h("skills")
CORE_SKILLS = [
    "mingli-pipeline", "mingli-rules", "bazi-analysis-format",
    "bazi-analysis-template", "xingming-xue", "sushi-faze",
    "mangpai-duanming", "mingli-marketing-system"
]

log = []

def sync_keys():
    """从全局.env同步主密钥到独立文件（备用密钥不碰）"""
    if not os.path.exists(GLOBAL_ENV):
        log.append("GLOBAL_ENV MISSING")
        return
    
    with open(GLOBAL_ENV) as f:
        env_content = f.read()
    
    for key_name, key_path in SYNCED_KEYS.items():
        m = re.search(rf'{key_name}=["\']?(.+?)["\']?\s*$', env_content, re.M)
        if not m:
            continue
        new_key = m.group(1).strip()
        old_key = ""
        if os.path.exists(key_path):
            with open(key_path) as f:
                old_key = f.read().strip()
        if new_key != old_key:
            with open(key_path, 'w') as f:
                f.write(new_key)
            log.append(f"KEY_SYNC: {key_name} ({new_key[-4:]})")

def sync_skills():
    """同步核心skills到profile"""
    for skill in CORE_SKILLS:
        src = os.path.join(GLOBAL_SKILLS, skill, "SKILL.md")
        dst_dir = os.path.join(PROFILE_SKILLS, skill)
        dst = os.path.join(dst_dir, "SKILL.md")
        if not os.path.exists(src):
            log.append(f"SKILL_SRC_MISSING: {skill}")
            continue
        if not os.path.exists(dst) or os.path.getsize(dst) != os.path.getsize(src):
            os.makedirs(dst_dir, exist_ok=True)
            shutil.copy2(src, dst)
            # Copy entire skill directory for completeness
            for item in os.listdir(os.path.dirname(src)):
                s = os.path.join(os.path.dirname(src), item)
                d = os.path.join(dst_dir, item)
                if os.path.isfile(s) and not os.path.exists(d):
                    shutil.copy2(s, d)
            log.append(f"SKILL_SYNC: {skill}")

def sync_wechat_router():
    """确保微信路由器使用最新的key加载逻辑"""
    router = os.path.expanduser("~/.hermes/scripts/wechat_prefix_router.py")
    if os.path.exists(router):
        with open(router) as f:
            content = f.read()
        if "global .env 兜底" not in content and "~/.hermes/.env" not in content:
            log.append("ROUTER_NEEDS_UPDATE")
        else:
            log.append("ROUTER_OK")

def check_gateway():
    """检查gateway进程"""
    import subprocess, os
    if os.name == "nt":
        # Windows: 用 PowerShell 统计 gateway run 进程数 (tasklist 不含命令行)
        r = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object {$_.CommandLine -match 'gateway run'} | Measure-Object | Select-Object -ExpandProperty Count"],
            capture_output=True, text=True)
        try:
            n = int(r.stdout.strip())
        except ValueError:
            n = 0
        if n > 1:
            log.append(f"GATEWAY_MULTI(OK): {n} processes (default+profiles expected)")
        elif n == 0:
            log.append("GATEWAY_DOWN")
        else:
            log.append("GATEWAY_OK")
    else:
        r = subprocess.run(["pgrep", "-f", "hermes gateway"], capture_output=True, text=True)
        pids = [p for p in r.stdout.strip().split("\n") if p]
        if len(pids) > 1:
            log.append(f"GATEWAY_MULTI: {len(pids)} processes (should be 1)")
        elif len(pids) == 0:
            log.append("GATEWAY_DOWN")
        else:
            log.append("GATEWAY_OK")

def sync_all():
    global log
    log = []
    sync_keys()
    sync_skills()
    sync_wechat_router()
    check_gateway()
    
    ts = __import__('datetime').datetime.now().strftime('%H:%M')
    status = "OK" if all("OK" in l or "SYNC" in l for l in log) else "ISSUES"
    print(f"[{ts}] sync_env: {status}")
    for l in log:
        print(f"  {l}")
    
    # Write log
    log_dir = os.path.join(os.environ.get("HERMES_HOME", os.path.expanduser("~/.hermes")), "logs")
    os.makedirs(log_dir, exist_ok=True)
    with open(os.path.join(log_dir, "sync_env.log"), "a") as f:
        f.write(f"[{ts}] {status}: {'; '.join(log)}\n")
    
    return 0 if status == "OK" else 1

if __name__ == "__main__":
    import sys
    sys.exit(sync_all())
