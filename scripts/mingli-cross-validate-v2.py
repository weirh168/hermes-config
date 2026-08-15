#!/usr/bin/env python3
"""
盲派 vs 子平派交叉验证
用10,775条案例对比两派结论，找出矛盾点
"""
import sys, os, json, random
sys.path.insert(0, "C:/Users/P15/AppData/Local/hermes/scripts")
from engine import rate_mingju, parse_bazi, get_shishen, is_shenwang, is_cong_ge
from engine import sushi_zuogong, sushi_jialiwai, tian_gan_wuhe, cai_check_muku
from engine import GAN_WX, ZHI_WX
from collections import Counter, defaultdict

INDEX_PATH = "C:/Users/P15/AppData/Local/hermes/scripts/case_index.json"
idx = json.load(open(INDEX_PATH, encoding="utf-8"))
valid = [c for c in idx if c.get("bazi") and len(c.get("bazi","").split())==4 and "时缺" not in c["bazi"]]
print(f"📊 案例库: {len(idx)} 条 | 有效: {len(valid)} 条\n")

sample = random.Random(42).sample(valid, min(3000, len(valid)))

# ═══ 1. 盲派函数结果统计 ═══
print("="*60)
print("📊 盲派函数结果分布")
print("="*60)

zuogong_stats = Counter()
jiali_modes = Counter()
wuhe_stats = Counter()
muku_stats = Counter()

for c in sample:
    bazi = c["bazi"]
    try:
        zg = sushi_zuogong(bazi)
        if zg and "做功" in zg:
            for w in zg["做功"]:
                zuogong_stats[w] += 1
        
        jl = sushi_jialiwai(bazi)
        if jl and "模式" in jl:
            jiali_modes[jl["模式"][:12]] += 1
        
        wh = tian_gan_wuhe(bazi)
        if wh:
            for k in wh:
                wuhe_stats[k[:15]] += 1
        
        mk = cai_check_muku(bazi)
        if mk:
            for k, v in mk.items():
                muku_stats[f"{k}={str(v)[:15]}"] += 1
    except: pass

print(f"\n  做功类型分布:")
for w, c in zuogong_stats.most_common(10):
    print(f"    {w:<20s} {c}条")

print(f"\n  家里家外模式分布:")
for m, c in jiali_modes.most_common():
    print(f"    {m:<20s} {c}条")

# ═══ 2. 盲派 vs 子平评分交叉对比 ═══
print(f"\n{'='*60}")
print("📊 盲派 vs 子平评分交叉对比")
print("="*60)

comparisons = []
for c in sample:
    bazi = c["bazi"]
    try:
        r = rate_mingju(bazi)
        if not r: continue
        score = r["score"]
        
        zg = sushi_zuogong(bazi)
        jl = sushi_jialiwai(bazi)
        
        has_zuogong = bool(zg and zg.get("做功") and zg["做功"] != ["做功不明显→按常规五行生克判断"])
        jiali_only = jl and "全在家内" in jl.get("模式","")
        jiawai_only = jl and "全在家外" in jl.get("模式","")
        
        comparisons.append({
            "score": score, "bazi": bazi, "name": c.get("name","?"),
            "做功": has_zuogong, "家里": jiali_only, "家外": jiawai_only
        })
    except: pass

# 对比：有做功 vs 无做功
zg_yes = [c for c in comparisons if c["做功"]]
zg_no = [c for c in comparisons if not c["做功"]]
if zg_yes and zg_no:
    avg_yes = sum(c["score"] for c in zg_yes)/len(zg_yes)
    avg_no = sum(c["score"] for c in zg_no)/len(zg_no)
    print(f"\n  有做功: 平均{avg_yes:.2f} (n={len(zg_yes)}) {'🔥' if avg_yes>avg_no else '❌'}")
    print(f"  无做功: 平均{avg_no:.2f} (n={len(zg_no)})")

