#!/usr/bin/env python3
"""
Event Bus - Agent 间事件总线
让不同 Profile 的 Agent 能够共享知识和传递任务
"""
import json
import os
import time
import hashlib
from pathlib import Path
from datetime import datetime

BASE_DIR = Path.home() / ".hermes"
EVENTS_DIR = BASE_DIR / "shared_events"
INCOMING = EVENTS_DIR / "incoming"
OUTGOING = EVENTS_DIR / "outgoing"
PROCESSED = EVENTS_DIR / "processed"
LOCK_DIR = BASE_DIR / "shared_locks"

def ensure_dirs():
    for d in [INCOMING, OUTGOING, PROCESSED, LOCK_DIR]:
        d.mkdir(parents=True, exist_ok=True)

def generate_event_id(event_type, sender, content_hash):
    """生成唯一事件ID"""
    raw = f"{event_type}-{sender}-{content_hash}-{time.time()}"
    return hashlib.md5(raw.encode()).hexdigest()[:12]

def publish_event(event_type: str, sender: str, content: dict, priority: str = "normal"):
    """
    发布事件到其他 Agent
    event_type: 事件类型 (knowledge, task, alert, query)
    sender: 发送者 (default, mingli, fengshui, sauerkraut)
    content: 事件内容
    priority: 优先级 (high, normal, low)
    """
    ensure_dirs()
    
    event = {
        "id": generate_event_id(event_type, sender, content.get("title", "")),
        "type": event_type,
        "sender": sender,
        "content": content,
        "priority": priority,
        "timestamp": datetime.now().isoformat(),
        "status": "pending"
    }
    
    # 写入 incoming 目录
    event_file = INCOMING / f"{event['id']}.json"
    with open(event_file, 'w', encoding='utf-8') as f:
        json.dump(event, f, ensure_ascii=False, indent=2)
    
    print(f"📤 事件已发布: {event_type} | {event['id']}")
    return event['id']

def consume_events(sender: str, event_type: str = None, limit: int = 10):
    """
    消费事件（Agent 读取其他 Agent 的事件）
    """
    ensure_dirs()
    
    events = []
    for event_file in sorted(INCOMING.glob("*.json"), key=lambda x: x.stat().st_mtime):
        try:
            with open(event_file, 'r', encoding='utf-8') as f:
                event = json.load(f)
            
            # 过滤：不是自己发的 + 可选过滤类型
            if event['sender'] == sender:
                continue
            if event_type and event['type'] != event_type:
                continue
            
            events.append((event_file, event))
            if len(events) >= limit:
                break
        except:
            continue
    
    return events

def mark_processed(event_file: Path):
    """标记事件已处理"""
    try:
        # 移动到 processed 目录
        processed_file = PROCESSED / event_file.name
        event_file.rename(processed_file)
    except:
        pass

def get_knowledge_sync(sender: str, namespace: str):
    """
    同步知识库给指定 Agent
    每个 Agent 可以订阅其他 Agent 的知识
    """
    ensure_dirs()
    
    knowledge_file = BASE_DIR / "shared_knowledge" / "master" / f"{namespace}.json"
    if not knowledge_file.exists():
        return []
    
    with open(knowledge_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # 过滤：只有 sender 可以访问的内容
    shared_knowledge = []
    for item in data.get("items", []):
        if item.get("accessible_by") is None or sender in item.get("accessible_by", []):
            shared_knowledge.append(item)
    
    return shared_knowledge

def sync_knowledge(namespace: str, sender: str, items: list, accessible_by: list = None):
    """
    同步知识到共享知识库
    namespace: 知识分类 (life, fengshui, sauerkraut, general)
    accessible_by: 允许访问的 Agent 列表（None 表示公开）
    """
    ensure_dirs()
    
    knowledge_dir = BASE_DIR / "shared_knowledge" / "master"
    knowledge_dir.mkdir(parents=True, exist_ok=True)
    
    knowledge_file = knowledge_dir / f"{namespace}.json"
    
    if knowledge_file.exists():
        with open(knowledge_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
    else:
        data = {"namespace": namespace, "items": [], "version": 1}
    
    # 添加新条目
    for item in items:
        item["source_agent"] = sender
        item["timestamp"] = datetime.now().isoformat()
        if "accessible_by" not in item:
            item["accessible_by"] = accessible_by
        data["items"].append(item)
    
    data["version"] += 1
    
    with open(knowledge_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    print(f"📚 知识已同步: {namespace} | {len(items)} 条")
    return True

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        cmd = sys.argv[1]
        if cmd == "publish":
            event_type = sys.argv[2] if len(sys.argv) > 2 else "general"
            content = {"title": "Test Event", "data": "Hello from CLI"}
            publish_event(event_type, "test", content)
        elif cmd == "consume":
            sender = sys.argv[2] if len(sys.argv) > 2 else "default"
            events = consume_events(sender)
            for ef, ev in events:
                print(f"  - {ev['type']}: {ev['content'].get('title', '')}")
                mark_processed(ef)