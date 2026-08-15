#!/usr/bin/env python3
"""每日案例采集器 v2 — 每批10例×5轮=50，降低超时风险"""
import sys, os, json, time, re, urllib.request, ssl, subprocess

API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")
if not API_KEY:
    key = subprocess.check_output("grep DEEPSEEK_API_KEY C:/Users/P15/AppData/Local/hermes/.env | cut -d= -f2- | tr -d ' '", shell=True, text=True).strip()
    if key: API_KEY = key

LIB = os.path.join(os.path.dirname(__file__), "case_master_unified.json")

def call(desc, count=10):
    """一次API调用，生成count例"""
    sys_prompt = "你是八字命理案例生成器。输出JSON数组，不要多余文字。每个案例字段：bazi(天干地支格式如'甲子 丙寅 甲寅 甲子'),日主(单字如'甲'),评分(4.0-4.9),等级,标签,从格,调候,性别,用神,忌神"
    
    payload = json.dumps({
        "model": "deepseek-v4-pro",
        "messages": [
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": f"生成{count}个{desc}的八字案例，JSON数组。"}
        ],
        "max_tokens": 4000,
        "temperature": 0.4
    }).encode()
    
    req = urllib.request.Request(
        "https://api.deepseek.com/v1/chat/completions",
        data=payload,
        headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    )
    
    try:
        ssl_ctx = ssl.create_default_context()
        resp = urllib.request.urlopen(req, context=ssl_ctx, timeout=60)
        result = json.loads(resp.read())
        content = result["choices"][0]["message"]["content"]
        
        # 提取JSON
        start = content.find('[')
        end = content.rfind(']')
        if start >= 0 and end > start:
            content = content[start:end+1]
        
        parsed = json.loads(content)
        valid = [c for c in parsed if c.get('bazi') and len(c['bazi'].split())==4]
        return valid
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
    with open(LIB,'w') as f: json.dump(existing, f, ensure_ascii=False, indent=2)
    return added, len(existing)

# 每天4组，每组5轮×10例=50
TASKS = [
    ("甲木/乙木四季正格", "甲木和乙木日主，四季正格"),
    ("丙火/丁火四季正格", "丙火和丁火日主，四季正格"),
    ("戊土/己土/庚金格", "戊土己土庚金日主，四季正格"),
    ("辛金/壬水/癸水+从格", "辛金壬水癸水日主及各类从格"),
]

print("="*50)
print("  每日案例采集 v2 — 分批10例×5轮")
print("="*50)

total_new = 0
for task_name, task_desc in TASKS:
    print(f"\n📡 {task_name}")
    for round_n in range(5):
        print(f"  轮次{round_n+1}/5...", end=" ")
        sys.stdout.flush()
        cases = call(task_desc, 10)
        if cases:
            a, t = merge(cases)
            total_new += a
            print(f"+{a}条(库{t})")
        else:
            print(f"0条")
        time.sleep(2)

print(f"\n{'='*50}")
print(f"  采集完成: 新增{total_new}例")
print(f"{'='*50}")
