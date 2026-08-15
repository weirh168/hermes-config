#!/usr/bin/env python3
"""Windows Edge端口代理 — 开机自动启动"""
import subprocess, time

# 保持PowerShell TCP代理运行
ps_script = "C:/Users/P15/AppData/Local/Temp/tcp_proxy.ps1"
cmd = ["powershell.exe", "-ExecutionPolicy", "Bypass", "-File", ps_script]

while True:
    try:
        p = subprocess.Popen(cmd)
        p.wait()
    except:
        time.sleep(5)

