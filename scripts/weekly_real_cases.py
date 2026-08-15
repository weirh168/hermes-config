#!/usr/bin/env python3
"""每周真实历史命例采集 — 5个真实人物，质量锚点"""
import sys, os, json, time, re, urllib.request, ssl, subprocess

API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")
if not API_KEY:
    key = subprocess.check_output("grep DEEPSEEK_API_KEY C:/Users/P15/AppData/Local/hermes/.env | cut -d= -f2- | tr -d ' '", shell=True, text=True).strip()
    if key: API_KEY = key

LIB = os.path.join(os.path.dirname(__file__), "case_master_unified.json")

def call():
    """向DeepSeek Pro索要5个真实历史人物八字"""
    sys_prompt = """你是八字命理专家和历史研究者。请提供5位真实历史人物的八字信息。
每个人物必须附有可靠的出生日期来源（历史记载或权威文献）。
输出JSON数组，每个元素包含：
- name: 人物姓名
- birth: 公历出生日期（YYYY-MM-DD）
- birth_lunar: 农历出生日期（可选）
- hour: 出生时辰
- bazi: 八字（如'甲子 丙寅 甲寅 甲子'）
- source: 出生日期来源
- tag: 人物标签（如'帝王/文人/武将'）
- known_for: 主要成就"""

    payload = json.dumps({"model":"deepseek-v4-pro","messages":[
        {"role":"system","content":sys_prompt},
        {"role":"user","content":"请提供5位中国历史真实人物的八字，每个人物必须确保出生日期有可靠记载。优先选择：帝王将相、著名文人、近现代名人。给出确切八字。"}
    ],"max_tokens":4000,"temperature":0.2}).encode()
    
    req = urllib.request.Request("https://api.deepseek.com/v1/chat/completions", data=payload, headers={"Authorization":f"Bearer {API_KEY}","Content-Type":"application/json"})
    
    try:
        ssl_ctx = ssl.create_default_context()
        resp = urllib.request.urlopen(req, context=ssl_ctx, timeout=60)
        result = json.loads(resp.read())
        content = result["choices"][0]["message"]["content"]
        
        m = re.search(r'```(?:json)?\s*\n(.*?)\n```', content, re.DOTALL)
        js = m.group(1) if m else content
        start, end = js.find('['), js.rfind(']')
        if start >= 0 and end > start: js = js[start:end+1]
        
        parsed = json.loads(js)
        valid = [c for c in parsed if c.get('bazi') and len(c['bazi'].split())==4]
        return valid
    except Exception as e:
        print(f"  ⚠️ 真实命例采集失败: {e}")
        return []

def merge(cases):
    with open(LIB) as f: existing = json.load(f)
    if isinstance(existing, dict): existing = list(existing.values())
    seen = {(c.get('bazi',''), c.get('日主','')) for c in existing}
    added = 0
    for c in cases:
        k = (c.get('bazi',''), c.get('日主',''))
        if k not in seen:
            # 转为案例库格式
            entry = {
                "bazi": c.get('bazi',''),
                "日主": c.get('bazi','')[0] if c.get('bazi','') else '',
                "评分": 45 if '帝王' in str(c.get('tag','')) else 40,
                "等级": "上品（真实人物）",
                "来源": c.get('source','历史记载'),
                "标签": c.get('tag','历史人物'),
                "name": c.get('name',''),
                "从格": "非从格",
                "调候": "真实人物",
                "性别": "男",
                "用神": "待确认",
                "忌神": "待确认",
                "性格关键词": c.get('known_for',''),
                "事业特点": c.get('known_for',''),
                "感情特点": "真实人物"
            }
            existing.append(entry)
            seen.add(k)
            added += 1
    with open(LIB,'w') as f: json.dump(existing,f,ensure_ascii=False,indent=2)
    return added, len(existing)

print("📜 每周真实历史命例采集（5个锚点）")
sys.stdout.flush()
cases = call()
if cases:
    print(f"  API返回{len(cases)}条")
    for c in cases:
        print(f"  {c.get('name','?')} | {c.get('bazi','?')} | {c.get('source','?')[:30]}")
    a, t = merge(cases)
    print(f"  ✅ 新增{a}条, 库总计{t}条")
else:
    print("  ⚠️ 未获取到有效命例")
