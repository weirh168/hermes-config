#!C:/Users/P15/.local/share/uv/tools/hermes-agent/bin/python3
"""
每日真实命例采集器 — 5方向×10批次=200例/天

用法:
  python batch_case_collect.py --direction 企业家 --count 20 --batch 1
  
方向: 企业家|文体明星|港澳台海外|特殊命格|普通百姓
"""
import sys, os, json, time, re, urllib.request, ssl, subprocess
from datetime import datetime

API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")
if not API_KEY:
    try:
        API_KEY = subprocess.check_output(
            "grep DEEPSEEK_API_KEY C:/Users/P15/AppData/Local/hermes/.env | cut -d= -f2- | tr -d ' '",
            shell=True, text=True
        ).strip()
    except:
        pass

LIB = os.path.join(os.path.dirname(__file__), "case_master_unified.json")
LOG_DIR = os.path.join(os.path.dirname(__file__), "..", "logs")
os.makedirs(LOG_DIR, exist_ok=True)

PROMPTS = {
    "企业家": {
        "sys": "你是精通企业史和命理的研究员。输出JSON数组，列出有确切出生日期的中国当代企业家/科技新贵的八字。每人需有公开可查的公历生日。",
        "user": "列出{count}位中国企业家/科技新贵的八字案例。字段：name(姓名)、birth(公历YYYY-MM-DD)、bazi(天干地支四柱如'甲子 丙寅 甲寅 甲子')、日主、company(公司)、career(职业)。必须有公开可靠来源，不确定的不列。避免与已有名人重复。"
    },
    "文体明星": {
        "sys": "你是文体名人数据库专家。输出JSON数组，列出有公开出生日期的当代文化/体育/娱乐明星的八字案例。",
        "user": "列出{count}位文体明星的八字案例。字段：name(姓名)、birth(公历YYYY-MM-DD)、bazi(天干地支四柱)、日主、field(领域如影视/音乐/体育/文学)。必须有公开来源。优先补充案例库中尚未收录的人物。"
    },
    "港澳台海外": {
        "sys": "你是港澳台及海外华人研究专家。输出JSON数组，列出港澳台及海外华人有公开出生日期的重要人物八字。",
        "user": "列出{count}位港澳台及海外华人的八字案例。字段：name(姓名)、birth(公历YYYY-MM-DD)、bazi(天干地支四柱)、日主、region(港澳台/东南亚/欧美)、occupation(职业)。必须有据可查。"
    },
    "特殊命格": {
        "sys": "你是命理古籍专家。输出JSON数组，从《三命通会》《滴天髓》《子平真诠》《穷通宝鉴》等古籍中提取特殊命格的真实历史命例。",
        "user": "列出{count}个特殊命格古籍命例。字段：bazi(天干地支四柱)、日主、pattern(格名如'从杀格/化气格/暗合格/专旺格')、source(具体古籍篇目)、region(朝代)、description(简析)。优先提取案例库中尚未收录的命例。"
    },
    "普通百姓": {
        "sys": "你是社会命理学研究者。输出JSON数组，列出有真实记载的普通百姓八字案例。来源包括《穷通宝鉴》民间案例、民国命理书收录的市井命例等。",
        "user": "列出{count}个普通百姓八字案例（非帝王将相、非名人明星）。字段：bazi(天干地支四柱)、日主、occupation(职业如农民/工匠/商贩/书生)、source(文献来源)、description(简析)。优先古籍中有记载的平民命例。"
    }
}

