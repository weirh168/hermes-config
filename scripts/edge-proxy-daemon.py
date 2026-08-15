#!/usr/bin/env python3
"""
Edge TCP代理守护进程 — 自动启动+自动恢复
开机/网关启动时自动拉起，崩溃后自动重启
"""
import subprocess, time, sys, os

PROXY_SCRIPT = "C:/Users/P15/AppData/Local/Temp/tcp_proxy.ps1"
EDGE_PORT = 9222
PROXY_PORT = 19222
CHECK_CMD = ["powershell.exe", "-Command", f"netsh interface portproxy show v4tov4 | findstr {PROXY_PORT}"]
START_PROXY = ["powershell.exe", "-WindowStyle", "Hidden", "-Command",
    f'Start-Process powershell -ArgumentList \'-ExecutionPolicy Bypass -File "{PROXY_SCRIPT}"\' -WindowStyle Hidden']

def edge_alive():
    """检查Edge调试端口是否活着"""
    try:
        r = subprocess.run(["powershell.exe", "-Command",
            f"netstat -ano | findstr 127.0.0.1:{EDGE_PORT}"],
            capture_output=True, text=True, timeout=5)
        return "LISTENING" in r.stdout
    except:
        return False

def proxy_alive():
    """检查TCP代理是否活着"""
    try:
        WIN_IP = open("/etc/resolv.conf").read().split("nameserver ")[1].split("\n")[0]
        import urllib.request
        urllib.request.urlopen(f"http://{WIN_IP}:{PROXY_PORT}/json/version", timeout=3)
        return True
    except:
        return False

def start_proxy():
    """启动TCP代理"""
    subprocess.run(START_PROXY, capture_output=True, timeout=10)
    time.sleep(2)
    return proxy_alive()

def ensure_edge_debug():
    """如果Edge调试端口没开，尝试提醒（不做自动打开）"""
    if not edge_alive():
        print("⚠️ Edge调试端口未开启，请在Windows运行:")
        print("   msedge.exe --remote-debugging-port=9222")
        return False
    return True

if __name__ == "__main__":
    print("🔧 Edge TCP代理守护进程 v1.0")
    
    # 先检查Edge
    if not ensure_edge_debug():
        sys.exit(1)
    
    # 启动或恢复代理
    if not proxy_alive():
        print("  启动TCP代理...")
        if start_proxy():
            print("  ✅ 代理启动成功")
        else:
            print("  ❌ 代理启动失败")
            sys.exit(1)
    else:
        print("  ✅ TCP代理运行中")
    
    # 加入守护循环（gateway模式下运行）
    if "--daemon" in sys.argv:
        print("  守护模式启动，每30秒检查一次")
        while True:
            time.sleep(30)
            if not proxy_alive():
                print("  ⚠️ 代理断开，尝试重启...")
                if start_proxy():
                    print("  ✅ 代理已恢复")
                else:
                    print("  ❌ 代理恢复失败")
            if not edge_alive():
                print("  ⚠️ Edge调试端口断开")
