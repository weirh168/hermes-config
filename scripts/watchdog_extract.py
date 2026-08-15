#!/usr/bin/env python3
"""视频提取看门狗 - 进程中断自动重启"""
import subprocess, time, os, sys

SCRIPT = "C:/Users/P15/AppData/Local/hermes/profiles/fengshui/scripts/extract_all.py"
MAX_RESTARTS = 10  # 最多重启10次
CHECK_INTERVAL = 60  # 每60秒检查一次

def count_extracted():
    total = 0
    kb = "E:/课程/国学风水知识库/课程文字"
    if os.path.exists(kb):
        for d in os.listdir(kb):
            dp = os.path.join(kb, d)
            if os.path.isdir(dp):
                total += len([f for f in os.listdir(dp) if f.endswith('.txt') and os.path.getsize(os.path.join(dp,f)) > 100])
    return total

def main():
    restarts = 0
    prev_count = count_extracted()
    
    print(f"看门狗启动 - 当前进度: {prev_count}/495")
    proc = subprocess.Popen([sys.executable, SCRIPT])
    
    while restarts < MAX_RESTARTS:
        time.sleep(CHECK_INTERVAL)
        
        # 检查进程是否还活着
        if proc.poll() is not None:
            current = count_extracted()
            print(f"\n⚠️ 进程中断! (退出码:{proc.returncode})")
            print(f"   进度: {prev_count} → {current}")
            
            if current >= 495:
                print("✅ 全部完成!")
                break
            
            restarts += 1
            print(f"🔄 自动重启 ({restarts}/{MAX_RESTARTS})")
            prev_count = current
            proc = subprocess.Popen([sys.executable, SCRIPT])
        else:
            # 进程正常，检查进度
            current = count_extracted()
            if current > prev_count:
                print(f"📈 {current}/495 (+{current - prev_count})")
                prev_count = current
    
    if proc.poll() is None:
        proc.terminate()
    print(f"\n看门狗退出 (重启{restarts}次, 最终{count_extracted()}/495)")

if __name__ == "__main__":
    main()
