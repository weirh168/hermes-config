"""
十神实体提取脚本
基于八字规则批量计算十神关系，补全知识图谱
"""
import json
import sys
from pathlib import Path
from datetime import datetime
from collections import Counter

# ========== 天干五行 ==========
TIANGAN_WUXING = {
    '甲': '木', '乙': '木', '丙': '火', '丁': '火', '戊': '土',
    '己': '土', '庚': '金', '辛': '金', '壬': '水', '癸': '水'
}

# ========== 地支藏干（主气） ==========
DIZHI_CANGGAN = {
    '子': ['癸'], '丑': ['己', '癸', '辛'], '寅': ['甲', '丙', '戊'],
    '卯': ['乙'], '辰': ['戊', '乙', '癸'], '巳': ['丙', '庚', '戊'],
    '午': ['丁', '己'], '未': ['己', '丁', '乙'], '申': ['庚', '壬', '戊'],
    '酉': ['辛'], '戌': ['戊', '辛', '丁'], '亥': ['壬', '甲']
}

# ========== 十神计算 ==========
# 同我者：比肩/劫财（阴阳同/异）
# 我生者：食神/伤官（阴阳同/异）
# 我克者：偏财/正财（阴阳同/异）
# 克我者：七杀/正官（阴阳同/异）
# 生我者：偏印/正印（阴阳同/异）
YIN_YANG = {'甲': '阳', '乙': '阴', '丙': '阳', '丁': '阴', '戊': '阳',
            '己': '阴', '庚': '阳', '辛': '阴', '壬': '阳', '癸': '阴'}

WUXING_SHENG = {'木': '火', '火': '土', '土': '金', '金': '水', '水': '木'}
WUXING_KE = {'木': '土', '土': '水', '水': '火', '火': '金', '金': '木'}

def calc_shishen(day_master: str, other: str) -> str:
    """计算十神关系"""
    if other not in TIANGAN_WUXING:
        return '未知'
    dm_wx = TIANGAN_WUXING[day_master]
    ot_wx = TIANGAN_WUXING[other]
    dm_yy = YIN_YANG[day_master]
    ot_yy = YIN_YANG[other]
    same_yy = (dm_yy == ot_yy)

    # 同我者
    if dm_wx == ot_wx:
        return '比肩' if same_yy else '劫财'
    # 我生者
    if WUXING_SHENG[dm_wx] == ot_wx:
        return '食神' if same_yy else '伤官'
    # 我克者
    if WUXING_KE[dm_wx] == ot_wx:
        return '偏财' if same_yy else '正财'
    # 克我者
    if WUXING_KE[ot_wx] == dm_wx:
        return '七杀' if same_yy else '正官'
    # 生我者
    if WUXING_SHENG[ot_wx] == dm_wx:
        return '偏印' if same_yy else '正印'
    return '未知'

def parse_bazi(bazi_str: str):
    """解析八字字符串，返回4柱干支"""
    if not bazi_str:
        return None
    bazi_str = str(bazi_str).strip().replace(' ', '')
    # 支持格式：丙申 庚寅 庚申 辛巳 或 丙申庚寅庚申辛巳
    if len(bazi_str) == 8:
        pillars = [(bazi_str[i], bazi_str[i+1]) for i in range(0, 8, 2)]
    else:
        parts = bazi_str.split()
        if len(parts) == 4 and all(len(p) == 2 for p in parts):
            pillars = [(p[0], p[1]) for p in parts]
        else:
            return None
    # 校验所有字符都是合法干支
    for tg, dz in pillars:
        if tg not in TIANGAN_WUXING or dz not in DIZHI_CANGGAN:
            return None
    return pillars

def extract_shishen_from_case(case):
    """从单个案例提取十神分布"""
    bazi_str = case.get('bazi', '')
    if not bazi_str:
        return None
    pillars = parse_bazi(bazi_str)
    if not pillars:
        return None
    day_master = pillars[2][0]  # 日干（第三柱天干）
    shishen_list = []
    for tg, dz in pillars:
        # 天干十神
        shishen_list.append(calc_shishen(day_master, tg))
        # 地支藏干十神（主气）
        for cg in DIZHI_CANGGAN.get(dz, []):
            shishen_list.append(calc_shishen(day_master, cg))
    return {
        'day_master': day_master,
        'shishen': shishen_list,
        'counts': Counter(shishen_list)
    }

def main():
    # 路径
    case_path = Path('C:/Users/P15/AppData/Local/hermes/profiles/weixin-bazi/scripts/mingli_private_tutor/data/case_master_unified.json')
    graph_path = Path.home() / '.hermes' / 'cache' / 'knowledge_graph.json'

    # 加载案例
    with open(case_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    cases = data.get('cases', data) if isinstance(data, dict) else data

    # 统计
    shishen_total = Counter()
    day_master_total = Counter()
    shishen_daymaster = {}  # (日干, 十神) -> count
    success = 0
    failed = 0

    for case in cases:
        result = extract_shishen_from_case(case)
        if result is None:
            failed += 1
            continue
        success += 1
        dm = result['day_master']
        day_master_total[dm] += 1
        for ss, cnt in result['counts'].items():
            shishen_total[ss] += cnt
            key = (dm, ss)
            shishen_daymaster[key] = shishen_daymaster.get(key, 0) + cnt

    print(f"处理完成: 成功 {success}, 失败 {failed}")

    # 更新知识图谱
    if graph_path.exists():
        with open(graph_path, 'r', encoding='utf-8') as f:
            graph = json.load(f)
    else:
        graph = {'entities': {}, 'relations': {}}

    # 十神实体
    graph['entities']['十神'] = dict(shishen_total)
    # 日干实体（作为新维度）
    graph['entities']['日干'] = dict(day_master_total)
    # 十神-日干关系
    graph['relations']['日干十神'] = {
        f"{dm}→{ss}": cnt for (dm, ss), cnt in sorted(shishen_daymaster.items())
    }

    graph['updated_at'] = datetime.now().isoformat()
    graph['last_extraction'] = {
        'type': '十神提取',
        'cases_processed': success,
        'failed': failed,
        'timestamp': datetime.now().isoformat()
    }

    with open(graph_path, 'w', encoding='utf-8') as f:
        json.dump(graph, f, ensure_ascii=False, indent=2)

    # 输出结果
    print(f"\n十神分布（总量）:")
    for ss, cnt in shishen_total.most_common():
        print(f"  {ss}: {cnt}")
    print(f"\n日干分布:")
    for dm, cnt in day_master_total.most_common():
        print(f"  {dm}: {cnt}")
    print(f"\n知识图谱已更新: {graph_path}")
    print(f"十神-日干关系数: {len(shishen_daymaster)}")

if __name__ == '__main__':
    main()
