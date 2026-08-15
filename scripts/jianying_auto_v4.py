#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
剪映自动成片 v4 - 用 pyautogui 定位按钮
流程：截图识别"图文成片"按钮 → 点击 → 粘贴文案 → 生成 → 导出
"""
import os, sys, time, subprocess

WIN_USER = os.environ.get('USERNAME', 'P15')
JY_EXE = f"C:\\Users\\{WIN_USER}\\AppData\\Local\\JianyingPro\\Apps\\JianyingPro.exe"
ARTICLE = f"C:\\Users\\{WIN_USER}\\AppData\\Local\\Temp\\jy_article.txt"
LOG_FILE = f"C:\\Users\\{WIN_USER}\\AppData\\Local\\Temp\\jy_py_log.txt"

def log(msg):
    with open(LOG_FILE, 'a', encoding='utf-8') as f:
        f.write(f"[{time.strftime('%H:%M:%S')}] {msg}\n")
    print(f"[{time.strftime('%H:%M:%S')}] {msg}")

def main():
    import pyautogui
    p = pyautogui
    p.FAILSAFE = True
    p.PAUSE = 0.5
    
    log("=== 剪映自动成片 START ===")
    
    # 1. 关闭旧剪映
    os.system('taskkill /f /im JianyingPro.exe 2>nul')
    time.sleep(3)
    
    # 2. 启动剪映
    log("启动剪映...")
    subprocess.Popen([JY_EXE], cwd="C:\\")
    time.sleep(20)
    
    # 3. 获取屏幕尺寸
    sw, sh = p.size()
    log(f"屏幕: {sw}x{sh}")
    
    # 4. 剪映首页，"图文成片"按钮通常在左侧
    # 尝试按 Ctrl+Alt+N
    log("打开图文成片...")
    p.hotkey('ctrl', 'alt', 'n')
    time.sleep(5)
    
    # 5. 尝试点击画面中央偏上的文字输入区域
    # 图文成片对话框通常是一个模态框，中央是文字输入框
    p.click(sw//2, sh//3)
    time.sleep(1)
    
    # 6. 粘贴文案
    if os.path.exists(ARTICLE):
        with open(ARTICLE, 'r', encoding='utf-8') as f:
            text = f.read().strip()
        log(f"文案: {len(text)}字")
        
        # 全选+删除+粘贴
        p.hotkey('ctrl', 'a')
        time.sleep(0.3)
        p.press('delete')
        time.sleep(0.3)
        p.write(text[:2000], interval=0.01)  # 限制2000字以内
        log("✅ 已粘贴")
    else:
        log(f"❌ 未找到: {ARTICLE}")
        return
    
    # 7. 点击"生成视频"（通常在右下角）
    time.sleep(2)
    log("点击生成视频...")
    p.press('enter')
    time.sleep(1)
    p.press('enter')  # 二次确认
    log("⏳ 生成中...")
    
    # 8. 等待生成（约2分钟）
    for i in range(12):
        time.sleep(10)
        log(f"  等待... {i*10+10}s")
    
    # 9. 导出
    log("导出...")
    p.hotkey('ctrl', 'e')
    time.sleep(5)
    p.press('enter')
    
    log("⏳ 导出中（约1分钟）")
    time.sleep(60)
    log("=== DONE ===")
    
    # 检查导出的文件
    export_dir = f"C:\\Users\\{WIN_USER}\\Videos\\荣浩说易\\"
    if os.path.exists(export_dir):
        files = os.listdir(export_dir)
        log(f"导出目录: {files}")

if __name__ == "__main__":
    main()
