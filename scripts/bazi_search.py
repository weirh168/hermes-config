#!/usr/bin/env python3
"""
命理案例实战检索脚本 v1.0
输入客户八字 → 从10,856条案例库中匹配最相似命例 → 输出参考

用法：
  python bazi_search.py "甲子 丙寅 戊辰 庚申"
  python bazi_search.py "甲子 丙寅 戊辰 庚申" --top 5
  python bazi_search.py "甲子 丙寅 戊辰 庚申" --source 反馈命例
  python bazi_search.py 交互    # 交互模式
"""

import json, sys, os, re
from collections import Counter

# ── 配置 ──
INDEX_PATH = 'E:/课程/命理知识库/00_索引备份/case_index_latest.json'
CACHE_DIR = 'E:/课程/命理知识库/00_采集缓存'
OUT_DIR = 'E:/课程/命理知识库/06_外部收集'

# ── 加载案例库 ──
def load_index():
    if not os.path.exists(INDEX_PATH):
        print(f'❌ 索引不存在: {INDEX_PATH}')
        sys.exit(1)
    with open(INDEX_PATH) as f:
        return json.load(f)

# ── 八字解析 ──
def parse_bazi(bazi_str):
    """标准化八字，返回年、月、日、时各两字"""
    clean = bazi_str.replace('　', ' ').strip()
    parts = clean.split()
    if len(parts) != 4:
        # 尝试其他分隔
        parts = [p for p in re.split(r'[，,\s]+', clean) if p]
    if len(parts) != 4:
        return None
    return {
        'full': ' '.join(parts),
        'year': parts[0],
        'month': parts[1],
        'day': parts[2],
        'hour': parts[3],
        'day_stem': parts[2][0],   # 日干
        'day_branch': parts[2][1], # 日支（夫妻宫）
    }

# ── 匹配评分 ──
def score_match(case_bazi, target):
    """计算两个八字的相似度评分（0-100）"""
    parsed = parse_bazi(case_bazi)
    if not parsed:
        return 0
    
    score = 0
    
    # 1. 日干相同（最重要） +30分
    if parsed['day_stem'] == target['day_stem']:
        score += 30
    
    # 2. 日支相同（夫妻宫） +20分
    if parsed['day_branch'] == target['day_branch']:
        score += 20
    
    # 3. 月令相同（格局基础） +15分
    if parsed['month'] == target['month']:
        score += 15
    
    # 4. 年柱相同（祖上根基） +10分
    if parsed['year'] == target['year']:
        score += 10
    
    # 5. 时柱相同（晚年） +10分
    if parsed['hour'] == target['hour']:
        score += 10
    
    # 6. 完整匹配 +15分
    if parsed['full'] == target['full']:
        score += 15
    
    # 7. 日干五行同类 +5分
    same_stem_group = {
        '甲': '木', '乙': '木',
        '丙': '火', '丁': '火',
        '戊': '土', '己': '土',
        '庚': '金', '辛': '金',
        '壬': '水', '癸': '水',
    }
    if target['day_stem'] in same_stem_group and parsed['day_stem'] in same_stem_group:
        if same_stem_group[parsed['day_stem']] == same_stem_group[target['day_stem']]:
            score += 5
    
    return min(score, 100)

def extract_bazi_from_note(note):
    """从备注中提取八字"""
    if not note:
        return ''
    m = re.search(r'[\u4e00-\u9fff]{2}\s+[\u4e00-\u9fff]{2}\s+[\u4e00-\u9fff]{2}\s+[\u4e00-\u9fff]{2}', note)
    return m.group() if m else ''

