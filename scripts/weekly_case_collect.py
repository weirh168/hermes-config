#!/usr/bin/env python3
"""每周案例采集 — 800例，每周一09:00跑"""
import sys, os, json, time, re, urllib.request, ssl, subprocess

API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")
if not API_KEY:
    key = subprocess.check_output("grep DEEPSEEK_API_KEY C:/Users/P15/AppData/Local/hermes/.env | cut -d= -f2- | tr -d ' '", shell=True, text=True).strip()
    if key: API_KEY = key

LIB = os.path.join(os.path.dirname(__file__), "case_master_unified.json")

def call(desc, count=10):
    sys_prompt = "你是八字命理案例生成器。输出JSON数组。每个案例字段：bazi(天干地支),日主(单字),评分(3.0-4.5),等级,标签,来源='深AI生成',从格,调候,性别,用神,忌神,性格关键词,事业特点,感情特点"
    payload = json.dumps({"model":"deepseek-v4-pro","messages":[{"role":"system","content":sys_prompt},{"role":"user","content":f"生成{count}个{desc}的八字案例，JSON数组。"}],"max_tokens":4000,"temperature":0.4}).encode()
    req = urllib.request.Request("https://api.deepseek.com/v1/chat/completions", data=payload, headers={"Authorization":f"Bearer {API_KEY}","Content-Type":"application/json"})
    try:
        ssl_ctx = ssl.create_default_context()
        resp = urllib.request.urlopen(req, context=ssl_ctx, timeout=60)
        result = json.loads(resp.read())
        content = result["choices"][0]["message"]["content"]
        start, end = content.find('['), content.rfind(']')
        if start >= 0 and end > start: content = content[start:end+1]
        parsed = json.loads(content)
        return [c for c in parsed if c.get('bazi') and len(c['bazi'].split())==4]
    except Exception as e:
        print(f"  ⚠️ {e}")
        return []

def merge(cases):
    with open(LIB) as f: existing = json.load(f)
    if isinstance(existing, dict): existing = list(existing.values())
    seen = {(c.get('bazi',''), c.get('日主','')) for c in existing}
    added = 0
    for c in cases:
        k = (c.get('bazi',''), c.get('日主',''))
        if k not in seen:
            existing.append(c); seen.add(k); added += 1
    with open(LIB,'w') as f: json.dump(existing,f,ensure_ascii=False,indent=2)
    return added, len(existing)

# 每周16组 × 5轮 × 10例 = 800例
TASKS = [
    ("甲木春生(寅卯月)", "甲木日主寅月卯月正格"),
    ("甲木夏生(巳午月)", "甲木日主巳月午月正格"),
    ("甲木秋生(申酉月)", "甲木日主申月酉月正格"),
    ("甲木冬生(亥子月)", "甲木日主亥月子月正格"),
    ("乙木四季", "乙木日主四季正格"),
    ("丙火四季", "丙火日主四季正格"),
    ("丁火四季", "丁火日主四季正格"),
    ("戊土四季", "戊土日主四季正格"),
    ("己土四季", "己土日主四季正格"),
    ("庚金四季", "庚金日主四季正格"),
    ("辛金四季", "辛金日主四季正格"),
    ("壬水四季", "壬水日主四季正格"),
    ("癸水四季", "癸水日主四季正格"),
    ("从格类1", "各类从格(从旺/从弱/从杀/从财)"),
    ("从格类2", "各类从格及化气格"),
    ("特殊格局", "专旺格/化气格/假从格等特殊格局"),
]

print("=" * 50)
print("  每周案例采集 — 800例")
print(f"  16组 × 5轮 × 10例")
print("=" * 50)

total_new = 0
for task_name, task_desc in TASKS:
    print(f"\n📡 {task_name}")
    for r in range(5):
        print(f"  轮{r+1}/5...", end=" ")
        sys.stdout.flush()
        cases = call(task_desc, 10)
        if cases:
            a, t = merge(cases)
            total_new += a
            print(f"+{a}条(库{t})")
        else:
            print("0条")
        time.sleep(2)

print(f"\n{'='*50}")
print(f"  采集完成: 新增{total_new}例")
print(f"{'='*50}")
