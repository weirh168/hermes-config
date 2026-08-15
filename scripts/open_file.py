#!/usr/bin/env python3
"""
在 WSL 中打开 Windows 文件（自动识别类型，多方案兜底）
用法: open_file.py <文件路径>
自动识别: .docx→WPS | .png/.jpg/.jpeg/.webp→照片查看器 | 其他→系统默认
"""
import subprocess, sys, os, time

def is_image(path):
    return any(path.lower().endswith(ext) for ext in ['.png', '.jpg', '.jpeg', '.webp', '.gif', '.bmp'])

def to_win_path(wsl_path):
    """WSL路径转Windows路径"""
    path = wsl_path.strip()
    for mnt, win in [('C:/', 'C:\\'), ('D:/', 'D:\\'),
                     ('E:/', 'E:\\'), ('F:/', 'F:\\')]:
        if path.startswith(mnt):
            return win + path[len(mnt):].replace('/', '\\')
    # 如果已经是Windows格式
    if ':' in path and '\\' in path:
        return path
    return path

def open_file(file_path):
    """自动识别类型并打开"""
    win_path = to_win_path(file_path)
    ext = os.path.splitext(file_path)[1].lower()

    # === 图片 → Windows照片查看器 ===
    if is_image(file_path):
        try:
            # 方案A: powershell启动默认图片查看器
            subprocess.Popen(
                ['powershell.exe', '-Command',
                 f'Start-Process "{win_path}"'],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(1)
            print(f"✅ 已打开图片: {os.path.basename(file_path)}")
            return True
        except Exception as e:
            print(f"  powershell方案失败: {e}")

        try:
            # 方案B: cmd.exe + cwd
            subprocess.Popen(
                ['start', '""', win_path],
                shell=True, executable="C:/Windows/System32/cmd.exe",
                cwd="C:/", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            print(f"✅ 已打开图片（cmd方案）")
            return True
        except Exception:
            pass

        print("❌ 图片打开失败")
        return False

    # === DOCX → WPS ===
    if ext == '.docx':
        return open_wps_with_wps(win_path, file_path)

    # === 其他 → 系统默认打开 ===
    try:
        subprocess.Popen(
            ['powershell.exe', '-Command', f'Start-Process "{win_path}"'],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print(f"✅ 已打开: {os.path.basename(file_path)}")
        return True
    except Exception:
        print(f"❌ 打开失败")
        return False

def open_wps_with_wps(win_path, orig_path):
    """用WPS打开docx文件"""
    wps_base = "C:/Program Files (x86)/Kingsoft/WPS Office"
    versions = sorted(os.listdir(wps_base)) if os.path.exists(wps_base) else []
    wps_vers = [v for v in versions if v[0].isdigit()]
    latest = wps_vers[-1] if wps_vers else "12.1.0.26895"
    wps_exe = f"C:\\Program Files (x86)\\Kingsoft\\WPS Office\\{latest}\\office6\\wps.exe"

    # 方案A: powershell
    try:
        ps_cmd = f'Start-Process "{wps_exe}" -ArgumentList "{win_path}"'
        subprocess.Popen(["powershell.exe", "-Command", ps_cmd],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1)
        r = subprocess.run(["powershell.exe", "-Command",
            "Get-Process wps -ErrorAction SilentlyContinue | Measure-Object | Select-Object -ExpandProperty Count"],
            capture_output=True, text=True, timeout=5)
        count = int(r.stdout.strip()) if r.stdout.strip().isdigit() else 0
        if count > 0:
            print(f"✅ WPS 已打开（进程数:{count}）")
            return True
    except Exception:
        pass

    # 方案B: cmd
    try:
        subprocess.Popen(['start', '""', wps_exe, win_path],
            shell=True, executable="C:/Windows/System32/cmd.exe",
            cwd="C:/", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1)
        r = subprocess.run(["powershell.exe", "-Command",
            "Get-Process wps -ErrorAction SilentlyContinue | Measure-Object | Select-Object -ExpandProperty Count"],
            capture_output=True, text=True, timeout=5)
        count = int(r.stdout.strip()) if r.stdout.strip().isdigit() else 0
        if count > 0:
            print(f"✅ WPS 已打开（cmd方案，进程数:{count}）")
            return True
    except Exception:
        pass

    # 方案C: 直调
    try:
        wps_linux = wps_exe.replace("C:", "C:").replace("\\", "/")
        subprocess.Popen([wps_linux, orig_path],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1)
        r = subprocess.run(["powershell.exe", "-Command",
            "Get-Process wps -ErrorAction SilentlyContinue | Measure-Object | Select-Object -ExpandProperty Count"],
            capture_output=True, text=True, timeout=5)
        count = int(r.stdout.strip()) if r.stdout.strip().isdigit() else 0
        if count > 0:
            print(f"✅ WPS 已打开（直调方案，进程数:{count}）")
            return True
    except Exception:
        pass

    print("❌ WPS 打开失败")
    return False

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: open_file.py <文件路径>")
        print("支持: .docx→WPS | .png/.jpg→照片查看器 | 其他→系统默认")
        sys.exit(1)
    open_file(sys.argv[1])
