#!/usr/bin/env python3
"""
命理案例标准化采集管道 v2
用法:
  python case_pipeline.py scan <目录>          # 扫描目录提取八字
  python case_pipeline.py merge                  # 合并去重到 case_index.json
  python case_pipeline.py check                  # 检查索引完整性
  python case_pipeline.py add --bazi "..." --name "某人" --十神 "..." --source "来源"
"""
import os, sys, re, json, hashlib
from datetime import datetime

SCRIPTS = "C:/Users/P15/AppData/Local/hermes/scripts"
INDEX_PATH = os.path.join(SCRIPTS, "case_index.json")
REGISTRY_PATH = os.path.join(SCRIPTS, "birth_registry.json")
PREDICT_PATH = os.path.join(SCRIPTS, "predictions.db.json")

# 八字正则：标准格式 + 年柱格式 + 四柱表格式
TG = "[甲乙丙丁戊己庚辛壬癸]"
DZ = "[子丑寅卯辰巳午未申酉戌亥]"

# 格式1: 标准 "丙辰 甲午 甲辰 戊辰"
BAZI_PATTERN = re.compile(
    rf"({TG}{DZ})\s({TG}{DZ})\s({TG}{DZ})\s({TG}{DZ})"
)

# 格式2: "年柱：庚戌 月柱：乙酉 日柱：甲辰 时柱：戊辰"
COLUMN_PATTERN = re.compile(
    rf"(?:年柱[：:]\s*)({TG}{DZ})"
    r"(?:.*?(?:月柱[：:]\s*)({TG}{DZ}))?"
    r"(?:.*?(?:日柱[：:]\s*)(?:({TG}{DZ})|——|—))?"
    r"(?:.*?(?:时柱[：:]\s*)(?:({TG}{DZ})|——|—))?"
)

# 格式3: 表格——天干一行+地支一行
TABLE_TG_PATTERN = re.compile(
    r"天干\s*\|\s*" + TG + DZ + r"\s*\|\s*" + TG + DZ + r"\s*\|\s*" + TG + DZ + r"\s*\|\s*" + TG + DZ
)
TABLE_DZ_PATTERN = re.compile(
    r"地支\s*\|\s*" + TG + DZ + r"\s*\|\s*" + TG + DZ + r"\s*\|\s*" + TG + DZ + r"\s*\|\s*" + TG + DZ
)

# 十神关键词
SHISHEN_WORDS = ["正官","七杀","正印","偏印","比肩","劫财","伤官","食神","正财","偏财"]

# 姓名提取（文件名优先，其次内容）
NAME_PATTERN = re.compile(r"(?:姓名[：:]\s*)([^\s，。、]{2,4})")
TITLE_PATTERN = re.compile(r"(?:命例|八字|案例)[：:：\s]*([^\s，。、\n]{2,6})")


def load_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except:
        return [] if path.endswith("case_index.json") else {}


def save_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def get_shishen(day_master, gan):
    """简单十神映射"""
    YANG = {"甲":"木","丙":"火","戊":"土","庚":"金","壬":"水"}
    YIN = {"乙":"木","丁":"火","己":"土","辛":"金","癸":"水"}
    
    dm_wx = YANG.get(day_master) or YIN.get(day_master, "")
    g_wx = YANG.get(gan) or YIN.get(gan, "")
    
    # 同五行
    if dm_wx == g_wx:
        if day_master in YANG:
            return "比肩" if gan in YANG else "劫财"
        else:
            return "比肩" if gan in YIN else "劫财"
    
    # 生我者印
    sheng = {"木":"水","火":"木","土":"火","金":"土","水":"金"}
    if sheng.get(dm_wx) == g_wx:
        return "正印" if (day_master in YANG and gan in YIN) or (day_master in YIN and gan in YANG) else "偏印"
    
    # 我生者食伤
    wo_sheng = {"木":"火","火":"土","土":"金","金":"水","水":"木"}
    if wo_sheng.get(dm_wx) == g_wx:
        return "食神" if (day_master in YANG and gan in YANG) or (day_master in YIN and gan in YIN) else "伤官"
    
    # 克我者官杀
    ke_wo = {"木":"金","火":"水","土":"木","金":"火","水":"土"}
    if ke_wo.get(dm_wx) == g_wx:
        return "正官" if (day_master in YANG and gan in YIN) or (day_master in YIN and gan in YANG) else "七杀"
    
    # 我克者财
    wo_ke = {"木":"土","火":"金","土":"水","金":"木","水":"火"}
    if wo_ke.get(dm_wx) == g_wx:
        return "正财" if (day_master in YANG and gan in YIN) or (day_master in YIN and gan in YANG) else "偏财"
    
    return ""


