#!/usr/bin/env python3
"""全量扫描命理知识库，提取八字，去重灌入索引"""
import json, os, re, sys, glob
sys.path.insert(0, 'C:/Users/P15/AppData/Local/hermes/scripts')
from engine import get_shishen, parse_bazi, GAN_WX

INDEX_PATH = 'C:/Users/P15/AppData/Local/hermes/scripts/case_index.json'

TG = "[甲乙丙丁戊己庚辛壬癸]"
DZ = "[子丑寅卯辰巳午未申酉戌亥]"
BAZI_RE = re.compile(rf"({TG}{DZ})\s({TG}{DZ})\s({TG}{DZ})\s({TG}{DZ})")
TABLE_TG = re.compile(r"天干\s*\|\s*" + TG + DZ + r"\s*\|\s*" + TG + DZ + r"\s*\|\s*" + TG + DZ + r"\s*\|\s*" + TG + DZ)
TABLE_DZ = re.compile(r"地支\s*\|\s*" + TG + DZ + r"\s*\|\s*" + TG + DZ + r"\s*\|\s*" + TG + DZ + r"\s*\|\s*" + TG + DZ)

DIRS = [
    "E:/课程/命理知识库/03_八字命理",
    "E:/课程/福运堂知识库/02_八字命理/历代命例库",
    "E:/课程/福运堂知识库/02_八字命理/历代命例库2_文人名臣",
    "E:/课程/福运堂知识库/02_八字命理/历代命例库3_近代人物",
    "E:/课程/福运堂知识库/02_八字命理/历代命例库4_现当代名人",
    "E:/课程/福运堂知识库/02_八字命理/历代命例库5_古籍民间",
    "E:/课程/福运堂知识库/02_八字命理/历代命例库6_原始案例精编",
    "E:/课程/福运堂知识库/02_八字命理/BlindSchool",
]

def extract_from_file(text, fname):
    """提取一个文件中的所有八字"""
    seen = set()
    results = []
    
    # 格式1: 标准八字
    for m in BAZI_RE.finditer(text):
        bazi = f"{m.group(1)} {m.group(2)} {m.group(3)} {m.group(4)}"
        if bazi in seen: continue
        seen.add(bazi)
        results.append(bazi)
    
    # 格式2: 表格
    tg = TABLE_TG.search(text)
    dz = TABLE_DZ.search(text)
    if tg and dz:
        tgs = [p.strip() for p in tg.group(0).split("|")[1:5]]
        dzs = [p.strip() for p in dz.group(0).split("|")[1:5]]
        if len(tgs)==4 and len(dzs)==4:
            bazi = f"{tgs[0]}{dzs[0]} {tgs[1]}{dzs[1]} {tgs[2]}{dzs[2]} {tgs[3]}{dzs[3]}"
            if all(len(p)==2 for p in bazi.split()) and "—" not in bazi and bazi not in seen:
                seen.add(bazi)
                results.append(bazi)
    
    return results

def make_entry(bazi, fname, dirname):
    """构建索引条目"""
    parts = bazi.split()
    dm = parts[2][0]
    gans = [p[0] for p in parts]
    ss_parts = []
    for g in gans:
        if g != dm:
            s = get_shishen(dm, g)
            if s: ss_parts.append(f"{g}({s})")
    
    name = os.path.splitext(fname)[0]
    name = re.sub(r'^[A-Z]\d+_', '', name)
    name = re.sub(r'^\d+[\s_\-\.]+', '', name)
    
    return {
        "bazi": bazi,
        "name": name[:30],
        "日主": dm,
        "十神": " ".join(ss_parts),
        "source": dirname,
        "file": fname,
    }

# ===== 扫描 =====
existing = json.load(open(INDEX_PATH, encoding="utf-8"))
existing_bazi = {e["bazi"] for e in existing if e.get("bazi")}

all_new = []
stats = {}

for d in DIRS:
    if not os.path.isdir(d):
        stats[d] = f"❌ 不存在"
        continue
    
    dirname = os.path.basename(os.path.normpath(d))
    total_files = 0
    found_files = 0
    new_for_dir = []
    
    for root, _, files in os.walk(d):
        for fname in files:
            if not fname.endswith((".md", ".txt")):
                continue
            total_files += 1
            fpath = os.path.join(root, fname)
            try:
                text = open(fpath, encoding="utf-8", errors="ignore").read()
                bazi_list = extract_from_file(text, fname)
                if not bazi_list:
                    continue
                
                found_files += 1
                for bazi in bazi_list:
                    if bazi in existing_bazi:
                        continue
                    entry = make_entry(bazi, fname, dirname)
                    if entry:
                        new_for_dir.append(entry)
                        existing_bazi.add(bazi)
            except:
                pass
    
    all_new.extend(new_for_dir)
    stats[dirname] = f"{total_files}文件/{found_files}含八字/{len(new_for_dir)}新增"
    print(f"  {dirname}: {stats[dirname]}")

# ===== 灌入 =====
if all_new:
    max_id = max((e.get("id", 0) for e in existing), default=0)
    for e in all_new:
        max_id += 1
        e["id"] = max_id
    
    existing.extend(all_new)
    json.dump(existing, open(INDEX_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"\n✅ 新增 {len(all_new)} 条，索引共 {len(existing)} 条")
else:
    print(f"\n⚠️ 无新增，索引共 {len(existing)} 条")

# 来源统计
from collections import Counter
src = Counter(e.get("source", "未知") for e in existing)
print(f"\n来源分布Top15:")
for s, c in src.most_common(15):
    print(f"  {s}: {c}")
