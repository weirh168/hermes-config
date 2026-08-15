#!/usr/bin/env python3
"""反推验证：用当前流程分析案例库已知结论，比对准确率"""
import re, json

path = "E:/课程/福运堂知识库/02_八字命理/BlindSchool/案例精读库.md"
with open(path, 'r') as f:
    lines = f.readlines()

# 找有明确结论的案例（**八字** + **结论**同时存在）
cases = []
i = 0
while i < len(lines):
    m = re.match(r'###\s+(\d+)\s+(.+)', lines[i])
    if m:
        num = int(m.group(1))
        name = m.group(2).strip()
        bazi = ""
        jielun = ""
        for j in range(i+1, min(i+30, len(lines))):
            bm = re.search(r'\*\*八字\*\*[：:]\s*(\S+\s+\S+\s+\S+\s+\S+)', lines[j])
            if bm:
                bazi = bm.group(1).strip().split("(")[0].split("（")[0].strip()
            # 找到"结论"附近的内容
            if "**结论**" in lines[j]:
                # 读取后续内容直到空行或下一个标题
                concat = ""
                for k in range(j, min(j+8, len(lines))):
                    l = lines[k].strip()
                    if l.startswith("**结论**"):
                        concat += l.replace("**结论**：","").replace("**结论**:","")
                    elif l and not l.startswith("**") and not l.startswith("---"):
                        concat += l
                    else:
                        break
                jielun = concat[:100].strip()
        
        parts = bazi.split()
        if len(parts) == 4 and jielun:
            cases.append({"id": num, "name": name, "bazi": " ".join(parts), "结论": jielun})
    i += 1

print(f"找到 {len(cases)} 个有八字+结论的案例")
print()

# 分析前10个
from engine import rate_mingju, find_similar

for c in cases[:10]:
    r = rate_mingju(c["bazi"])
    sim = find_similar(c["bazi"])
    sim_names = [s[1]["name"][:15] for s in sim]
    print(f"{c['id']:3d}. {c['name'][:22]:22s} | {c['bazi']:22s} | 分:{r['score']:.1f}({r['level']}) | 似:{sim_names}")
    print(f"   结论: {c['结论'][:60]}")
    print()