def extract_from_text(text, filename=""):
    """从文本中提取八字+十神+姓名（支持3种格式）"""
    results = []
    bazi_set = set()
    
    # ─── 格式1: 标准 "丙辰 甲午 甲辰 戊辰" ───
    for m in BAZI_PATTERN.finditer(text):
        bazi = f"{m.group(1)} {m.group(2)} {m.group(3)} {m.group(4)}"
        if bazi in bazi_set:
            continue
        bazi_set.add(bazi)
        entry = _make_entry(bazi, text, filename)
        if entry:
            results.append(entry)
    
    # ─── 格式3: 表格——天干+地支行 ───
    tg_match = TABLE_TG_PATTERN.search(text)
    dz_match = TABLE_DZ_PATTERN.search(text)
    if tg_match and dz_match:
        parts_tg = tg_match.group(0).split("|")
        parts_dz = dz_match.group(0).split("|")
        # 取列1-4（跳过表头）
        tgs = [p.strip() for p in parts_tg[1:5]]
        dzs = [p.strip() for p in parts_dz[1:5]]
        if len(tgs) == 4 and len(dzs) == 4:
            bazi = f"{tgs[0]}{dzs[0]} {tgs[1]}{dzs[1]} {tgs[2]}{dzs[2]} {tgs[3]}{dzs[3]}"
            # 验证
            if all(len(p)==2 for p in bazi.split()) and "—" not in bazi:
                if bazi not in bazi_set:
                    bazi_set.add(bazi)
                    entry = _make_entry(bazi, text, filename)
                    if entry:
                        results.append(entry)
    
    return results


def _make_entry(bazi, text, filename):
    """从八字构建索引条目"""
    parts = bazi.split()
    if len(parts) != 4:
        return None
    for p in parts:
        if len(p) != 2 or p[0] not in "甲乙丙丁戊己庚辛壬癸" or p[1] not in "子丑寅卯辰巳午未申酉戌亥":
            return None
    
    day_master = parts[2][0]
    gans = [p[0] for p in parts]
    shishen_parts = []
    for gan in gans:
        if gan != day_master:
            ss = get_shishen(day_master, gan)
            if ss:
                shishen_parts.append(f"{gan}({ss})")
    shishen_str = " ".join(shishen_parts)
    
    # 提取姓名
    name = os.path.splitext(filename)[0]
    name = re.sub(r'^\d+[\s_\-\.]+', '', name)
    name = re.sub(r'^[A-Z]\d+_', '', name)
    
    name_match = NAME_PATTERN.search(text)
    if name_match:
        name = name_match.group(1)
    
    return {
        "bazi": bazi,
        "name": name[:20],
        "日主": day_master,
        "十神": shishen_str,
        "file": filename
    }


def scan_directory(directory):
    """扫描目录提取所有八字"""
    results = []
    total = 0
    success = 0
    
    if not os.path.isdir(directory):
        print(f"❌ 目录不存在: {directory}")
        return results
    
    # 取目录名作为来源
    dir_name = os.path.basename(os.path.normpath(directory))
    
    for root, _, files in os.walk(directory):
        for fname in files:
            if not fname.endswith((".md", ".txt", ".doc")):
                continue
            total += 1
            fpath = os.path.join(root, fname)
            try:
                with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
                extracted = extract_from_text(content, fname)
                for e in extracted:
                    e["source"] = dir_name  # 标记来源
                if extracted:
                    results.extend(extracted)
                    success += 1
            except:
                pass
    
    print(f"  扫描: {total} 文件 | 含八字: {success} 文件 | 提取: {len(results)} 条")
    return results


