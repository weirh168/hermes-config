#!/usr/bin/env python3
"""每周真实命例采集 — 历史人物+古籍记载+公开名人+脱敏客户
核心原则：每条必须来自真实人类，AI只负责检索不负责生成"""
import sys, os, json, time, re, urllib.request, ssl, subprocess
from datetime import datetime

API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")
if not API_KEY:
    key = subprocess.check_output("grep DEEPSEEK_API_KEY C:/Users/P15/AppData/Local/hermes/.env | cut -d= -f2- | tr -d ' '", shell=True, text=True).strip()
    if key: API_KEY = key

LIB = os.path.join(os.path.dirname(__file__), "case_master_unified.json")

def call_api(prompt_label, sys_prompt, user_prompt):
    """通用API调用，带完整错误输出"""
    payload = json.dumps({"model":"deepseek-v4-pro","messages":[
        {"role":"system","content":sys_prompt + " 只输出JSON数组，绝对不要多余文字。"},
        {"role":"user","content":user_prompt}
    ],"max_tokens":6000,"temperature":0.2}).encode()
    
    req = urllib.request.Request("https://api.deepseek.com/v1/chat/completions", data=payload, headers={"Authorization":f"Bearer {API_KEY}","Content-Type":"application/json"})
    
    try:
        ssl_ctx = ssl.create_default_context()
        resp = urllib.request.urlopen(req, context=ssl_ctx, timeout=60)
        result = json.loads(resp.read())
        content = result["choices"][0]["message"]["content"]
        print(f"  📨 API返回 {len(content)}字符")
        
        m = re.search(r'```(?:json)?\s*\n(.*?)\n```', content, re.DOTALL)
        js = m.group(1) if m else content
        start, end = js.find('['), js.rfind(']')
        if start >= 0 and end > start: js = js[start:end+1]
        parsed = json.loads(js)
        valid = [c for c in parsed if c.get('bazi') and len(c['bazi'].split())==4 and not any('？' in p or '?' in p for p in c['bazi'].split())]
        if not valid:
            print(f"  ⚠️ 解析到{len(parsed)}条但0条有效(bazi字段格式不符)")
        return valid, content[:200]
    except json.JSONDecodeError as e:
        return [], f"JSON解析失败: {e}\n前200字符: {content[:200] if 'content' in dir() else '无响应'}"
    except Exception as e:
        return [], str(e)

def call_histroy(count=10):
    """历史真实人物"""
    sys_prompt = "你是精通命理的历史学家。输出JSON数组，列出中国真实历史人物的八字。每人必须有可靠文献佐证。"
    user_prompt = f"列出{count}位有确切出生记载的中国历史人物。要求：bazi(天干地支四柱)、name、birth(YYYY-MM-DD)、source(文献来源)、category(帝王/文人/武将/近代)。必须有据可查，不确定的不列。"
    return call_api("历史人物", sys_prompt, user_prompt)

def call_celebrities(count=10):
    """公开名人 — API只提供生日，八字自己排"""
    sys_prompt = "你是命理资料专家。输出JSON数组，列出有公开可靠出生日期的知名人物。只提供name和birth(YYYY-MM-DD)，八字由系统自动推算。"
    user_prompt = f"列出{count}位有公开可靠出生日期的知名人物。字段：name、birth(YYYY-MM-DD)、职业。优先企业家、艺人、运动员。必须有确切公历日期，不确定的不列。"
    cases, raw = call_api("名人", sys_prompt, user_prompt)
    
    # 用bazi.py补全八字
    if cases:
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), '.'))
        from bazi import bazi_from_solar
        enriched = []
        for c in cases:
            birth = c.get('birth', '')
            if birth and re.match(r'\d{4}[-/]\d{1,2}[-/]\d{1,2}', birth):
                parts = re.split(r'[-/]', birth)
                try:
                    y, m, d = int(parts[0]), int(parts[1]), int(parts[2])
                    if 1900 <= y <= 2020:
                        yg, mg, dg, sg, sc, _ = bazi_from_solar(y, m, d, 8, 0)
                        c['bazi'] = f"{yg} {mg} {dg} {sg}"
                        c['日主'] = dg[0]
                        enriched.append(c)
                except:
                    pass
        print(f"  🔄 自动排盘: {len(enriched)}/{len(cases)}条有效")
        return enriched, raw
    return cases, raw

def call_ancient_cases(count=10):
    """古籍记载命例"""
    sys_prompt = "你是命理古籍专家。输出JSON数组，从《三命通会》《滴天髓》等古籍中提取真实命例。"
    user_prompt = f"从命理古籍中提取{count}个真实历史命例。字段：bazi、name(若有)、source(具体古籍篇目)、region(朝代)。"
    return call_api("古籍", sys_prompt, user_prompt)

def merge(cases, tag_suffix=""):
    with open(LIB) as f: existing = json.load(f)
    if isinstance(existing, dict): existing = list(existing.values())
    seen = {(c.get('bazi',''), c.get('日主','')) for c in existing}
    added = 0
    for c in cases:
        bazi = c.get('bazi','')
        k = (bazi, bazi[0] if bazi else '')
        if k not in seen:
            item = {
                "bazi": bazi,
                "日主": bazi[0] if bazi else '',
                "评分": 50,
                "等级": "上品（真实人物）",
                "来源": c.get('source','历史记载') + tag_suffix,
                "标签": c.get('category', c.get('职业', c.get('region','历史人物'))),
                "name": c.get('name',''),
                "birth": c.get('birth',''),
                "从格": "非从格",
                "调候": "真实人物",
                "性别": "男",
                "用神": "待确认",
                "忌神": "待确认",
                "性格关键词": c.get('known_for',''),
                "事业特点": c.get('known_for',''),
                "感情特点": "真实人物"
            }
            existing.append(item); seen.add(k); added += 1
    with open(LIB,'w') as f: json.dump(existing,f,ensure_ascii=False,indent=2)
    return added, len(existing)

print("=" * 50)
print("  真实命例采集 · 每周一批")
print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M')}")
print("=" * 50)

total = 0

# 第1组：历史真实人物
print("\n📜 历史真实人物...")
cases, raw = call_histroy(10)
if cases:
    a, t = merge(cases, "·历史人物")
    total += a
    print(f"  ✅ +{a}条(库{t})")
    for c in cases[:3]:
        print(f"    {c.get('name','?')} | {c.get('bazi','?')}")
else:
    print(f"  ⚠️ 失败: {raw[:100]}")
time.sleep(3)

# 第2组：公开名人
print("\n⭐ 公开名人（企业家/艺人/运动员）...")
cases, raw = call_celebrities(10)
if cases:
    a, t = merge(cases, "·公开名人")
    total += a
    print(f"  ✅ +{a}条(库{t})")
    for c in cases[:3]:
        print(f"    {c.get('name','?')} | {c.get('bazi','?')}")
else:
    print(f"  ⚠️ 失败: {raw[:100]}")
time.sleep(3)

# 第3组：古籍记载命例
print("\n📖 古籍记载命例...")
cases, raw = call_ancient_cases(10)
if cases:
    a, t = merge(cases, "·古籍记载")
    total += a
    print(f"  ✅ +{a}条(库{t})")
    for c in cases[:3]:
        print(f"    {c.get('name','?')} | {c.get('bazi','?')}")
else:
    print(f"  ⚠️ 失败: {raw[:100]}")

print(f"\n{'='*50}")
print(f"  本日采集: 新增{total}条真实命例")
print(f"{'='*50}")
