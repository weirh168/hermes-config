#!/usr/bin/env python3
"""WPS COM生成器 — WSL调用Windows端WPS生成PPT/Excel"""
import subprocess, sys

WIN_PYTHON = "C:\\Users\\P15\\AppData\\Local\\Programs\\Python\\Python310\\python.exe"
WIN_SCRIPT = "C:\\Users\\P15\\Downloads\\wps_com_gen.py"

def win_path(path):
    path = path.replace("C:/", "C:\\").replace("E:/", "E:\\").replace("/", "\\")
    return path

def _run_win(args):
    """通过cmd.exe执行Windows命令"""
    full_args = ["cmd.exe", "/c"] + args
    r = subprocess.run(full_args, capture_output=True, text=False, timeout=30)
    try:
        return r.stdout.decode("gbk", errors="ignore") or r.stderr.decode("gbk", errors="ignore")
    except:
        return str(r.stdout or r.stderr)

def gen_ppt(title, output_path):
    wp = win_path(output_path)
    return _run_win([WIN_PYTHON, WIN_SCRIPT, "ppt", title, wp])

def gen_excel(headers, data, output_path):
    wp = win_path(output_path)
    return _run_win([WIN_PYTHON, WIN_SCRIPT, "excel", wp])

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "excel"
    out = sys.argv[2] if len(sys.argv) > 2 else "E:/课程/每日内容/test.xlsx"
    
    if cmd == "ppt":
        r = gen_ppt("测试", out)
    else:
        r = gen_excel([], [], out)
    print(r)
