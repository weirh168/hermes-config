#!/usr/bin/env python3
"""
微信 iLink 会话守护 — 检测会话过期并提示重新扫码续期
用法:
  python wx-session-guard.py          # 检查一次
  python wx-session-guard.py --force  # 强制重新生成扫码二维码
"""
import os, sys, re, json, time, subprocess, datetime, shutil

HERMES_HOME = "C:/Users/P15/AppData/Local/hermes"
LOG = os.path.join(HERMES_HOME, "logs", "gateway.log")
STATE = os.path.join(HERMES_HOME, ".wx_session_guard.json")

def load_state():
    if os.path.exists(STATE):
        try:
            return json.load(open(STATE, encoding="utf-8"))
        except:
            pass
    return {"last_expired_at": "", "notified": False}

def save_state(st):
    json.dump(st, open(STATE, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

def get_last_weixin_status():
    """读取微信日志最后连接状态"""
    if not os.path.exists(LOG):
        return "unknown"
    with open(LOG, encoding="utf-8", errors="replace") as f:
        lines = f.readlines()[-500:]
    # 找最近的 Connected 或 Session expired
    last_status = ""
    for l in lines:
        if ("weixin" in l.lower() or "Weixin" in l) and (
            "Connected" in l or "Session expired" in l or "errcode=-14" in l
            or "Disconnected" in l or "Disconnected" in l
        ):
            last_status = l
    return last_status

def check_session():
    last = get_last_weixin_status()
    if not last:
        print("NO|无微信日志")
        return
    
    if "Session expired" in last or "errcode=-14" in last or "errcode -14" in last:
        print("EXPIRED|微信会话已过期: " + last.strip())
        # 过期时自动生成新二维码
        print("正在自动生成新扫码二维码...")
        force_rescan()
        return "expired"
    elif "Connected" in last:
        print("OK|微信连接正常")
        return "ok"
    else:
        print("UNKNOWN|" + last.strip())
        return "unknown"

def apply_new_credentials(creds):
    """应用新微信凭据到配置并重启gateway"""
    import yaml
    fp = os.path.join(HERMES_HOME, ".env")
    os.chmod(fp, 0o600)
    txt = open(fp, encoding="utf-8").read()
    
    # 更新微信变量
    import re
    def set_env(name, value):
        nonlocal txt
        if re.search(rf"^{name}=", txt, re.M):
            txt = re.sub(rf"^{name}=.*$", f"{name}={value}", txt, flags=re.M)
        else:
            txt += f"\n{name}={value}"
    
    set_env("WEIXIN_ACCOUNT_ID", creds["account_id"])
    set_env("WEIXIN_TOKEN", creds["token"])
    if creds.get("base_url"):
        set_env("WEIXIN_BASE_URL", creds["base_url"])
    open(fp, "w", encoding="utf-8").write(txt)
    os.chmod(fp, 0o600)
    print("✓ 已更新 .env 微信凭据")
    
    # 重启 default gateway
    print("正在重启 default gateway 应用新凭据...")
    subprocess.run(["bash", "-c", f"cd {HERMES_HOME} && HERMES_HOME={HERMES_HOME} hermes gateway restart"],
                   capture_output=True, text=True, timeout=30)
    print("✓ 已重启 gateway")

def force_rescan():
    """强制生成新的扫码二维码"""
    print("=== 生成新微信扫码二维码 ===")
    try:
        sys.path.insert(0, "C:/Users/P15/.local/share/uv/tools/hermes-agent/lib/python3.12/site-packages")
        import asyncio
        from gateway.platforms.weixin import qr_login
        
        async def do_login():
            return await qr_login(HERMES_HOME)
        
        creds = asyncio.run(do_login())
        if creds:
            with open("/tmp/wx_creds.json", "w") as f:
                json.dump(creds, f, ensure_ascii=False, indent=2)
            print("SUCCESS|扫码成功, 新凭据已保存")
            apply_new_credentials(creds)
            return creds
        else:
            print("FAIL|扫码失败或超时")
    except Exception as e:
        print(f"ERROR|{e}")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--force":
        force_rescan()
    else:
        check_session()
