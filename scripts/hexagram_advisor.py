#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
hexagram_advisor.py — 周易卦象量化决策模块（接 commander-brain）
输入问题 + 卦象 → 输出量化决策建议（三层22维特征 + 吉凶评分 + 行动建议）

用法:
    from hexagram_advisor import advise
    r = advise(question="要不要跳槽", gua_index=15)
    r = advise(question="合作是否可行", lines="101010")

CLI:
    python hexagram_advisor.py "要不要跳槽" 15
    python hexagram_advisor.py "合作是否可行" 坤 艮
    python hexagram_advisor.py "投资时机" 010101
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from hexagram_features import analyze_hexagram, HEXAGRAMS, YAO_CI


# 决策评分权重（参照量化实验：得中最重，卦德为调节阀）
WEIGHTS = {
    # 第一层基础6维
    'F1_dangwei': 0.08,
    'F2_ying': 0.10,
    'F3_dezhong': 0.12,   # "得中"王者权重
    'F4_cheng': 0.05,
    'F5_cheng_gang': -0.10,  # 乘刚为逆
    'F6_bi': 0.05,
    # 第二层卦德8维
    'F7_D_gangrou': 0.05,
    'F8_D_dongjing': 0.03,
    'F9_D_xianyi': 0.06,   # 险易：坎险为负
    'F10_D_dewei': 0.08,
    'F11_D_shengjiang': 0.06,
    'F12_D_wanglai': 0.06,
    'F13_D_neiwai': 0.04,
    'F14_D_zhongzheng': 0.10,  # 中正=得中延伸
    # 第三层互卦8维（过程指标，权重轻）
    'F16_pivot': 0.03,
    'F19_hu_total': 0.03,
    'F22_hu_dangwei_rate': 0.04,
}

# 卦辞吉凶参考（64卦全部标注：吉/凶/平/中/慎）
GUA_JUDGMENT = {
    1: '大吉', 2: '吉', 3: '慎', 4: '中', 5: '吉', 6: '慎', 7: '中', 8: '吉',
    9: '中', 10: '慎', 11: '大吉', 12: '凶', 13: '吉', 14: '大吉', 15: '大吉', 16: '中',
    17: '吉', 18: '慎', 19: '吉', 20: '中', 21: '中', 22: '中', 23: '凶', 24: '吉',
    25: '吉', 26: '吉', 27: '中', 28: '慎', 29: '凶', 30: '吉', 31: '吉', 32: '中',
    33: '中', 34: '慎', 35: '吉', 36: '慎', 37: '吉', 38: '慎', 39: '凶', 40: '吉',
    41: '中', 42: '大吉', 43: '慎', 44: '慎', 45: '吉', 46: '吉', 47: '凶', 48: '吉',
    49: '慎', 50: '吉', 51: '慎', 52: '中', 53: '吉', 54: '凶', 55: '吉', 56: '慎',
    57: '中', 58: '吉', 59: '吉', 60: '中', 61: '吉', 62: '慎', 63: '吉', 64: '慎',
}

JUDGMENT_SCORE = {'大吉': 2, '吉': 1, '中': 0, '慎': -1, '凶': -2}


def score_hexagram(r):
    """三层22维加权评分 → [-1, 1]"""
    feats = r['features']
    feats8 = r['features_8d']
    featshu = r['features_hu']
    total = 0.0
    used_w = 0.0
    for k, w in WEIGHTS.items():
        if k in feats:
            v = 1.0 if feats[k] else 0.0
        elif k in feats8:
            v = feats8[k]  # -1/0/+1
        elif k in featshu:
            v = featshu[k]  # [-1,1]
        else:
            continue
        total += w * v
        used_w += abs(w)
    score = total / used_w if used_w else 0.0

    # 卦辞修正（卦德调节阀）
    idx = r.get('gua_index')
    if idx and idx in GUA_JUDGMENT:
        score = score * 0.7 + JUDGMENT_SCORE[GUA_JUDGMENT[idx]] * 0.15
    return round(max(-1.0, min(1.0, score)), 3)


def score_level(score):
    if score >= 0.5:
        return '大吉', '宜进'
    if score >= 0.2:
        return '吉', '可行'
    if score > -0.2:
        return '平', '审慎'
    if score > -0.5:
        return '凶', '宜止'
    return '大凶', '勿动'


