#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
荣浩说易 · 剪映自动成片（Windows端 pyautogui）
"""

import os, sys, time, subprocess

WIN_USER = os.environ.get('USERNAME', 'P15')
JY_EXE = f"C:\\Users\\{WIN_USER}\\AppData\\Local\\JianyingPro\\Apps\\JianyingPro.exe"
ARTICLE = f"C:\\Users\\{WIN_USER}\\AppData\\Local\\Temp\\jy_article.txt"
LOG_FILE = f"C:\\Users\\{WIN_USER}\\AppData\\Local\\Temp\\jy_py_log.txt"

def log(msg):
    with open(LOG_FILE, 'a', encoding='utf-8') as f:
        f.write(f"[{time.strftime('%H:%M:%S')}] {msg}\n")
    print(f"  [{time.strftime('%H:%M:%S')}] {msg}")

class JianyingAuto:
    def __init__(self):
        import pyautogui
        self.p = pyautogui
        self.p.FAILSAFE = True
        self.p.PAUSE = 0.5
    
    def wait_and_click(self, image_path, timeout=30, confidence=0.8):
        """等待按钮出现并点击"""
        for i in range(timeout):
            pos = self.p.locateOnScreen(image_path, confidence=confidence)
            if pos:
                center = self.p.center(pos)
                self.p.click(center)
                return True
            time.sleep(1)
        return False
    
    def run(self):
        log("=== 剪映自动成片 START ===")
        
        # 1. 关闭已有剪映
        log("关闭已有剪映...")
        os.system('taskkill /f /im JianyingPro.exe 2>nul')
        time.sleep(3)
        
        # 2. 启动剪映
        log("启动剪映...")
        subprocess.Popen([JY_EXE], cwd="C:\\")
        time.sleep(15)
        
        # 3. 点击"图文成片"
        # 剪映主界面，"图文成片"按钮通常在左侧中间
        log("寻找图文成片按钮...")
        self.p.hotkey('ctrl', 'alt', 'n')  # 快捷键
        time.sleep(2)
        
        # 4. 粘贴文案
        if os.path.exists(ARTICLE):
            with open(ARTICLE, 'r', encoding='utf-8') as f:
                text = f.read()
            log(f"文案已读取: {len(text)}字")
            
            # 点击输入框（通常在主界面中央偏上）
            screen_w, screen_h = self.p.size()
            self.p.click(screen_w // 2, screen_h // 3)
            time.sleep(1)
            
            # 全选+删除+粘贴
            self.p.hotkey('ctrl', 'a')
            time.sleep(0.3)
            self.p.press('delete')
            time.sleep(0.3)
            self.p.write(text, interval=0.02)
            log("文案已粘贴")
        else:
            log(f"⚠️ 未找到文案: {ARTICLE}")
        
        # 5. 点击"生成视频"按钮
        time.sleep(2)
        log("点击生成视频...")
        self.p.press('enter')
        
        # 6. 等待AI生成（约30-60秒）
        log("等待AI生成中...（约1分钟）")
        time.sleep(60)
        
        # 7. 导出视频 (Ctrl+E)
        log("导出视频...")
        self.p.hotkey('ctrl', 'e')
        time.sleep(3)
        
        # 8. 确认导出
        self.p.press('enter')
        log("=== 导出中...（约1分钟） ===")
        time.sleep(60)
        
        log("=== DONE ===")


if __name__ == "__main__":
    J = JianyingAuto()
    J.run()
