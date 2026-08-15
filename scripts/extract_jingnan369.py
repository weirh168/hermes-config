#!/usr/bin/env python3
"""专门提取京南369案例，去重后灌入 case_index.json"""
import json, re, os, sys
sys.path.insert(0, 'C:/Users/P15/AppData/Local/hermes/scripts')
from engine import get_shishen, parse_bazi, GAN_WX, ZHI_WX

INDEX_PATH = 'C:/Users/P15/AppData/Local/hermes/scripts/case_index.json'

TG = "[甲乙丙丁戊己庚辛壬癸]"
DZ = "[子丑寅卯辰巳午未申酉戌亥]"
BAZI_RE = re.compile(rf"({TG}{DZ})\s({TG}{DZ})\s({TG}{DZ})\s({TG}{DZ})")
TABLE_TG = re.compile(r"天干\s*\|\s*" + TG + DZ + r"\s*\|\s*" + TG + DZ + r"\s*\|\s*" + TG + DZ + r"\s*\|\s*" + TG + DZ)
TABLE_DZ = re.compile(r"地支\s*\|\s*" + TG + DZ + r"\s*\|\s*" + TG + DZ + r"\s*\|\s*" + TG + DZ + r"\s*\|\s*" + TG + DZ)

def extract_all(text, filename):
    """提取所有八字+名称"""
    results = []
    seen = set()
    
    # 格式1：标准 丙辰 甲午 甲辰 戊辰
    for m in BAZI_RE.finditer(text):
        bazi = f"{m.group(1)} {m.group(2)} {m.group(3)} {m.group(4)}"
        if bazi in seen: continue
        seen.add(bazi)
        results.append((bazi, None))
    
    # 格式2：表格格式
    tg_m = TABLE_TG.search(text)
    dz_m = TABLE_DZ.search(text)
    if tg_m and dz_m:
        tgs = [p.strip() for p in tg_m.group(0).split("|")[1:5]]
        dzs = [p.strip() for p in dz_m.group(0).split("|")[1:5]]
        if len(tgs)==4 and len(dzs)==4:
            bazi = f"{tgs[0]}{dzs[0]} {tgs[1]}{dzs[1]} {tgs[2]}{dzs[2]} {tgs[3]}{dzs[3]}"
            if all(len(p)==2 for p in bazi.split()) and "—" not in bazi and bazi not in seen:
                seen.add(bazi)
                results.append((bazi, None))
    
    return results

def make_entry(bazi, fname):
    """构建索引条目"""
    parts = bazi.split()
    pd = parse_bazi(bazi)
    if not pd: return None
    dm = pd["day_gan"]
    gans = [p[0] for p in parts]
    ss_parts = []
    for g in gans:
        if g != dm:
            s = get_shishen(dm, g)
            if s: ss_parts.append(f"{g}({s})")
    
    # 从文件名提取编号
    name = os.path.splitext(fname)[0]
    # 给个友好的名称
    name = name.replace("京南带徒369例精解_", "京南369_")
    name = name.replace("京南过三关_", "京南过三关_")
    name = name.replace("C_京南369_", "JN369_")
    
    return {
        "bazi": bazi,
        "name": name[:25],
        "日主": dm,
        "十神": " ".join(ss_parts),
        "source": "京南带徒369例",
        "file": fname
    }

# === 扫描文件 ===
files_to_scan = []

# BlindSchool 中的大型文件
bs_dir = "E:/课程/福运堂知识库/02_八字命理/BlindSchool"
for f in ["京南带徒369例精解_上册.md", "京南带徒369例精解_下册.md",
          "京南过三关_上册.md", "京南过三关_中册.md", "京南过三关_下册.md"]:
    p = os.path.join(bs_dir, f)
    if os.path.exists(p):
        files_to_scan.append(p)

# 原始案例精编中的独立文件
jn_dir = "E:/课程/福运堂知识库/02_八字命理/历代命例库6_原始案例精编"
for f in sorted(os.listdir(jn_dir)):
    if f.startswith("C_京南369_") and f.endswith(".md"):
        files_to_scan.append(os.path.join(jn_dir, f))

print(f"共 {len(files_to_scan)} 个文件")

# === 提取 ===
all_entries = []
total_raw = 0
for fpath in files_to_scan:
    try:
        text = open(fpath, encoding="utf-8", errors="ignore").read()
        fname = os.path.basename(fpath)
        extracted = extract_all(text, fname)
        for bazi, _ in extracted:
            entry = make_entry(bazi, fname)
            if entry:
                all_entries.append(entry)
        total_raw += len(extracted)
    except Exception as e:
        print(f"  跳过 {fpath}: {str(e)[:50]}")

print(f"提取原始八字: {total_raw} 条")

# === 去重（自己内部重复 + 已有索引重复） ===
print(f"去重前: {len(all_entries)} 条")

# 内部去重
seen_bazi = set()
deduped = []
for e in all_entries:
    b = e["bazi"]
    if b in seen_bazi: continue
    seen_bazi.add(b)
    deduped.append(e)

print(f"内部去重后: {len(deduped)} 条")

# 对已有索引去重
existing = json.load(open(INDEX_PATH, encoding="utf-8"))
existing_bazi = {e["bazi"] for e in existing if e.get("bazi")}

new_entries = []
for e in deduped:
    if e["bazi"] not in existing_bazi:
        existing_bazi.add(e["bazi"])
        new_entries.append(e)

print(f"对已有索引去重后: {len(new_entries)} 条新增")

# === 灌入索引 ===
if new_entries:
    # 获取最大id
    max_id = max((e.get("id", 0) for e in existing), default=0)
    for e in new_entries:
        max_id += 1
        e["id"] = max_id
    
    existing.extend(new_entries)
    json.dump(existing, open(INDEX_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"✅ 已灌入 {len(new_entries)} 条，索引目前共 {len(existing)} 条")
else:
    print("⚠️ 无新增案例")

# 显示前20条新案例
print(f"\n新增案例预览:")
for e in new_entries[:20]:
    print(f"  {e['bazi']}  {e['name'][:20]}")
if len(new_entries) > 20:
    print(f"  ... 还有 {len(new_entries)-20} 条")