def build_advice(r, question):
    """生成量化决策建议"""
    score = score_hexagram(r)
    level, action = score_level(score)
    idx = r.get('gua_index')
    gua_name = r.get('gua_name', '')
    gua_ci = r.get('gua_ci', '')
    yao = r.get('yao_ci', [])

    lines = []
    lines.append(f"【占问】{question if question else '（未提供问题）'}")
    lines.append(f"【卦象】{gua_name} ({r['lines_str']})　卦辞：{gua_ci}")
    lines.append(f"【量化评分】{score}　→　判定：{level}（{action}）")
    lines.append("")

    # 特征明细
    f1 = r['features']
    lines.append(f"一、基础六维：当位{f1['F1_dangwei']} 有应{f1['F2_ying']} 得中{f1['F3_dezhong']} "
                 f"顺承{f1['F4_cheng']} 乘刚{f1['F5_cheng_gang']} 亲比{f1['F6_bi']}")
    f8 = r['features_8d']
    lines.append(f"二、卦德八维：刚柔{f8['F7_D_gangrou']:+d} 动静{f8['F8_D_dongjing']:+d} "
                 f"险易{f8['F9_D_xianyi']:+d} 德位{f8['F10_D_dewei']:+d} 升降{f8['F11_D_shengjiang']:+d} "
                 f"往来{f8['F12_D_wanglai']:+d} 内外{f8['F13_D_neiwai']:+d} 中正{f8['F14_D_zhongzheng']:+d}")
    fh = r['features_hu']
    lines.append(f"三、互卦八维：中心{fh['F15_center']} 枢纽{fh['F16_pivot']} 综合{fh['F19_hu_total']} "
                 f"加权{fh['F20_hu_weighted']} 当位率{fh['F22_hu_dangwei_rate']}（互卦：{fh.get('hu_names','')}）")
    lines.append("")

    # 行动建议（基于特征）
    advice = []
    if f1['F3_dezhong'] or f8['F14_D_zhongzheng'] == 1:
        advice.append("得中/中正：守正而行，把握核心位置，不宜冒进偏锋")
    if f1['F2_ying']:
        advice.append("有应：内外呼应，可寻求合作、借助他人之力")
    else:
        advice.append("无应：单打独斗之象，慎防孤立无援，主动联络人脉")
    if f1['F5_cheng_gang']:
        advice.append("乘刚：有凌越之象，防锋芒太露、以弱犯强，宜收敛")
    if f8['F9_D_xianyi'] == -1:
        advice.append("险象：前路有险，须提前准备预案，勿轻举妄动")
    if fh['F16_pivot'] == -1:
        advice.append("枢纽有变：过程中存在转折，须动态调整策略")
    if level in ('大吉', '吉'):
        advice.append("总体可行：顺势而为，果断行动，把握时机")
    elif level in ('平',):
        advice.append("总体平顺：可行但需谨慎，谋定后动，避免大动作")
    else:
        advice.append("总体不利：宜守不宜攻，暂缓行动，静待时机")
    lines.append("【行动建议】")
    for a in advice:
        lines.append(f"  · {a}")
    lines.append("")

    # 关键爻辞启示
    if yao:
        pos_names = ['初', '二', '三', '四', '五', '上']
        # 提示最有启示的爻：五爻（君位）优先，其次中位
        key_pos = 4 if r['lines'][4] == 1 else (1 if r['lines'][1] == 0 else 0)
        lines.append(f"【爻辞启示】{pos_names[key_pos]}爻：『{yao[key_pos]}』")
    lines.append("")
    lines.append(r.get('interpretation', ''))
    return '\n'.join(lines)


def advise(question=None, upper=None, lower=None, gua_index=None, lines=None):
    """主入口：问题+卦象 → 量化决策建议"""
    r = analyze_hexagram(upper=upper, lower=lower, gua_index=gua_index, lines=lines)
    text = build_advice(r, question)
    return {
        'question': question,
        'gua_index': r.get('gua_index'),
        'gua_name': r.get('gua_name'),
        'score': score_hexagram(r),
        'level': score_level(score_hexagram(r))[0],
        'action': score_level(score_hexagram(r))[1],
        'text': text,
        'raw': r,
    }


if __name__ == '__main__':
    args = sys.argv[1:]
    question = None
    gua = None
    if len(args) >= 2:
        # 尝试: 问题 卦序 / 问题 上卦 下卦 / 问题 6位串
        if args[1].isdigit():
            question, gua = args[0], int(args[1])
            res = advise(question=question, gua_index=gua)
        elif len(args[1]) == 6 and set(args[1]) <= {'0', '1'}:
            question, gua = args[0], args[1]
            res = advise(question=question, lines=gua)
        elif len(args) >= 3:
            question = args[0]
            res = advise(question=question, upper=args[1], lower=args[2])
        else:
            print("用法: python hexagram_advisor.py '问题' <卦序|6位串|上卦 下卦>")
            sys.exit(1)
    elif len(args) == 1:
        if args[0].isdigit():
            res = advise(gua_index=int(args[0]))
        elif len(args[0]) == 6 and set(args[0]) <= {'0', '1'}:
            res = advise(lines=args[0])
        else:
            res = advise(question=args[0], gua_index=1)
    else:
        res = advise(question='今日运势', gua_index=1)

    print(res['text'])
