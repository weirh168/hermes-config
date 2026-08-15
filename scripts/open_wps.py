#!/usr/bin/env python3
"""
在 WSL 中打开 Windows WPS 文档（全自动，多方案兜底）
用法: open_wps.py <docx文件路径>
"""
import subprocess, sys, os, time

def open_wps(docx_path):
    """多方案尝试打开WPS"""
    # 查找最新版WPS
    wps_base = "C:/Program Files (x86)/Kingsoft/WPS Office"
    versions = sorted(os.listdir(wps_base)) if os.path.exists(wps_base) else []
    wps_vers = [v for v in versions if v[0].isdigit()]
    latest = wps_vers[-1] if wps_vers else "12.1.0.26895"
    wps_exe = f"C:\\Program Files (x86)\\Kingsoft\\WPS Office\\{latest}\\office6\\wps.exe"
    
    # 转换路径为 Windows 格式
    win_docx = docx_path.replace("E:", "E:").replace("/", "\\")

    # 方案A: powershell（最可靠）
    try:
        ps_cmd = f'Start-Process "{wps_exe}" -ArgumentList "{win_docx}"'
        subprocess.Popen(
            ["powershell.exe", "-Command", ps_cmd],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        time.sleep(1)
        # 检查是否启动成功
        r = subprocess.run(
            ["powershell.exe", "-Command", "Get-Process wps -ErrorAction SilentlyContinue | Measure-Object | Select-Object -ExpandProperty Count"],
            capture_output=True, text=True, timeout=5
        )
        count = int(r.stdout.strip()) if r.stdout.strip().isdigit() else 0
        if count > 0:
            print(f"✅ WPS 已打开（powershell方案，进程数:{count}）")
            return True
    except Exception:
        pass

    # 方案B: cmd.exe + cwd（备选）
    try:
        subprocess.Popen(
            ['start', '""', wps_exe, win_docx],
            shell=True, executable="C:/Windows/System32/cmd.exe",
            cwd="C:/", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        time.sleep(1)
        r = subprocess.run(
            ["powershell.exe", "-Command", "Get-Process wps -ErrorAction SilentlyContinue | Measure-Object | Select-Object -ExpandProperty Count"],
            capture_output=True, text=True, timeout=5
        )
        count = int(r.stdout.strip()) if r.stdout.strip().isdigit() else 0
        if count > 0:
            print(f"✅ WPS 已打开（cmd方案，进程数:{count}）")
            return True
    except Exception:
        pass

    # 方案C: 直接调用 wps.exe（最后尝试）
    try:
        wps_linux = wps_exe.replace("C:", "C:").replace("\\", "/")
        subprocess.Popen([wps_linux, docx_path],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1)
        r = subprocess.run(
            ["powershell.exe", "-Command", "Get-Process wps -ErrorAction SilentlyContinue | Measure-Object | Select-Object -ExpandProperty Count"],
            capture_output=True, text=True, timeout=5
        )
        count = int(r.stdout.strip()) if r.stdout.strip().isdigit() else 0
        if count > 0:
            print(f"✅ WPS 已打开（直调方案，进程数:{count}）")
            return True
    except Exception:
        pass

    print("❌ WPS 打开失败，所有方案均未检测到WPS进程")
    return False

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: open_wps.py <docx文件路径>")
        sys.exit(1)
    open_wps(sys.argv[1])
