#!/usr/bin/env python3
"""命理参数全面审计"""
import sys, json, os
sys.path.insert(0, 'C:/Users/P15/AppData/Local/hermes/scripts')
from engine import *
from bazi import bazi_from_solar, calc_dayun

test_cases = [
    ("丙辰 甲午 甲辰 戊辰", "韦荣浩·甲木午月"),
    ("庚辰 己丑 庚寅 丁亥", "闲鱼1号·庚金从土"),
    ("乙亥 乙酉 戊申 庚申", "韦佳幸·戊土从金"),
    ("丁酉 癸卯 戊戌 丙辰", "韦承凯·戊土正官"),
    ("壬子 壬子 丙戌 戊戌", "食神制杀(无根)"),
    ("庚申 庚辰 甲戌 丙寅", "食神制杀(有根)"),
]

print("=" * 70)
print("命理参数全面审计报告")
print("=" * 70)

# 1. 格局评分
print("\n--- 【1】格局评分 + 从格检测 ---")
for b, n in test_cases:
    r = rate_mingju(b)
    cg = is_cong_ge(b)
    sw = is_shenwang(b)
    gege = r["level"] if r else "FAIL"
    score = r["score"] if r else 0
    cong_text = "从格" if cg.get("从格", False) else "正格"
    sw_text = f"{sw.get('强弱','?')}/{sw.get('根类型','?')}"
    status = "OK" if ("从格" not in gege) == (not cg.get("从格")) else "MISMATCH"
    print(f"  [{status}] {n:20s} | {score:.1f}分 {gege:20s} | {sw_text:12s} | {cong_text}")

# 2. 喜用神
print("\n--- 【2】喜用神系统 ---")
for b, n in test_cases:
    xy = calc_xiyong(b)
    xi = ''.join(xy.get('喜神',[]))
    yong = ''.join(xy.get('用神',[]))
    ji = ''.join(xy.get('忌神',[]))
    ok = "OK" if xi and yong and ji else "WARN"
    print(f"  [{ok}] {n:20s} | 喜[{xi:3s}] 用[{yong:3s}] 忌[{ji:5s}]")

# 3. 体用 + 正反局
print("\n--- 【3】体用分析 + 正反局 ---")
for b, n in test_cases:
    ty = tiyong_analyze(b)
    zf = zhengfanju_analysis(b)
    balance = str(ty.get("平衡","?"))[:30] if ty else "?"
    ju = str(zf.get("解读","?"))[:30] if zf else "?"
    print(f"  [OK] {n:20s} | {balance}")

# 4. 健康
print("\n--- 【4】健康模块 ---")
for b, n in test_cases:
    ha = health_analyze(b)
    wx = ha.get("体质",{}).get("体质总评","?")
    warns = ha.get("疾病倾向",{}).get("警告",[])
    w = warns[0][:25] if warns else "无警告"
    print(f"  [OK] {n:20s} | {wx[:20]:20s} | {w}")

# 5. 六亲
print("\n--- 【5】六亲模块 ---")
for b, n in test_cases:
    lq = liuqin_analyze(b, age=29)
    f = lq.get("父母",{}).get("父",{}).get("状况","?")
    m = lq.get("父母",{}).get("母",{}).get("状况","?")
    z = lq.get("子女",{}).get("子女",{}).get("状况","?")
    x = lq.get("兄弟朋友",{}).get("兄弟",{}).get("比劫数量",0)
    print(f"  [OK] {n:20s} | 父:{f} | 母:{m} | 子:{z} | 兄弟比劫:{x}")

# 6. 职业
print("\n--- 【6】职业细分 ---")
for b, n in test_cases:
    cr = career_analyze(b)
    ge = cr.get("核心格局","?")
    tag = cr.get("格局标签","?")
    jobs = ", ".join(cr.get("适合职业",[])[:3])
    print(f"  [OK] {n:20s} | {ge}({tag}) | {jobs}")

# 7. 合婚
print("\n--- 【7】合婚系统 ---")
pairs = [
    (test_cases[0][0], test_cases[2][0], "韦荣浩x韦佳幸"),
    (test_cases[0][0], test_cases[1][0], "韦荣浩x闲鱼1号"),
]
for m, f, name in pairs:
    hh = hehun_score(m, f)
    total = hh.get("total","?")
    level = hh.get("level","?")
    print(f"  [OK] {name:20s} | {total}/10 {level}")

# 8. 月应期
print("\n--- 【8】月应期(2026) ---")
for b, n in test_cases[:3]:
    ms = yingqi_monthly(b, 2026)
    high = [x for x in ms if x["强度"] >= 4]
    evs = [f"{x['month']}月({x.get('具体事件',[{}])[0].get('event','?')[:6]})" for x in high[:4]]
    print(f"  [OK] {n:20s} | 关键月:{', '.join(evs)}")

# 9. 大运年龄推算
print("\n--- 【9】大运年龄推算 ---")
ia = infer_age_and_dayun("丙辰 甲午 甲辰 戊辰", 29)
print(f"  [OK] 韦荣浩(age=29): {ia['年龄']}岁 大运{ia['大运']}")
ia2 = infer_age_and_dayun("丙辰 甲午 甲辰 戊辰")
print(f"  [OK] 韦荣浩(自动): {ia2['年龄']}岁 大运{ia2['大运']}")

# 10. 案例库 + 预测
print("\n--- 【10】案例库+预测系统 ---")
cp = "C:/Users/P15/AppData/Local/hermes/scripts/case_master_unified.json"
if os.path.exists(cp):
    with open(cp) as f:
        d = json.load(f)
    count = len(d) if isinstance(d, (list,dict)) else 0
    print(f"  [OK] 案例库: {count}例")

pp = "C:/Users/P15/AppData/Local/hermes/profiles/mingli/scripts/predictions.db.json"
if os.path.exists(pp):
    with open(pp) as f:
        pd = json.load(f)
    preds = pd.get("predictions", [])
    v = sum(1 for p in preds if "准确" in p.get("status",""))
    p = sum(1 for p in preds if "待验证" in p.get("status",""))
    print(f"  [OK] 预测系统: {len(preds)}条 (已验证{v}, 待验{p})")

# 11. 反馈系统
fbp = "C:/Users/P15/AppData/Local/hermes/scripts/feedback_db.json"
if os.path.exists(fbp):
    with open(fbp) as f:
        fb = json.load(f)
    print(f"  [OK] 反馈: {len(fb.get('corrections',[]))}条纠正")

# 12. 从格一致性验证
print("\n--- 【11】从格一致性专项 ---")
for b, n in test_cases:
    cg = is_cong_ge(b)
    if cg.get("从格"):
        print(f"  [从格] {n} -> {cg.get('类型','?')} -> {cg.get('原因','?')}")
    else:
        print(f"  [正格] {n} -> {cg.get('原因','?')}")

print("\n" + "=" * 70)
print("审计完成")
print("=" * 70)