def call_api(direction, count):
    """一次API调用"""
    if direction not in PROMPTS:
        print(f"  ❌ 未知方向: {direction}")
        return []
    
    p = PROMPTS[direction]
    sys_prompt = p["sys"]
    user_prompt = p["user"].replace("{count}", str(count))
    
    payload = json.dumps({
        "model": "deepseek-v4-pro",
        "messages": [
            {"role": "system", "content": sys_prompt + " 只输出合法JSON数组，绝对不要多余文字。"},
            {"role": "user", "content": user_prompt}
        ],
        "max_tokens": 6000,
        "temperature": 0.3
    }).encode()
    
    req = urllib.request.Request(
        "https://api.deepseek.com/v1/chat/completions",
        data=payload,
        headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    )
    
    try:
        ssl_ctx = ssl.create_default_context()
        resp = urllib.request.urlopen(req, context=ssl_ctx, timeout=120)
        result = json.loads(resp.read())
        content = result["choices"][0]["message"]["content"]
        
        # 提取JSON
        m = re.search(r'```(?:json)?\s*\n(.*?)\n```', content, re.DOTALL)
        js = m.group(1) if m else content
        start, end = js.find('['), js.rfind(']')
        if start >= 0 and end > start:
            js = js[start:end+1]
        
        parsed = json.loads(js)
        # 过滤有效
        valid = []
        for c in parsed:
            bazi = c.get('bazi', '')
            if bazi and len(bazi.split()) == 4:
                has_q = any('？' in p or '?' in p for p in bazi.split())
                if not has_q:
                    # 补全日主
                    if not c.get('日主'):
                        c['日主'] = bazi[0]
                    valid.append(c)
        
        return valid
    except Exception as e:
        print(f"  ⚠️ {e}")
        return []

def merge_and_save(new_cases, direction, batch):
    """合并入库"""
    if not new_cases:
        print(f"  📭 无效案例，跳过")
        return 0
    
    existing = []
    if os.path.exists(LIB):
        with open(LIB) as f:
            existing = json.load(f)
            if isinstance(existing, dict):
                existing = list(existing.values())
    
    # 去重
    seen_bazi = set()
    for c in existing:
        b = c.get('bazi', '')
        if b:
            seen_bazi.add(b)
    
    added = 0
    for c in new_cases:
        bazi = c.get('bazi', '')
        if bazi not in seen_bazi:
            seen_bazi.add(bazi)
            item = {
                "bazi": bazi,
                "日主": c.get('日主', bazi[0] if bazi else ''),
                "评分": 50,
                "等级": "上品（真实人物）",
                "来源": f"每日采集_{direction}",
                "标签": direction,
                "name": c.get('name', ''),
                "birth": c.get('birth', ''),
            }
            if 'source' in c and c['source']:
                item['来源原文'] = c['source']
            if 'description' in c and c['description']:
                item['简析'] = c['description']
            if 'pattern' in c:
                item['命格'] = c['pattern']
            existing.append(item)
            added += 1
    
    with open(LIB, 'w', encoding='utf-8') as f:
        json.dump(existing, f, ensure_ascii=False, indent=2)
    
    return added

def main():
    import argparse
    parser = argparse.ArgumentParser(description="每日真实命例采集")
    parser.add_argument("--direction", required=True, choices=list(PROMPTS.keys()))
    parser.add_argument("--count", type=int, default=20)
    parser.add_argument("--batch", type=int, default=1)
    args = parser.parse_args()
    
    ts = datetime.now().strftime("%Y-%m-%d %H:%M")
    print(f"[{ts}] 方向={args.direction} 批次#{args.batch} count={args.count}")
    
    # 检查API key
    if not API_KEY:
        print("  ❌ API_KEY 未配置")
        sys.exit(1)
    
    # 调用API
    print(f"  📡 调用API获取 {args.direction} 案例...")
    new_cases = call_api(args.direction, args.count)
    print(f"  📥 获得 {len(new_cases)} 条有效案例")
    
    # 入库
    added = merge_and_save(new_cases, args.direction, args.batch)
    print(f"  💾 新增入库 {added} 条 (去重后)")
    
    # 写入日志
    log_file = os.path.join(LOG_DIR, f"case_batch_{datetime.now().strftime('%Y%m%d')}.log")
    with open(log_file, 'a') as f:
        f.write(f"[{ts}] {args.direction} batch#{args.batch}: {len(new_cases)}条获得, {added}条新增\n")
    
    print(f"  ✅ 完成")

if __name__ == "__main__":
    main()
