#!/usr/bin/env python3
"""
批量运行所有案例通过引擎，收集分析结果做统计校准
"""
import json, sys, os, time
from collections import Counter, defaultdict

sys.path.insert(0, 'C:/Users/P15/AppData/Local/hermes/scripts')
from engine import (
    is_shenwang, is_cong_ge, calc_xiyong, rate_mingju, parse_bazi,
    get_shishen, check_tiaohou, cai_tag
)

INDEX = json.load(open('C:/Users/P15/AppData/Local/hermes/scripts/case_index.json', encoding='utf-8'))

results = []
errors = []
stats = {
    "total": 0,
    "errors": 0,
    "强弱分布": Counter(),
    "从格分布": Counter(),
    "格局等级分布": Counter(),
    "分数分布": [],
    "调候降级": 0,
    "身弱_从格不成立": 0,
    "喜神分布": Counter(),
    "用神分布": Counter(),
    "忌神分布": Counter(),
}

for i, case in enumerate(INDEX):
    bazi = case.get("bazi", "")
    if not bazi:
        continue
    
    # 跳过不完整的八字
    parts = bazi.split()
    if len(parts) != 4 or any(len(p) != 2 for p in parts):
        continue
    
    try:
        pd = parse_bazi(bazi)
        if not pd:
            continue
        
        dm = pd["day_gan"]
        sw = is_shenwang(bazi)
        cg = is_cong_ge(bazi)
        xy = calc_xiyong(bazi)
        rm = rate_mingju(bazi)
        th = check_tiaohou(bazi)
        ct = cai_tag(bazi)
        
        # 天干十神
        gans = [parts[j][0] for j in range(4)]
        ss_list = []
        for gan in gans:
            if gan != dm:
                ss = get_shishen(dm, gan)
                if ss:
                    ss_list.append(ss)
        
        entry = {
            "id": case.get("id"),
            "name": case.get("name", "")[:15],
            "bazi": bazi,
            "日主": dm,
            "十神": " ".join(ss_list),
            "强弱": sw["强弱"],
            "从格": cg["类型"],
            "分数": rm.get("score", 0),
            "等级": rm.get("level", "未知"),
            "调候": th.get("调候","无"),
            "喜神": xy.get("喜神", []),
            "用神": xy.get("用神", []),
            "忌神": xy.get("忌神", []),
        }
        results.append(entry)
        
        # 累计统计
        stats["total"] += 1
        stats["强弱分布"][sw["强弱"]] += 1
        stats["从格分布"][cg["类型"]] += 1
        stats["格局等级分布"][rm.get("level", "未知")] += 1
        stats["分数分布"].append(rm.get("score", 0))
        if th.get("降级"):
            stats["调候降级"] += 1
        for x in xy.get("喜神", []):
            stats["喜神分布"][x] += 1
        for x in xy.get("用神", []):
            stats["用神分布"][x] += 1
        for x in xy.get("忌神", []):
            stats["忌神分布"][x] += 1
        
    except Exception as e:
        errors.append({"bazi": bazi, "error": str(e)[:60]})
        stats["errors"] += 1

# 分数统计
scores = stats["分数分布"]
if scores:
    stats["分数均值"] = round(sum(scores) / len(scores), 2)
    stats["分数中位数"] = sorted(scores)[len(scores)//2]
    stats["分数标准差"] = round((sum((x - sum(scores)/len(scores))**2 for x in scores) / len(scores))**0.5, 2)
    stats["分数区间"] = f"{min(scores)}-{max(scores)}"

# 输出统计报告
print("="*50)
print("命理引擎批量校验报告")
print(f"案例总数: {stats['total']} | 错误: {stats['errors']}")
print("="*50)

print(f"\n❶ 强弱分布:")
for k, v in stats["强弱分布"].most_common():
    pct = v/stats["total"]*100
    print(f"  {k}: {v} ({pct:.1f}%)")

print(f"\n❷ 从格分布:")
for k, v in stats["从格分布"].most_common():
    pct = v/stats["total"]*100
    print(f"  {k}: {v} ({pct:.1f}%)")

print(f"\n❸ 格局等级:")
for k, v in stats["格局等级分布"].most_common():
    pct = v/stats["total"]*100
    print(f"  {k}: {v} ({pct:.1f}%)")

print(f"\n❹ 分数统计:")
print(f"  均值: {stats['分数均值']} | 中位数: {stats['分数中位数']} | 标准差: {stats['分数标准差']}")
print(f"  区间: {stats['分数区间']}")

# 按来源分组看分数差异
source_scores = defaultdict(list)
for case in INDEX:
    src = case.get("source", "未知")
    b = case.get("bazi", "")
    parts = b.split()
    if len(parts) != 4:
        continue
    for r in results:
        if r["bazi"] == b:
            source_scores[src].append(r["分数"])
            break

print(f"\n❺ 按来源平均分:")
for src, scs in sorted(source_scores.items(), key=lambda x: -sum(x[1])/len(x[1])):
    avg = sum(scs)/len(scs)
    print(f"  {src[:20]}: {len(scs)}条 均分{avg:.2f}")

# 保存完整结果
output = {
    "stats": {k:v for k,v in stats.items() if k != "分数分布"},
    "results": results,
    "errors": errors[:20]
}
with open('C:/Users/P15/AppData/Local/hermes/scripts/batch_verify_results.json', 'w', encoding='utf-8') as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print(f"\n完整结果已保存: batch_verify_results.json")
