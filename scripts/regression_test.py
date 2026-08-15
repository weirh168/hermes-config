#!/usr/bin/env python3
"""锚点回归测试 — 验证大运计算的完整正确性
每日自动运行，发现偏离立即报警。
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))

VERDICT = {"pass": 0, "fail": 0, "skip": 0}

def check(label, actual, expected, exact=True):
    if exact and actual == expected:
        VERDICT["pass"] += 1
        print(f"  ✅ {label}: {actual}")
    elif not exact and expected in actual:
        VERDICT["pass"] += 1
        print(f"  ✅ {label}: {actual}")
    else:
        VERDICT["fail"] += 1
        print(f"  ❌ {label}: 期望={expected}, 实际={actual}")

def run_anchor_tests():
    from bazi import calc_dayun
    from engine import analyze

    print("=" * 50)
    print("  锚点回归测试 · 大运链路")
    print("=" * 50)

    # ═══ 测试1: 韦荣浩 精确模式 ═══
    print("\n--- 测试1: 韦荣浩(精确农历) ---")
    ra = analyze("丙辰 甲午 甲辰 戊辰", age=50, gender="male",
                 birth_lunar=(1976,5,24), auto_record=False)
    t = ra["年龄推算"]
    check("出生年", t["出生年"], 1976)
    check("年龄", t["年龄"], 50)
    check("当前大运", t["大运"], "己亥")
    check("起运年龄(岁)", t["起运"], 5)
    check("大运[0]", t["大运列表"][0], "乙未(5-14)")
    check("大运[1]", t["大运列表"][1], "丙申(15-24)")
    check("大运[2]", t["大运列表"][2], "丁酉(25-34)")
    check("大运[3]", t["大运列表"][3], "戊戌(35-44)")
    check("大运[4]", t["大运列表"][4], "己亥(45-54)")
    check("大运[5]", t["大运列表"][5], "庚子(55-64)")

    # ═══ 测试2: 韦荣浩 自动查注册表 ═══
    print("\n--- 测试2: 韦荣浩(自动查注册表) ---")
    ra2 = analyze("丙辰 甲午 甲辰 戊辰", age=50, auto_record=False)
    t2 = ra2["年龄推算"]
    check("[注册表]起运", t2["起运"], 5)
    check("[注册表]大运第一个", t2["大运列表"][0], "乙未(5-14)")

    # ═══ 测试3: 阳年女(逆排) ═══
    print("\n--- 测试3: 阳年女逆排 ---")
    dy = calc_dayun(1976, 6, 21, 8, 0, False)
    dayun_list = dy.get("大运", [])
    check("女性逆排[0]", f"{dayun_list[0][0]}{dayun_list[0][1]}", "癸巳")
    check("女性逆排[1]", f"{dayun_list[1][0]}{dayun_list[1][1]}", "壬辰")

    # ═══ 测试4: 阴年男(逆排) ═══
    print("\n--- 测试4: 阴年男(逆排 丁巳年 丙午月) ---")
    dy2 = calc_dayun(1977, 6, 21, 8, 0, True)
    d2 = dy2.get("大运", [])
    check("阴男逆排[0]", f"{d2[0][0]}{d2[0][1]}", "乙巳")

    # ═══ 测试5: 阴年女(顺排) ═══
    print("\n--- 测试5: 阴年女顺排(丁巳年 丙午月) ---")
    dy3 = calc_dayun(1977, 6, 21, 8, 0, False)
    d3 = dy3.get("大运", [])
    check("阴女顺排[0]", f"{d3[0][0]}{d3[0][1]}", "丁未")

    # ═══ 测试6: 从格误判修复 ═══
    print("\n--- 测试6: 从格判定(韦鉴霖) ---")
    from engine import is_cong_ge, is_shenwang, calc_xiyong
    cg = is_cong_ge("丁酉 丙午 癸未 癸亥")
    check("韦鉴霖从格=False", cg["从格"], False)
    check("韦鉴霖从格原因", cg["原因"], "地支藏水根气，按正格论")

    sw = is_shenwang("丁酉 丙午 癸未 癸亥")
    check("韦鉴霖身强弱", sw["强弱"], "中/偏弱")
    check("韦鉴霖根类型", sw["根类型"], "强根(亥)")

    xy = calc_xiyong("丁酉 丙午 癸未 癸亥")
    check("韦鉴霖喜神含水", "水" in str(xy.get("喜神", [])), True)

    # ═══ 测试7: 身强弱边界 ═══
    print("\n--- 测试7: 身强弱边界 ---")
    check("甲木寅月得令", is_shenwang("甲寅 丙寅 甲子 戊辰")["强弱"], "身旺")
    check("庚金卯月失令", is_shenwang("庚申 己卯 庚辰 丙子")["强弱"], "中/偏弱")
    check("戊土寅月被克", is_shenwang("戊子 甲寅 戊午 丁巳")["强弱"], "身弱")

    # ═══ 测试8: 四大命例喜用神 ═══
    print("\n--- 测试8: 四大命例喜用神 ---")
    xy1 = calc_xiyong("丙辰 甲午 甲辰 戊辰")
    check("韦荣浩喜水", "水" in str(xy1.get("喜神", [])), True)
    xy2 = calc_xiyong("乙酉 丙戌 甲戌 乙亥")
    check("韦浚森喜水", "水" in str(xy2.get("喜神", [])), True)
    xy3 = calc_xiyong("丙辰 辛卯 庚午 丁亥")
    check("梁秀玉喜土", "土" in str(xy3.get("喜神", [])), True)

    # ═══ 结论 ═══
    print("\n" + "=" * 50)
    total = VERDICT["pass"] + VERDICT["fail"]
    if VERDICT["fail"] == 0:
        print(f"  全部通过: {VERDICT['pass']}/{total} ✅")
        sys.exit(0)
    else:
        print(f"  失败: {VERDICT['fail']}/{total} ❌")
        sys.exit(1)

if __name__ == "__main__":
    run_anchor_tests()
