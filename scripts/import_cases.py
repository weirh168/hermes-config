#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
从E盘导入10000+真实案例到系统案例库
"""

import json
import sys
from pathlib import Path
from datetime import datetime

def main():
    # 源文件路径
    source_file = Path("E:/课程/福运堂命理知识库/00_索引备份/case_index_latest.json")
    
    # 目标文件路径
    target_file = Path("C:/Users/P15/AppData/Local/hermes/profiles/weixin-bazi/scripts/mingli_private_tutor/data/case_master_unified.json")
    
    # 确保目标目录存在
    target_file.parent.mkdir(parents=True, exist_ok=True)
    
    print("="*70)
    print("📥 开始导入命理案例")
    print("="*70)
    
    # 读取源数据
    print(f"\n📖 读取源数据: {source_file}")
    with open(source_file, 'r', encoding='utf-8') as f:
        source_cases = json.load(f)
    
    print(f"✅ 源数据读取成功，共 {len(source_cases)} 个案例")
    
    # 读取现有案例库
    existing_cases = []
    if target_file.exists():
        with open(target_file, 'r', encoding='utf-8') as f:
            existing_data = json.load(f)
            existing_cases = existing_data.get('cases', [])
        print(f"✅ 现有案例库: {len(existing_cases)} 个案例")
    else:
        print("ℹ️  无现有案例库，将创建新库")
    
    # 合并案例（去重）
    existing_bazis = set()
    for case in existing_cases:
        if case.get('bazi'):
            existing_bazis.add(case['bazi'])
    
    new_cases = []
    for source_case in source_cases:
        bazi = source_case.get('bazi', '')
        if bazi not in existing_bazis:
            # 转换格式
            new_case = {
                "id": len(existing_cases) + len(new_cases) + 1,
                "name": source_case.get('name', '未知案例'),
                "bazi": bazi,
                "gender": source_case.get('gender', '男'),  # 默认男
                "birth": source_case.get('birth', '未知'),
                "category": source_case.get('category', '命理'),
                "summary": source_case.get('summary', ''),
                "analysis": source_case.get('analysis', ''),
                "outcome": source_case.get('outcome', ''),
                "key_points": source_case.get('key_points', []),
                "tags": source_case.get('tags', ['命理案例']),
                "teaching_points": source_case.get('teaching_points', ''),
                "common_mistakes": source_case.get('common_mistakes', ''),
                "real_case": source_case.get('real_case', '真实案例'),
                "source": "E盘知识库导入"
            }
            new_cases.append(new_case)
    
    print(f"✅ 新增案例: {len(new_cases)} 个")
    print(f"⏭️  跳过重复: {len(source_cases) - len(new_cases)} 个")
    
    # 合并所有案例
    all_cases = existing_cases + new_cases
    
    # 准备输出数据
    output_data = {
        "version": "2.0",
        "generated_at": datetime.now().isoformat(),
        "total_cases": len(all_cases),
        "source": "E盘命理知识库 + 系统案例库",
        "cases": all_cases
    }
    
    # 保存到新位置
    print(f"\n💾 保存案例库: {target_file}")
    with open(target_file, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2)
    
    print(f"✅ 案例库保存成功")
    print(f"📊 总案例数: {len(all_cases)} 个")
    
    # 统计分类
    categories = {}
    for case in all_cases:
        cat = case.get('category', '其他')
        categories[cat] = categories.get(cat, 0) + 1
    
    print(f"\n📈 分类统计:")
    for cat, count in sorted(categories.items(), key=lambda x: -x[1]):
        print(f"  - {cat}: {count}个")
    
    print("\n" + "="*70)
    print("✅ 导入完成！")
    print("="*70)
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
