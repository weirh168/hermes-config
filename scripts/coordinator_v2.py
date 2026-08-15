#!/usr/bin/env python3
"""
Coordinator v2 - 协调器（使用 SQLite）
"""
import json
import time
import sys
from pathlib import Path

sys.path.insert(0, str(Path.home() / ".hermes" / "scripts"))
from event_bus_v2 import consume, EventBus

LOG_FILE = Path.home() / ".hermes" / "logs" / "coordinator_v2.log"

def log(msg):
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] {msg}")
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG_FILE, 'a', encoding='utf-8') as f:
        f.write(f"[{timestamp}] {msg}\n")

def process_event(event):
    """处理单个事件"""
    event_type = event['type']
    sender = event['sender']
    content = event['content']
    
    log(f"处理事件: {event_type} from {sender}: {content.get('title', '')}")
    
    # 根据事件类型路由到不同 Agent
    routes = {
        'knowledge': 'mingli',
        'fengshui': 'fengshui', 
        'marketing': 'marketing',
        'query': 'default',
        'task': 'default',
    }
    
    target = routes.get(event_type, 'default')
    log(f"  → 路由到: {target}")
    
    # 标记为已处理
    EventBus().mark_done(event['id'])
    
    return True

def run_cycle():
    """执行一次协调循环"""
    events = consume(limit=10)
    
    if not events:
        return
    
    log(f"发现 {len(events)} 个待处理事件")
    
    for event in events:
        try:
            process_event(event)
        except Exception as e:
            log(f"处理失败: {e}")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--cycle', action='store_true', help='执行单次循环')
    parser.add_argument('--daemon', action='store_true', help='守护进程模式')
    args = parser.parse_args()
    
    if args.cycle:
        run_cycle()
    elif args.daemon:
        log("启动协调器 v2 守护进程")
        while True:
            try:
                run_cycle()
            except Exception as e:
                log(f"错误: {e}")
            time.sleep(5)  # 5秒检查一次
    else:
        print("用法: python3 coordinator_v2.py [--cycle | --daemon]")
        sys.exit(1)