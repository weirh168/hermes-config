#!/usr/bin/env python3
"""
Multi-Agent Coordinator
跨 Profile 协作协调器
- 监听事件总线
- 分发任务到对应 Agent
- 收集结果并汇总
"""
import json
import os
import sys
import subprocess
from pathlib import Path
from datetime import datetime

BASE_DIR = Path.home() / ".hermes"
EVENTS_DIR = BASE_DIR / "shared_events"
COORDINATOR_LOG = BASE_DIR / "logs" / "coordinator.log"

def log(msg):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] {msg}")
    COORDINATOR_LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(COORDINATOR_LOG, 'a', encoding='utf-8') as f:
        f.write(f"[{timestamp}] {msg}\n")

def find_event_handlers(event_type):
    """查找处理该事件类型的 Skill"""
    skills_dir = BASE_DIR / "skills"
    handlers = []
    
    for skill_file in skills_dir.rglob("*.py"):
        try:
            with open(skill_file, 'r', encoding='utf-8') as f:
                content = f.read()
                if event_type in content.lower():
                    handlers.append(str(skill_file))
        except:
            continue
    
    return handlers

def process_event(event_file, sender):
    """处理单个事件"""
    try:
        with open(event_file, 'r', encoding='utf-8') as f:
            event = json.load(f)
    except:
        return False
    
    event_type = event.get('type', '')
    content = event.get('content', {})
    
    log(f"处理事件: {event_type} from {event.get('sender', 'unknown')}")
    
    # 根据事件类型路由到不同 Agent
    routes = {
        'knowledge': 'mingli',  # 知识类事件 → 命理 Agent
        'fengshui': 'fengshui',  # 风水类 → 风水 Agent
        'marketing': 'sauerkraut',  # 营销类 → 酸菜 Agent
        'query': 'default',  # 查询类 → 默认 Agent
        'task': 'default',  # 任务类 → 默认 Agent
    }
    
    target_agent = routes.get(event_type, 'default')
    log(f"路由到: {target_agent}")
    
    # 执行处理（这里可以调用对应的 Hermes profile）
    # 实际实现需要通过 hermes CLI 或 API 调用
    
    # 标记已处理
    processed_dir = EVENTS_DIR / "processed"
    processed_file = processed_dir / event_file.name
    try:
        event_file.rename(processed_file)
    except:
        pass
    
    return True

def run_coordinator_cycle():
    """执行一次协调循环"""
    log("=== 开始协调循环 ===")
    
    # 检查 incoming 事件
    incoming_dir = EVENTS_DIR / "incoming"
    events = list(incoming_dir.glob("*.json"))
    
    if not events:
        log("无待处理事件")
        return
    
    log(f"发现 {len(events)} 个待处理事件")
    
    for event_file in events:
        process_event(event_file, 'coordinator')

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--cycle', action='store_true', help='执行单次协调循环')
    parser.add_argument('--daemon', action='store_true', help='以守护进程模式运行')
    args = parser.parse_args()
    
    if args.cycle:
        run_coordinator_cycle()
    elif args.daemon:
        import time
        log("启动协调器守护进程")
        while True:
            try:
                run_coordinator_cycle()
            except Exception as e:
                log(f"错误: {e}")
            time.sleep(60)  # 每分钟检查一次
    else:
        print("用法: python coordinator.py [--cycle | --daemon]")
        sys.exit(1)