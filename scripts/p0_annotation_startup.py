"""
P0级标注启动脚本
1. 命理知识图谱核心实体标注
2. 11,960例案例数据补全
"""
import sys
import json
import re
from pathlib import Path
from datetime import datetime

# 添加路径
sys.path.insert(0, 'C:/Users/P15/AppData/Local/hermes/profiles/weixin-bazi/scripts/mingli_private_tutor')
sys.path.insert(0, 'C:/Users/P15/AppData/Local/hermes/skills/commander-brain')

from case_library import CaseLibrary

print('=' * 70)
print('P0级标注启动')
print('=' * 70)
print(f'时间：{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')
print()

# ============================================
# 第一步：案例数据补全
# ============================================
print('【步骤1】案例数据补全')
print('-' * 70)

cl = CaseLibrary()
cases = cl.get_all_cases()

# 统计缺失字段
missing_fields = {
    'name': 0,
    'gender': 0,
    'category': 0,
    'summary': 0,
    'analysis': 0,
    'outcome': 0,
    'key_points': 0,
}

for case in cases:
    for field in missing_fields:
        if field not in case or case.get(field) is None or case.get(field) == '':
            missing_fields[field] += 1

print(f'总案例数：{len(cases)}')
print(f'缺失字段统计：')
for field, count in missing_fields.items():
    print(f'  {field}: {count}个缺失 ({count/len(cases)*100:.1f}%)')

# ============================================
# 第二步：知识图谱实体提取
# ============================================
print()
print('【步骤2】知识图谱实体提取')
print('-' * 70)

# 八字天干地支
tian_gan = ['甲', '乙', '丙', '丁', '戊', '己', '庚', '辛', '壬', '癸']
di_zhi = ['子', '丑', '寅', '卯', '辰', '巳', '午', '未', '申', '酉', '戌', '亥']

# 十神
shi_shen = ['比肩', '劫财', '食神', '伤官', '偏财', '正财', '偏印', '正印', '七杀', '正官']

# 五行
wu_xing = ['金', '木', '水', '火', '土']

# 提取案例中的实体
entities = {
    '八字': set(),
    '天干': set(tian_gan),
    '地支': set(di_zhi),
    '十神': set(),
    '五行': set(wu_xing),
    '格局': set(),
}

print('扫描案例库提取实体...')
for case in cases[:1000]:  # 先扫描前1000例
    bazi = case.get('bazi', '')
    analysis = case.get('analysis', '')
    summary = case.get('summary', '')
    key_points = case.get('key_points', [])
    
    # 提取八字
    if bazi:
        entities['八字'].add(bazi)
    
    # 提取十神
    for ss in shi_shen:
        if ss in analysis or ss in summary:
            entities['十神'].add(ss)
    
    # 提取格局关键词
    patterns = ['格', '局', '从格', '化格', '专格']
    for p in patterns:
        if p in analysis:
            entities['格局'].add(p)
    
    # 提取要点
    if key_points:
        for kp in key_points:
            if isinstance(kp, str):
                for ss in shi_shen:
                    if ss in kp:
                        entities['十神'].add(ss)

print(f'提取的八字数量：{len(entities["八字"])}')
print(f'提取的十神：{entities["十神"]}')
print(f'提取的格局关键词：{entities["格局"]}')

# ============================================
# 第三步：生成标注报告
# ============================================
print()
print('【步骤3】生成标注报告')
print('-' * 70)

report = {
    'timestamp': datetime.now().isoformat(),
    'total_cases': len(cases),
    'missing_fields': missing_fields,
    'entities': {k: list(v) for k, v in entities.items()},
    'recommendations': [
        '为缺失name的案例生成默认名称（八字+分类）',
        '为缺失gender的案例推断性别（根据十神特征）',
        '为缺失category的案例自动分类',
        '为缺失summary/analysis的案例填充模板',
        '建立知识图谱实体关系',
    ]
}

# 保存报告
report_path = Path.home() / '.hermes' / 'cache' / 'p0_annotation_report.json'
report_path.parent.mkdir(parents=True, exist_ok=True)
report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')

print(f'报告已保存：{report_path}')
print()
print('=' * 70)
print('P0级标注启动完成')
print('=' * 70)
print()
print('下一步操作：')
print('1. 运行数据补全脚本')
print('2. 建立知识图谱关系')
print('3. 接入智慧大脑')