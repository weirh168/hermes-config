"""
知识图谱构建脚本
建立命理实体关系
"""
import sys
import json
from pathlib import Path
from datetime import datetime

sys.path.insert(0, 'C:/Users/P15/AppData/Local/hermes/profiles/weixin-bazi/scripts/mingli_private_tutor')

from case_library import CaseLibrary

print('=' * 70)
print('知识图谱构建')
print('=' * 70)
print(f'时间：{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')
print()

cl = CaseLibrary()
cases = cl.get_all_cases()

# 定义实体和关系
entities = {}
relations = []

# 天干地支五行关系
tian_gan_wuxing = {
    '甲': '木', '乙': '木',
    '丙': '火', '丁': '火',
    '戊': '土', '己': '土',
    '庚': '金', '辛': '金',
    '壬': '水', '癸': '水',
}

di_zhi_wuxing = {
    '子': '水', '丑': '土', '寅': '木', '卯': '木',
    '辰': '土', '巳': '火', '午': '火', '未': '土',
    '申': '金', '酉': '金', '戌': '土', '亥': '水',
}

# 十神关系
shi_shen_relations = {
    '比肩': ['比肩', '劫财'],
    '劫财': ['比肩', '劫财'],
    '食神': ['食神', '伤官'],
    '伤官': ['食神', '伤官'],
    '偏财': ['偏财', '正财'],
    '正财': ['偏财', '正财'],
    '偏印': ['偏印', '正印'],
    '正印': ['偏印', '正印'],
    '七杀': ['七杀', '正官'],
    '正官': ['七杀', '正官'],
}

print('扫描案例库构建知识图谱...')
print()

# 提取实体
entity_counts = {
    '八字': 0,
    '天干': {},
    '地支': {},
    '十神': {},
    '五行': {},
    '案例': len(cases),
}

for case in cases:
    bazi = case.get('bazi', '')
    if bazi:
        entity_counts['八字'] += 1
        
        # 提取天干地支
        for char in bazi:
            if char in tian_gan_wuxing:
                entity_counts['天干'][char] = entity_counts['天干'].get(char, 0) + 1
            elif char in di_zhi_wuxing:
                entity_counts['地支'][char] = entity_counts['地支'].get(char, 0) + 1
    
    # 提取十神
    analysis = case.get('analysis', '')
    for ss in shi_shen_relations.keys():
        if ss in analysis:
            entity_counts['十神'][ss] = entity_counts['十神'].get(ss, 0) + 1

# 统计五行
for tg, wx in tian_gan_wuxing.items():
    count = entity_counts['天干'].get(tg, 0)
    entity_counts['五行'][wx] = entity_counts['五行'].get(wx, 0) + count

for dz, wx in di_zhi_wuxing.items():
    count = entity_counts['地支'].get(dz, 0)
    entity_counts['五行'][wx] = entity_counts['五行'].get(wx, 0) + count

print('实体统计：')
print(f'  八字案例：{entity_counts["八字"]}')
print(f'  案例总数：{entity_counts["案例"]}')
print()
print('天干分布：')
for tg, count in sorted(entity_counts['天干'].items(), key=lambda x: -x[1]):
    print(f'  {tg}: {count}')
print()
print('地支分布：')
for dz, count in sorted(entity_counts['地支'].items(), key=lambda x: -x[1]):
    print(f'  {dz}: {count}')
print()
print('五行分布：')
for wx, count in sorted(entity_counts['五行'].items(), key=lambda x: -x[1]):
    print(f'  {wx}: {count}')
print()
print('十神分布：')
for ss, count in sorted(entity_counts['十神'].items(), key=lambda x: -x[1]):
    print(f'  {ss}: {count}')

# 保存知识图谱
knowledge_graph = {
    'version': '1.0',
    'created_at': datetime.now().isoformat(),
    'entities': entity_counts,
    'relations': {
        '天干五行': tian_gan_wuxing,
        '地支五行': di_zhi_wuxing,
        '十神关系': shi_shen_relations,
    }
}

graph_path = Path.home() / '.hermes' / 'cache' / 'knowledge_graph.json'
graph_path.parent.mkdir(parents=True, exist_ok=True)
graph_path.write_text(json.dumps(knowledge_graph, ensure_ascii=False, indent=2), encoding='utf-8')

print()
print(f'知识图谱已保存到：{graph_path}')
print()
print('=' * 70)
print('知识图谱构建完成')
print('=' * 70)