#!/usr/bin/env python3
"""
Hermes获客Phase 1执行追踪
目标：100个种子用户，获客成本<¥100/人，转化率>5%
"""

import json
from datetime import datetime, timedelta
from pathlib import Path

# 获客数据追踪
KANBAN_PATH = Path.home() / ".hermes" / "workspace" / "marketing_kanban.json"

def init_kanban():
    """初始化数据看板"""
    kanban = {
        "phase": "Phase 1 验证期",
        "target": {"seed_users": 100, "cac": 100, "conversion_rate": 0.05},
        "channels": {
            "知乎": {"posts": 0, "views": 0, "leads": 0, "cost": 0},
            "掘金": {"posts": 0, "views": 0, "leads": 0, "cost": 0},
            "B站": {"videos": 0, "views": 0, "leads": 0, "cost": 0},
            "社群": {"users": 0, "interactions": 0, "leads": 0, "cost": 0},
            "转介绍": {"referrals": 0, "leads": 0, "cost": 0}
        },
        "daily_updates": [],
        "weekly_summary": [],
        "created": datetime.now().isoformat()
    }
    
    KANBAN_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(KANBAN_PATH, 'w', encoding='utf-8') as f:
        json.dump(kanban, f, ensure_ascii=False, indent=2)
    
    return kanban

def update_channel(channel, **kwargs):
    """更新渠道数据"""
    if not KANBAN_PATH.exists():
        init_kanban()
    
    with open(KANBAN_PATH, 'r', encoding='utf-8') as f:
        kanban = json.load(f)
    
    if channel in kanban["channels"]:
        for key, value in kwargs.items():
            if key in kanban["channels"][channel]:
                kanban["channels"][channel][key] += value
    
    # 添加每日更新
    kanban["daily_updates"].append({
        "date": datetime.now().strftime("%Y-%m-%d"),
        "channel": channel,
        "updates": kwargs
    })
    
    with open(KANBAN_PATH, 'w', encoding='utf-8') as f:
        json.dump(kanban, f, ensure_ascii=False, indent=2)
    
    return kanban

def get_dashboard():
    """获取数据看板"""
    if not KANBAN_PATH.exists():
        return init_kanban()
    
    with open(KANBAN_PATH, 'r', encoding='utf-8') as f:
        return json.load(f)

def calculate_metrics():
    """计算关键指标"""
    kanban = get_dashboard()
    
    total_leads = sum(ch["leads"] for ch in kanban["channels"].values())
    total_cost = sum(ch["cost"] for ch in kanban["channels"].values())
    
    cac = total_cost / total_leads if total_leads > 0 else float('inf')
    
    # 假设转化率5%
    paid_users = int(total_leads * 0.05)
    
    return {
        "total_leads": total_leads,
        "total_cost": total_cost,
        "cac": round(cac, 2),
        "paid_users": paid_users,
        "target_progress": f"{paid_users}/100 ({paid_users}%)"
    }

if __name__ == "__main__":
    # 初始化
    init_kanban()
    print("✅ 获客数据看板已初始化")
    
    # 显示看板
    dashboard = get_dashboard()
    print(json.dumps(dashboard, ensure_ascii=False, indent=2))
    
    # 计算指标
    metrics = calculate_metrics()
    print("\n📊 关键指标：")
    print(f"  总线索：{metrics['total_leads']}")
    print(f"  获客成本：¥{metrics['cac']}")
    print(f"  付费用户：{metrics['paid_users']}/100")