#!/usr/bin/env python3
"""
Skill-based Event Router
技能驱动的事件路由
根据事件类型自动找到对应的 Skill 处理器
"""
import sys
import json
import importlib.util
from pathlib import Path
from event_bus_v2 import publish, consume, get_bus

BASE_DIR = Path.home() / ".hermes"
SKILLS_DIR = BASE_DIR / "skills"

# 事件类型到 Skill 的映射
EVENT_TO_SKILL = {
    "knowledge": "mingli-pipeline",
    "fengshui": "fengshui-write",
    "marketing": "marketing-content",
    "query": "default-assistant",
    "task": "coordinator",
}

def load_skill_handler(skill_name: str):
    """
    加载 Skill 处理器
    返回 handler 函数
    """
    # 方法1: 从 skills 目录加载
    skill_dir = SKILLS_DIR / skill_name
    handler_file = skill_dir / "handler.py"
    
    if handler_file.exists():
        spec = importlib.util.spec_from_file_location(f"handler_{skill_name}", handler_file)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return getattr(module, "handle", None)
    
    # 方法2: 从 SKILL.md 加载
    skill_md = skill_dir / "SKILL.md"
    if skill_md.exists():
        # 解析 SKILL.md，提取 handler 逻辑
        with open(skill_md) as f:
            content = f.read()
        
        # 这里可以解析 SKILL.md 中的处理器定义
        # 简化版：返回一个默认处理器
        def default_handler(event):
            return {"status": "handled", "skill": skill_name, "event": event}
        
        return default_handler
    
    return None

def route_event(event: dict) -> dict:
    """
    路由事件到对应的 Skill
    """
    event_type = event["type"]
    skill_name = EVENT_TO_SKILL.get(event_type, "default")
    
    print(f"  路由: {event_type} → {skill_name}")
    
    handler = load_skill_handler(skill_name)
    
    if handler:
        result = handler(event)
        return result
    else:
        return {"status": "no_handler", "skill": skill_name}

def run_router():
    """运行事件路由器"""
    print("🚀 技能路由启动...")
    
    while True:
        events = consume(limit=5)
        
        for event in events:
            print(f"\n处理事件: {event['type']} | {event['id']}")
            
            # 处理事件
            result = route_event(event)
            
            # 更新事件状态
            bus = get_bus()
            bus.process(event["id"], lambda e, r=result: r)
            
            print(f"  结果: {result}")
        
        import time
        time.sleep(1)

if __name__ == "__main__":
    run_router()