# ── 搜索主函数 ──
def search(target_bazi, top_n=5, source_filter=None, min_score=10):
    idx = load_index()
    target = parse_bazi(target_bazi)
    if not target:
        print(f'❌ 八字格式错误。正确格式: "甲子 丙寅 戊辰 庚申"')
        return
    
    print(f'🔍 检索八字: {target["full"]}')
    print(f'   日主: {target["day_stem"]}日 · 日支: {target["day_branch"]}（夫妻宫）')
    print(f'   案例库总量: {len(idx)} 条')
    print('─' * 60)
    
    # 评分
    scored = []
    for item in idx:
        bazi = item.get('bazi', '') or extract_bazi_from_note(item.get('note', ''))
        if not bazi or len(bazi) < 10:
            continue
        
        s = score_match(bazi, target)
        if s < min_score:
            continue
        
        if source_filter and source_filter not in item.get('source', ''):
            continue
        
        scored.append((s, item))
    
    scored.sort(key=lambda x: -x[0])
    
    # 输出
    if not scored:
        print('😅 未找到相似案例')
        return
    
    exact_matches = [s for s in scored if s[0] >= 85]
    high_matches = [s for s in scored if 60 <= s[0] < 85]
    medium_matches = [s for s in scored if 30 <= s[0] < 60]
    
    print(f'\n📊 匹配结果:')
    if exact_matches:
        print(f'   🎯 完全相同: {len(exact_matches)} 条')
    if high_matches:
        print(f'   🔥 高度相似: {len(high_matches)} 条')
    if medium_matches:
        print(f'   📌 部分相似: {len(medium_matches)} 条')
    
    print(f'\n{"="*60}')
    print(f'🏆 Top {min(top_n, len(scored))} 推荐命例')
    print(f'{"="*60}')
    
    shown = 0
    for score, item in scored[:top_n]:
        shown += 1
        bazi = item.get('bazi', '') or extract_bazi_from_note(item.get('note', ''))
        name = item.get('name', '佚名')
        source = item.get('source', '未知')
        note = item.get('note', item.get('备注', ''))
        
        # 相似度标签
        if score >= 85:
            tag = '🎯 完全相同'
        elif score >= 60:
            tag = '🔥 高度相似'
        elif score >= 40:
            tag = '📌 比较相似'
        else:
            tag = '🔗 部分相似'
        
        print(f'\n── {shown}. {tag} (匹配度: {score}/100) ──')
        print(f'   八字: {bazi}')
        print(f'   姓名: {name}')
        print(f'   来源: {source}')
        if note:
            print(f'   备注: {note[:200]}')
    
    # 统计来源分布
    source_counts = Counter(item['source'] for _, item in scored[:50])
    if source_counts:
        print(f'\n📋 来源分布（Top50匹配）:')
        for src, count in source_counts.most_common(5):
            print(f'   {src}: {count}例')

# ── 交互模式 ──
def interactive_mode():
    print('═' * 60)
    print('  福运堂 · 命理案例检索系统')
    print('  案例库: 10,856 条真实八字')
    print('═' * 60)
    print('输入八字即可检索相似案例（格式: 甲子 丙寅 戊辰 庚申）')
    print('输入 q 退出\n')
    
    while True:
        try:
            raw = input('八字 > ').strip()
            if raw.lower() in ('q', 'quit', 'exit'):
                break
            if not raw:
                continue
            search(raw)
            print()
        except KeyboardInterrupt:
            break
        except EOFError:
            break

# ── 命令行入口 ──
if __name__ == '__main__':
    if len(sys.argv) < 2 or sys.argv[1] in ('-h', '--help'):
        print(__doc__)
        sys.exit(0)
    
    if sys.argv[1] == '交互':
        interactive_mode()
    else:
        top_n = 3
        source_filter = None
        
        args = sys.argv[1:]
        for i, arg in enumerate(args):
            if arg == '--top' and i+1 < len(args):
                top_n = int(args[i+1])
            elif arg == '--source' and i+1 < len(args):
                source_filter = args[i+1]
        
        # 第一个非选项参数是八字
        bazi = args[0]
        if bazi.startswith('--'):
            bazi = args[1] if len(args) > 1 else ''
        
        search(bazi, top_n=top_n, source_filter=source_filter)