def deduplicate_and_merge(new_entries, existing_index):
    """去重合并"""
    existing_bazi = {e["bazi"] for e in existing_index if e.get("bazi")}
    
    merged = list(existing_index)
    added = 0
    skipped = 0
    
    max_id = max((e["id"] for e in existing_index if e.get("id")), default=0)
    
    for entry in new_entries:
        if entry["bazi"] in existing_bazi:
            skipped += 1
            continue
        max_id += 1
        entry["id"] = max_id
        entry["十神"] = entry.get("十神", "")
        merged.append(entry)
        existing_bazi.add(entry["bazi"])
        added += 1
    
    return merged, added, skipped


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    
    action = sys.argv[1]
    
    # ─── scan: 扫描目录 ───
    if action == "scan":
        if len(sys.argv) < 3:
            print("用法: python case_pipeline.py scan <目录>")
            return
        target = sys.argv[2]
        print(f"\n{'='*50}")
        print(f"🔍 扫描: {target}")
        print(f"{'='*50}")
        results = scan_directory(target)
        
        # 去重（本目录内）
        seen = set()
        deduped = []
        for r in results:
            if r["bazi"] not in seen:
                seen.add(r["bazi"])
                deduped.append(r)
        
        print(f"\n📊 结果: {len(deduped)} 条唯一八字")
        for r in deduped[:10]:
            print(f"  {r['bazi']}  {r['name']}  十神:{r['十神']}")
        if len(deduped) > 10:
            print(f"  ... 还有 {len(deduped)-10} 条")
        
        # 保存临时结果
        tmp = f"/tmp/case_scan_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(deduped, f, ensure_ascii=False, indent=2)
        print(f"\n💾 已保存: {tmp}")
    
    # ─── merge: 合并到 case_index.json ───
    elif action == "merge":
        # 找最近的扫描结果
        scan_dir = "/tmp"
        scans = sorted([f for f in os.listdir(scan_dir) if f.startswith("case_scan_") and f.endswith(".json")])
        if not scans:
            print("❌ 没有找到扫描结果，先运行 case_pipeline.py scan")
            return
        
        # 加载现有索引 + 所有扫描结果
        existing = load_json(INDEX_PATH)
        existing_bazi = {}
        for e in existing:
            b = e.get("bazi", "")
            if b and b not in existing_bazi:
                existing_bazi[b] = e
        
        all_new = []
        for fname in scans:
            path = os.path.join(scan_dir, fname)
            data = json.load(open(path, encoding="utf-8"))
            all_new.extend(data)
            print(f"  {fname}: {len(data)}条")
        
        # 合并去重
        seen = set(existing_bazi.keys())
        added = 0
        skipped = 0
        for entry in all_new:
            b = entry["bazi"]
            if b in seen:
                skipped += 1
                continue
            existing_bazi[b] = entry
            seen.add(b)
            added += 1
        
        # 重排ID
        merged = []
        for i, (b, entry) in enumerate(existing_bazi.items()):
            entry["id"] = i + 1
            merged.append(entry)
        
        save_json(INDEX_PATH, merged)
        
        from collections import Counter
        sources = Counter(e.get("source","未知") for e in merged)
        
        print(f"\n📊 合并结果:")
        print(f"  原有: {len(existing)} 条")
        print(f"  新增: {added} 条")
        print(f"  跳过重复: {skipped} 条")
        print(f"  现在总计: {len(merged)} 条")
        print(f"\n来源分布:")
        for s, c in sources.most_common(15):
            print(f"  {s}: {c}")
    
    # ─── check: 检查索引 ───
    elif action == "check":
        idx = load_json(INDEX_PATH)
        print(f"\n📊 case_index.json 检查:")
        print(f"  总条数: {len(idx)}")
        
        # 检查重复
        bazi_count = {}
        for e in idx:
            b = e.get("bazi", "")
            bazi_count[b] = bazi_count.get(b, 0) + 1
        dupes = {k:v for k,v in bazi_count.items() if v > 1}
        if dupes:
            print(f"  ⚠️ 重复八字: {len(dupes)} 组")
            for b, c in list(dupes.items())[:5]:
                print(f"    {b}: {c}次")
        else:
            print(f"  ✅ 无重复八字")
        
        # 统计来源
        sources = {}
        for e in idx:
            s = e.get("source", e.get("file", "未知"))
            sources[s] = sources.get(s, 0) + 1
        print(f"\n  来源分布:")
        for s, c in sorted(sources.items(), key=lambda x:-x[1])[:10]:
            print(f"    {os.path.basename(s) or s}: {c}")
    
    # ─── add: 手动添加一条 ───
    elif action == "add":
        kwargs = {}
        for i in range(2, len(sys.argv)-1, 2):
            key = sys.argv[i].lstrip("--")
            kwargs[key] = sys.argv[i+1]
        
        bazi = kwargs.get("bazi", "")
        if not bazi:
            print("❌ 需要 --bazi")
            return
        
        # 验证八字格式
        if not BAZI_PATTERN.match(bazi):
            print(f"❌ 八字格式不对: {bazi}")
            return
        
        dm = bazi.split()[2][0]
        
        idx = load_json(INDEX_PATH)
        existing_bazi = {e["bazi"] for e in idx}
        if bazi in existing_bazi:
            print(f"⚠️ 八字已存在: {bazi}")
            return
        
        max_id = max((e["id"] for e in idx if e.get("id")), default=0)
        entry = {
            "id": max_id + 1,
            "name": kwargs.get("name", ""),
            "bazi": bazi,
            "日主": dm,
            "十神": kwargs.get("十神", ""),
            "source": kwargs.get("source", "manual"),
            "file": kwargs.get("file", ""),
        }
        idx.append(entry)
        save_json(INDEX_PATH, idx)
        print(f"✅ 已添加: {bazi} {kwargs.get('name','')}")
        print(f"  现在共 {len(idx)} 条")
    
    else:
        print(f"❌ 未知操作: {action}")
        print(__doc__)


if __name__ == "__main__":
    main()