# 对比：家里 vs 家外
jiali_yes = [c for c in comparisons if c["家里"]]
jiawai_yes = [c for c in comparisons if c["家外"]]
if jiali_yes and jiawai_yes:
    avg_li = sum(c["score"] for c in jiali_yes)/len(jiali_yes)
    avg_wai = sum(c["score"] for c in jiawai_yes)/len(jiawai_yes)
    print(f"  财官全在家内(创业型): 平均{avg_li:.2f} (n={len(jiali_yes)})")
    print(f"  财官全在家外(打工型): 平均{avg_wai:.2f} (n={len(jiawai_yes)})")

# ═══ 3. 矛盾案例检测 ═══
print(f"\n{'='*60}")
print("🔍 矛盾案例检测（盲派说吉 × 子平说凶）")
print("="*60)

conflicts = []
for c in sample:
    bazi = c["bazi"]
    try:
        r = rate_mingju(bazi)
        if not r: continue
        zg = sushi_zuogong(bazi)
        has_work = bool(zg and zg.get("做功") and zg["做功"] != ["做功不明显→按常规五行生克判断"])
        
        # 矛盾1：盲派说有做功（吉）但子平评分低（<2.8）
        if has_work and r["score"] < 2.8:
            conflicts.append(("做功但评分低", c["name"], bazi, r["score"], str(zg)))
        # 矛盾2：盲派说无做功（凶）但子平评分高（>4.0）
        if not has_work and r["score"] >= 4.0:
            conflicts.append(("无做功但评分高", c["name"], bazi, r["score"], str(zg)))
    except: pass

print(f"\n  矛盾案例总数: {len(conflicts)}")
print(f"\n  【做功但评分低】— 盲派说吉、子平说凶:")
for t, n, b, s, z in [x for x in conflicts if x[0]=="做功但评分低"][:10]:
    print(f"    {n:<10s} {b:<20s} 子平{s:.1f}分 | {z[:50]}")

print(f"\n  【无做功但评分高】— 盲派说凶、子平说吉:")
for t, n, b, s, z in [x for x in conflicts if x[0]=="无做功但评分高"][:10]:
    print(f"    {n:<10s} {b:<20s} 子平{s:.1f}分 | {z[:50]}")

# ═══ 4. 各做功类型的子平评分 ═══
print(f"\n{'='*60}")
print("📊 各做功类型 × 子平评分")
print("="*60)

work_scores = defaultdict(list)
for c in sample:
    bazi = c["bazi"]
    try:
        r = rate_mingju(bazi)
        if not r: continue
        zg = sushi_zuogong(bazi)
        if zg and "做功" in zg:
            for w in zg["做功"]:
                work_scores[w].append(r["score"])
    except: pass

for w, scores in sorted(work_scores.items(), key=lambda x: -sum(x[1])/len(x[1])):
    if len(scores) >= 5:
        avg = sum(scores)/len(scores)
        print(f"  {w:<25s} 平均{avg:.2f} (n={len(scores)})")

# ═══ 5. 结论 ═══
print(f"\n{'='*60}")
print("📋 交叉验证结论")
print("="*60)

conflict_rate = len(conflicts) / len(comparisons) * 100
print(f"""
  总验证案例: {len(comparisons)} 条
  矛盾案例:   {len(conflicts)} 条 ({conflict_rate:.1f}%)
  
  {'✅ 两派一致性高 (矛盾率<5%)' if conflict_rate < 5 else '⚠️ 两派存在系统性差异'}

  建议:
  {'1. 盲派做功能量已融入评分系统，不需额外调整' if conflict_rate < 5 else '1. 需要根据矛盾案例调整盲派函数阈值'}
  {'2. 在家里家外/做功分析可作为补充输出' if conflict_rate < 5 else '2. 优先修补矛盾最大的做功类型'}
  {'3. 当前参数锁定，开始内容生产' if conflict_rate < 5 else '3. 需要再调一轮参数'}
""")
