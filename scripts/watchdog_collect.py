#!/usr/bin/env python3
"""采集任务看门狗 — 自动检测失败并重试"""
import subprocess, os, sys, json, time
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed

WATCHDOG_LOG = "C:/Users/P15/AppData/Local/hermes/cron/output/watchdog_log.json"
MAX_RETRIES = 3
RETRY_DELAY = 60  # seconds between retries

def load_log():
    if os.path.exists(WATCHDOG_LOG):
        with open(WATCHDOG_LOG) as f:
            return json.load(f)
    return {}

def save_log(log):
    os.makedirs(os.path.dirname(WATCHDOG_LOG), exist_ok=True)
    with open(WATCHDOG_LOG, 'w') as f:
        json.dump(log, f, indent=2)

def check_and_run(script_info, script_name, profile="fengshui"):
    script_path = script_info[0]
    log = load_log()
    now = datetime.now()
    last_run = log.get(script_name, {})
    last_time = last_run.get("last_success", "")
    
    # 检查上次成功运行是否在24小时内
    if last_time:
        last_dt = datetime.fromisoformat(last_time)
        if now - last_dt < timedelta(hours=24):
            return  # 24小时内成功过，跳过
    
    print(f"[{now.strftime('%H:%M:%S')}] 🔍 {script_name} 需要运行")
    
    for attempt in range(1, MAX_RETRIES + 1):
        print(f"   尝试 {attempt}/{MAX_RETRIES}...")
        try:
            cmd = ["python3", script_path]
            if len(script_info) > 2:
                cmd.extend(script_info[2])  # extra args
            result = subprocess.run(
                cmd,
                capture_output=True, text=True, timeout=600
            )
            if result.returncode == 0:
                print(f"   ✅ {script_name} 成功")
                log[script_name] = {
                    "last_success": now.isoformat(),
                    "last_attempt": now.isoformat(),
                    "success": True
                }
                save_log(log)
                return
            else:
                print(f"   ❌ 尝试 {attempt} 失败: {result.stderr[-100:]}")
        except subprocess.TimeoutExpired:
            print(f"   ⏰ 尝试 {attempt} 超时")
        except Exception as e:
            print(f"   ❌ 尝试 {attempt} 异常: {str(e)[:60]}")
        
        if attempt < MAX_RETRIES:
            time.sleep(RETRY_DELAY)
    
    log[script_name] = {
        "last_attempt": now.isoformat(),
        "last_error": result.stderr[-200:] if 'result' in dir() else "unknown",
        "success": False,
        "retries": MAX_RETRIES
    }
    save_log(log)
    print(f"   ❌ {script_name} 全部 {MAX_RETRIES} 次重试失败")

if __name__ == "__main__":
    scripts = [
        # fengshui 采集
        ("C:/Users/P15/AppData/Local/hermes/profiles/fengshui/scripts/collect_images.py", "fengshui_图片采集"),
        ("C:/Users/P15/AppData/Local/hermes/profiles/fengshui/scripts/daily_vision.py", "fengshui_图片标注", ["25"]),
        ("C:/Users/P15/AppData/Local/hermes/profiles/fengshui/scripts/last30days.py", "fengshui_热点采集"),
        ("C:/Users/P15/AppData/Local/hermes/profiles/fengshui/scripts/fengshui-wechat-collect.py", "fengshui_文章收集"),
        ("C:/Users/P15/AppData/Local/hermes/profiles/fengshui/scripts/daily_report.py", "fengshui_微信日报"),
        # default 采集
        ("C:/Users/P15/AppData/Local/hermes/scripts/sauerkraut-knowledge-collect.py", "default_网络积累"),
        ("C:/Users/P15/AppData/Local/hermes/scripts/sauerkraut-scraper.py", "default_竞品采集"),
        ("C:/Users/P15/AppData/Local/hermes/scripts/sauerkraut-video-inspo.py", "default_视频素材"),
        # mingli 采集
        ("C:/Users/P15/AppData/Local/hermes/profiles/mingli/scripts/mingli_collect.py", "mingli_命理知识采集"),
        ("C:/Users/P15/AppData/Local/hermes/profiles/mingli/scripts/last30days.py", "mingli_热点采集"),
    ]
    
    print(f"🔍 看门狗启动 - {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"   监控 {len(scripts)} 个采集任务, 最长重试 {MAX_RETRIES} 次")
    print(f"   并行执行模式 (ThreadPool)\\n")
    
    # 并行执行所有检查，加快速度避免 Cron 超时 (120s)
    with ThreadPoolExecutor(max_workers=6) as executor:
        futures = {executor.submit(check_and_run, info, info[1]): info[1] for info in scripts}
        for future in as_completed(futures):
            name = futures[future]
            try:
                future.result(timeout=600)
            except Exception as e:
                print(f"   ❌ {name} 线程异常: {str(e)[:80]}")
    
    print(f"\\n✅ 看门狗本轮完成")
