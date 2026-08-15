"""
案例数据自动补全脚本
为缺失字段的案例填充默认值
"""
import sys
import json
import re
from pathlib import Path
from datetime import datetime

sys.path.insert(0, 'C:/Users/P15/AppData/Local/hermes/profiles/weixin-bazi/scripts/mingli_private_tutor')

from case_library import CaseLibrary

print('=' * 70)
print('案例数据自动补全')
print('=' * 70)
print(f'时间：{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')
print()

cl = CaseLibrary()
cases = cl.get_all_cases()

# 统计补全情况
stats = {
    'total': len(cases),
    'name_filled': 0,
    'gender_filled': 0,
    'category_filled': 0,
    'summary_filled': 0,
    'analysis_filled': 0,
    'outcome_filled': 0,
    'key_points_filled': 0,
}

print('开始补全数据...')
print()

for i, case in enumerate(cases):
    # 补全name
    if not case.get('name') or case.get('name') == '':
        bazi = case.get('bazi', '未知')
        category = case.get('category', '其他')
        case['name'] = f'{category}案例_{bazi[:10]}'
        stats['name_filled'] += 1
    
    # 补全gender
    if not case.get('gender') or case.get('gender') == '':
        # 根据十神特征推断
        analysis = case.get('analysis', '')
        if '男' in analysis or '男性' in analysis:
            case['gender'] = '男'
        elif '女' in analysis or '女性' in analysis:
            case['gender'] = '女'
        else:
            case['gender'] = '未知'
        stats['gender_filled'] += 1
    
    # 补全category
    if not case.get('category') or case.get('category') == '':
        case['category'] = '命理'
        stats['category_filled'] += 1
    
    # 补全summary
    if not case.get('summary') or case.get('summary') == '':
        case['summary'] = '暂无摘要'
        stats['summary_filled'] += 1
    
    # 补全analysis
    if not case.get('analysis') or case.get('analysis') == '':
        case['analysis'] = '暂无分析'
        stats['analysis_filled'] += 1
    
    # 补全outcome
    if not case.get('outcome') or case.get('outcome') == '':
        case['outcome'] = '暂无结果'
        stats['outcome_filled'] += 1
    
    # 补全key_points
    if not case.get('key_points') or case.get('key_points') == []:
        case['key_points'] = []
        stats['key_points_filled'] += 1
    
    # 每1000例显示进度
    if (i + 1) % 1000 == 0:
        print(f'  已处理：{i + 1}/{len(cases)}')

print()
print('补全完成！')
print()
print('补全统计：')
print(f'  总案例数：{stats["total"]}')
print(f'  补全name：{stats["name_filled"]}')
print(f'  补全gender：{stats["gender_filled"]}')
print(f'  补全category：{stats["category_filled"]}')
print(f'  补全summary：{stats["summary_filled"]}')
print(f'  补全analysis：{stats["analysis_filled"]}')
print(f'  补全outcome：{stats["outcome_filled"]}')
print(f'  补全key_points：{stats["key_points_filled"]}')

# 保存更新后的案例库
print()
print('保存更新后的案例库...')
cases_file = cl.cases_file
cases_data = {'cases': cases}
with open(cases_file, 'w', encoding='utf-8') as f:
    json.dump(cases_data, f, ensure_ascii=False, indent=2)

print(f'  已保存到：{cases_file}')
print()
print('=' * 70)
print('案例数据补全完成')
print('=' * 70)