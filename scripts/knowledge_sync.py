#!/usr/bin/env python3
"""
Cross-Agent Knowledge Sync
跨 Agent 知识库同步脚本
- 定期扫描各 Profile 的知识产出
- 合并到共享知识库
- 分发到其他 Agent
"""
import json
import os
import sys
from pathlib import Path
from datetime import datetime

BASE_DIR = Path.home() / ".hermes"
SHARED_KB = BASE_DIR / "shared_knowledge" / "master"
PROFILE_LOGS = BASE_DIR / "logs"

def get_profile_knowledge(profile_name):
    """获取指定 Profile 的知识产出"""
    profile_dir = BASE_DIR / "profiles" / profile_name
    knowledge_file = profile_dir / "knowledge.json"
    
    if not knowledge_file.exists():
        return []
    
    with open(knowledge_file, 'r', encoding='utf-8') as f:
        return json.load(f)

def sync_to_shared(profile_name, namespace):
    """同步指定 Profile 的知识到共享库"""
    SHARED_KB.mkdir(parents=True, exist_ok=True)
    
    # 获取 Profile 知识
    profile_knowledge = get_profile_knowledge(profile_name)
    if not profile_knowledge:
        return
    
    # 读取现有共享知识
    shared_file = SHARED_KB / f"{namespace}.json"
    if shared_file.exists():
        with open(shared_file, 'r', encoding='utf-8') as f:
            shared_data = json.load(f)
    else:
        shared_data = {"namespace": namespace, "items": [], "version": 1}
    
    # 合并知识（去重）
    existing_ids = {item.get('id') for item in shared_data['items']}
    new_items = []
    
    for item in profile_knowledge:
        item_id = item.get('id', '')
        if item_id not in existing_ids:
            item['source_profile'] = profile_name
            item['synced_at'] = datetime.now().isoformat()
            new_items.append(item)
            existing_ids.add(item_id)
    
    shared_data['items'].extend(new_items)
    shared_data['version'] += 1
    
    with open(shared_file, 'w', encoding='utf-8') as f:
        json.dump(shared_data, f, ensure_ascii=False, indent=2)
    
    print(f"同步 {len(new_items)} 条新知识到 {namespace}")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--profile', required=True, help='Profile 名称')
    parser.add_argument('--namespace', required=True, help='知识分类')
    parser.add_argument('--all', action='store_true', help='同步所有 Profile')
    args = parser.parse_args()
    
    if args.all:
        profiles = ['mingli', 'fengshui', 'sauerkraut']
        namespaces = ['life', 'fengshui', 'marketing']
        for profile, ns in zip(profiles, namespaces):
            sync_to_shared(profile, ns)
    else:
        sync_to_shared(args.profile, args.namespace)