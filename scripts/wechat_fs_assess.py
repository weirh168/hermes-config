#!/usr/bin/env python3
"""
微信风水评估智能体 — 支持多角度/多轮对话/朝向输入
"""

import sys, os, json, base64, re, urllib.request as ur
from datetime import datetime

# ============ 配置 ============
VISION_KEY = "sk-ws-H.REHYMEE.lS6h.MEYCIQCyz-YkIxMAcmZKehxKziYOT2WSW2rMtMkkeA0br3_BIgIhAIYjGeGGmNAPAiPOcsR4FgsvpgJ2NNx93_Cj4z3o7CRh"
VISION_API = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
VISION_MODEL = "qwen-vl-plus"

DEEPSEEK_KEY = "sk-7ce75c2a9b88466da92499905dad6848"
DEEPSEEK_API = "https://api.deepseek.com/v1/chat/completions"

KB_DIR = "E:/课程/国学风水知识库"
CONV_DIR = "/tmp/fs_assess_conversations"

# ============ 精读索引 ============
INDEX_FILES = {
    "形气_300分":      "C:/Users/P15/形气风水精读索引.md",
    "许联斌_速查":     "C:/Users/P15/许联斌体系精华速查手册.md",
    "朝阳_八卦":       "C:/Users/P15/朝阳风水精读索引.md",
    "金镖门_理气":     "C:/Users/P15/金镖门风水精读索引.md",
    "林来锦_口诀":     "C:/Users/P15/林来锦_形峦风水断事口诀_精读索引.md",
    "三僚_星斗":       "C:/Users/P15/三僚风水三十二口解读_精读索引.md",
    "易中龙_形法":     "C:/Users/P15/易中龙_形峦风水学面授讲义_精读索引.md",
}

TYPE_INDEX_MAP = {
    "客厅":   ["形气_300分", "朝阳_八卦", "许联斌_速查"],
    "卧室":   ["形气_300分", "朝阳_八卦"],
    "厨房":   ["形气_300分", "朝阳_八卦"],
    "大门":   ["形气_300分", "许联斌_速查"],
    "阳台":   ["形气_300分"],
    "办公室": ["金镖门_理气", "朝阳_八卦", "许联斌_速查"],
    "店铺":   ["金镖门_理气", "形气_300分"],
    "公司":   ["金镖门_理气", "朝阳_八卦"],
    "阴宅":   ["林来锦_口诀", "三僚_星斗", "许联斌_速查"],
    "选房":   ["形气_300分", "朝阳_八卦"],
    "其他":   ["形气_300分", "许联斌_速查", "林来锦_口诀"],
}

# ============ 对话状态管理 ============
def get_conv(user_id):
    """读取用户对话状态"""
    os.makedirs(CONV_DIR, exist_ok=True)
    path = os.path.join(CONV_DIR, f"{user_id}.json")
    if os.path.exists(path):
        with open(path, 'r') as f:
            return json.load(f)
    return {"photos": [], "direction": "", "room": "客厅", "report": "", "step": 0, "history": []}

def save_conv(user_id, state):
    path = os.path.join(CONV_DIR, f"{user_id}.json")
    with open(path, 'w') as f:
        json.dump(state, f, ensure_ascii=False, indent=2)

def clear_conv(user_id):
    path = os.path.join(CONV_DIR, f"{user_id}.json")
    if os.path.exists(path):
        os.remove(path)


# ============ 索引检索 ============
_index_cache = {}
def get_index(name):
    if name not in _index_cache:
        path = INDEX_FILES.get(name)
        if path and os.path.exists(path):
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                _index_cache[name] = f.read()
        else:
            _index_cache[name] = ""
    return _index_cache[name]

def search_index(keywords, room_type="客厅", top_k=5):
    target_indices = TYPE_INDEX_MAP.get(room_type, TYPE_INDEX_MAP["其他"])
    results = []
    keywords_lower = [k.lower() for k in keywords if k]
    
    for idx_name in target_indices:
        content = get_index(idx_name)
        if not content: continue
        score = sum(1 for kw in keywords_lower if kw in content.lower())
        if score > 0:
            excerpt = extract_relevant(content, keywords_lower, 500)
            results.append((score * 2, idx_name, excerpt[:400]))
    
    for idx_name in INDEX_FILES:
        if idx_name in target_indices: continue
        content = get_index(idx_name)
        if not content: continue
        score = sum(1 for kw in keywords_lower if kw in content.lower())
        if score > 0:
            excerpt = extract_relevant(content, keywords_lower, 300)
            results.append((score, idx_name, excerpt[:300]))
    
    results.sort(key=lambda x: -x[0])
    return results[:top_k]

def extract_relevant(content, keywords, max_len=500):
    lines = content.split('\n')
    hits = []
    for i, line in enumerate(lines):
        if any(kw in line.lower() for kw in keywords):
            start = max(0, i-2)
            end = min(len(lines), i+3)
            hits.append('\n'.join(lines[start:end]))
    if hits:
        return '\n---\n'.join(hits[:3])[:max_len]
    return content[:max_len]

def search_kb_fallback(keywords, top_k=3):
    results = []
    keywords_lower = [k.lower() for k in keywords if k]
    for root, dirs, files in os.walk(KB_DIR):
        for f in files:
            if not f.endswith((".md", ".txt")): continue
            try:
                with open(os.path.join(root, f), "r", encoding="utf-8", errors="ignore") as fp:
                    content = fp.read()
                score = sum(1 for kw in keywords_lower if kw in content.lower())
                if score > 0:
                    results.append((score, f, content[:300]))
            except: pass
    results.sort(key=lambda x: -x[0])
    return results[:top_k]


# ============ 视觉识别 ============
def vision_analyze(img_path, room_type="客厅"):
    with open(img_path, "rb") as f:
        img_b64 = base64.b64encode(f.read()).decode()
    
    prompt = f"""你是一位专业形家风水师，分析这张{room_type}照片。

请仔细识别以下风水要素，严格按JSON格式返回：
{{{{
  "空间类型": "{room_type}",
  "整体评分": "优/良/中/差",
  "方正度": "优/良/中/差",
  "明堂": "优/良/中/差",
  "采光": "优/良/中/差",
  "门的位置": "描述门在哪个方位，门正对什么",
  "穿堂格局": "是/否",
  "横梁压顶": "有/无",
  "沙发/床靠山": "有靠山/无靠山",
  "灶台与水槽": "相冲/不相冲/无厨房",
  "左青龙": "优/良/中/差",
  "右白虎": "优/良/中/差",
  "前朱雀": "优/良/中/差",
  "后玄武": "优/良/中/差",
  "识别到的物品": ["列出主要物品"],
  "煞气问题": ["问题1", "问题2"],
  "财位分析": "描述",
  "改善建议": ["建议1", "建议2", "建议3"],
  "整体评语": "一句话总结"
}}}}
注意：JSON中不要有注释，不要有中文逗号。"""
    
    req = ur.Request(
        VISION_API,
        data=json.dumps({
            "model": VISION_MODEL,
            "messages": [{"role": "user", "content": [
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"}},
                {"type": "text", "text": prompt}
            ]}],
            "max_tokens": 3000,
            "temperature": 0.3
        }).encode(),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {VISION_KEY}"},
        method="POST"
    )
    
    with ur.urlopen(req, timeout=60) as resp:
        result = json.loads(resp.read())
    content = result["choices"][0]["message"]["content"]
    
    json_match = re.search(r'\{.*\}', content, re.DOTALL)
    if json_match:
        try:
            return json.loads(json_match.group())
        except:
            pass
    return {"raw": content, "空间类型": room_type, "整体评分": "中",
            "煞气问题": [], "改善建议": []}


# ============ 知识库检索 ============
def kb_retrieve(vision_result):
    room_type = vision_result.get("空间类型", "客厅")
    keywords = [room_type]
    keywords += vision_result.get("识别到的物品", [])
    keywords += [s[:6] for s in vision_result.get("煞气问题", [])]
    for key in ["穿堂格局", "横梁压顶", "沙发/床靠山", "灶台与水槽"]:
        val = vision_result.get(key, "")
        if val and val not in ("无", "无厨房", ""):
            keywords.append(val[:8])
    keywords = [k for k in keywords if k]
    if not keywords:
        keywords = ["风水", room_type]
    
    index_results = search_index(keywords, room_type, top_k=3)
    if not index_results:
        return search_kb_fallback(keywords, top_k=2)
    return index_results


# ============ DeepSeek分析 ============
def deepseek_analyze(vision_result, kb_hits, direction="", mode="full"):
    kb_context = ""
    for hit in kb_hits:
        if len(hit) == 3:
            score, name, excerpt = hit
            kb_context += f"\n【{name}体系参考】\n{excerpt}\n"
        elif len(hit) == 4:
            score, title, excerpt, path = hit
            kb_context += f"\n【参考】{title}\n{excerpt[:200]}\n"
    
    elements = []
    for key in ["穿堂格局", "横梁压顶", "沙发/床靠山", "灶台与水槽",
                 "左青龙", "右白虎", "前朱雀", "后玄武", "财位分析"]:
        val = vision_result.get(key, "")
        if val:
            elements.append(f"- {key}: {val}")
    elements_str = "\n".join(elements)
    
    if mode == "detail":
        prompt = f"""你是一位专业形家风水师。用户看了初步报告后想了解更详细的化解方案。

【视觉分析结果】
{json.dumps(vision_result, ensure_ascii=False, indent=2)}

【知识库参考】
{kb_context}

请详细展开每项风水问题的化解方案，包括：
1. 每项问题的风水原理（为什么这是问题）
2. 至少3种化解方法（从简单到复杂）
3. 具体物品推荐（如：挂什么材质/颜色/大小的葫芦）
4. 如果不处理会有什么影响

要求：具体、可操作、有依据。"""
    
    elif mode == "cure":
        prompt = f"""你是一位专业形家风水师。用户想专门了解化解方法。

【视觉分析结果】
{json.dumps(vision_result, ensure_ascii=False, indent=2)}

请只输出化解方案部分：
1. 最紧急的3个问题及对应的化解方法
2. 每项方法的具体操作步骤
3. 需要的物品清单（去哪里买、什么规格）
4. 预期多久见效

要求：精简实用，不废话。"""
    
    else:  # full
        prompt = f"""你是一位专业形家风水师，根据以下信息出具评估报告。

【视觉分析结果】
{json.dumps(vision_result, ensure_ascii=False, indent=2)}

【风水要素细项】
{elements_str}

【知识库参考】
{kb_context}

【拍摄朝向】
{direction if direction else "未指定（建议补充朝向提高精度）"}

请输出：
1. **整体评分及理由**
2. **存在的风水问题** — 逐条列出，含形理依据
3. **每项问题的化解建议**
4. **优先处理的TOP 3**
5. **总结**

要求：口语化、有依据、可操作。引用知识库时注明来源体系。"""
    
    req = ur.Request(
        DEEPSEEK_API,
        data=json.dumps({
            "model": "deepseek-v4-flash",
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 3000,
            "temperature": 0.7
        }).encode(),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {DEEPSEEK_KEY}"},
        method="POST"
    )
    
    with ur.urlopen(req, timeout=120) as resp:
        result = json.loads(resp.read())
    return result["choices"][0]["message"]["content"]


# ============ 回复格式化 ============
def format_wechat_reply(report, vision_result, direction="", photo_count=1):
    score = vision_result.get("整体评分", "中")
    emoji_map = {"优": "🌟", "良": "✅", "中": "⚠️", "差": "❌"}
    emoji = emoji_map.get(score, "📊")
    
    issues = vision_result.get("煞气问题", [])
    suggestions = vision_result.get("改善建议", [])
    
    elements = []
    for key, label in [("穿堂格局", "穿堂"), ("横梁压顶", "横梁"),
                        ("沙发/床靠山", "靠山"), ("灶台与水槽", "水火"),
                        ("左青龙", "左龙"), ("右白虎", "右虎")]:
        val = vision_result.get(key, "")
        if val and val not in ("无", "无厨房", ""):
            elements.append(f"  {label}: {val[:20]}")
    
    lines = [
        f"🏠 风水评估报告",
        f"{'='*30}",
        f"整体评分: {emoji} {score}",
        f"空间类型: {vision_result.get('空间类型', '未识别')}",
        f"方正度: {vision_result.get('方正度', '—')}",
        f"明堂: {vision_result.get('明堂', '—')}",
        f"采光: {vision_result.get('采光', '—')}",
    ]
    
    if direction:
        lines.append(f"朝向: {direction}")
    
    if elements:
        lines.append(f"\n📐 风水要素:")
        lines.extend(elements)
    
    if issues:
        lines.append(f"\n⚠️ 发现的问题:")
        for i, iss in enumerate(issues, 1):
            lines.append(f"  {i}. {iss}")
    
    if suggestions:
        lines.append(f"\n🔧 改善建议:")
        for i, sug in enumerate(suggestions, 1):
            lines.append(f"  {i}. {sug}")
    
    report_short = report[:600] if len(report) > 600 else report
    lines.append(f"\n📝 详细分析:\n{report_short}")
    
    # 多轮引导
    lines.append(f"\n{'='*30}")
    if photo_count < 3:
        lines.append(f"📸 已拍{photo_count}张，建议拍满3个角度：")
        lines.append(f"  ① 门口往里拍（看全局）")
        lines.append(f"  ② 阳台往内拍（看明堂）")
        lines.append(f"  ③ 天花板（看横梁）")
        lines.append(f"  👉 再发照片继续补充")
    else:
        lines.append(f"✅ 3个角度已拍全，可以进行综合评估")
    
    lines.append(f"\n💡 多轮指令:")
    lines.append(f"  「详细」→ 展开化解方案")
    lines.append(f"  「化解」→ 具体操作步骤+物品清单")
    lines.append(f"  「朝向 坐北朝南」→ 补充方向")
    lines.append(f"  「重来」→ 重新开始")
    
    return "\n".join(lines)


# ============ 自动识别室内/室外 + 知识问答 ============

def auto_classify_photo(img_path):
    """自动判断照片是室内还是室外"""
    with open(img_path, "rb") as f:
        img_b64 = base64.b64encode(f.read()).decode()
    prompt = """分析这张照片是室内还是室外，返回JSON：
{"类型":"室内/室外","空间":"具体空间名称如客厅/厨房/阳台/马路/山头","置信度":"高/中/低"}"""
    req = ur.Request(VISION_API,
        data=json.dumps({"model":"qwen-vl-plus","messages":[{"role":"user","content":[
            {"type":"image_url","image_url":{"url":f"data:image/jpeg;base64,{img_b64}"}},
            {"type":"text","text":prompt}]}],"max_tokens":500,"temperature":0.1}).encode(),
        headers={"Content-Type":"application/json","Authorization":f"Bearer {VISION_KEY}"},
        method="POST")
    with ur.urlopen(req, timeout=30) as resp:
        content = json.loads(resp.read())["choices"][0]["message"]["content"]
    jm = re.search(r'\{.*\}', content, re.DOTALL)
    return json.loads(jm.group()) if jm else {"类型":"室内","空间":"未知","置信度":"低"}


def search_knowledge(query, top_k=3):
    """知识问答：从精读索引检索答案"""
    keywords = re.findall(r'[\u4e00-\u9fff]+', query)  # 提取中文关键词
    if not keywords:
        keywords = [query[:10]]
    
    # 检索7大精读索引
    results = []
    for name, path in INDEX_FILES.items():
        content = get_index(name)
        if not content:
            continue
        score = sum(1 for kw in keywords if kw in content)
        if score > 0:
            excerpt = extract_relevant(content, [k for k in keywords if k], 600)
            results.append((score, name, excerpt[:500]))
    
    results.sort(key=lambda x: -x[0])
    return results[:top_k]


def answer_question(query):
    """回答风水问题"""
    kb = search_knowledge(query)
    kb_context = ""
    for score, name, excerpt in kb:
        kb_context += f"\n【{name}】\n{excerpt}\n"
    
    prompt = f"""你是一位专业风水师，给普通老百姓讲风水。用户问了一个问题。

【问题】
{query}

【知识库参考】
{kb_context}

回答要求（非常重要）：
1. **先回答核心** — 直接回答用户的问题，不绕弯子
2. **专业术语必打比方** —
   - 「青龙白虎」→ 像人的左手右手，左边高右边低才稳
   - 「穿堂煞」→ 像冬天开窗，风穿堂而过，暖气和钱一起跑了
   - 「明堂」→ 像家门口的空地，宽敞才能停下好运
   - 「水口」→ 像钱包的拉链，拉紧了钱不漏
   - 「形气」→ 像人的精气神，看着精神就是好风水
   - 「四象」→ 像盖房子四根柱子，缺一根都不稳
   - 其他术语也照此用生活场景打比方
3. **通俗易懂** — 像跟邻居聊天，不用文言文，不用学术腔
4. **有画面感** — 让人一听就能想象出来
5. **有依据** — 知识库有相关内容就引用来源体系

注意：打完比方后可以简单带一句专业说法，但比方是重点。"""

    req = ur.Request(DEEPSEEK_API,
        data=json.dumps({"model":"deepseek-v4-flash","messages":[{"role":"user","content":prompt}],
            "max_tokens":2000,"temperature":0.8}).encode(),
        headers={"Content-Type":"application/json","Authorization":f"Bearer {DEEPSEEK_KEY}"},
        method="POST")
    with ur.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read())["choices"][0]["message"]["content"]
def main():
    """主入口：处理图片或文本命令"""
    args = sys.argv[1:]
    img_path = ""
    room_type = "客厅"
    direction = ""
    command = ""  # 多轮命令：detail/cure/rephoto
    user_id = "default"
    
    for i, arg in enumerate(args, 1):
        if arg.startswith("http") or any(arg.endswith(ext) for ext in (".jpg", ".png", ".jpeg", ".gif", ".webp")):
            img_path = arg
        elif arg == "--room" and i < len(args):
            room_type = args[i]
        elif arg == "--dir" and i < len(args):
            direction = args[i]
        elif arg == "--user" and i < len(args):
            user_id = args[i]
        elif arg == "--cmd" and i < len(args):
            command = args[i]
    
    # ===== 读取对话状态 =====
    conv = get_conv(user_id)
    
    # ===== 处理多轮命令 =====
    if command == "朝向" and direction:
        conv["direction"] = direction
        save_conv(user_id, conv)
        if conv.get("report"):
            print(f"✅ 朝向已设为 {direction}")
            print(f"\n💡 回复「详细」查看完整分析")
            print(f"💡 回复「化解」查看化解方案")
        else:
            print(f"✅ 朝向已记录: {direction}")
            print(f"请发送照片开始评估 📸")
        return
    
    if command == "详细":
        if conv.get("report") and conv.get("last_vision"):
            print("🔍 正在展开详细分析...")
            kb = kb_retrieve(conv["last_vision"])
            report = deepseek_analyze(conv["last_vision"], kb, conv.get("direction",""), mode="detail")
            print(report)
            print(f"\n💡 回复「化解」看具体操作")
            print(f"💡 回复「重来」重新开始")
        else:
            print("请先发送照片进行评估 📸")
        return
    
    if command == "化解":
        if conv.get("report") and conv.get("last_vision"):
            print("🔧 正在生成化解方案...")
            kb = kb_retrieve(conv["last_vision"])
            report = deepseek_analyze(conv["last_vision"], kb, conv.get("direction",""), mode="cure")
            print(report)
            print(f"\n💡 回复「详细」看完整分析")
            print(f"💡 回复「重来」重新开始")
        else:
            print("请先发送照片进行评估 📸")
        return
    
    if command == "重来":
        clear_conv(user_id)
        print("🔄 已重置，请发送照片重新开始 📸")
        return
    
    # ===== 室外分析模式 =====
    if command == "室外":
        conv["mode"] = "outdoor"
        save_conv(user_id, conv)
        print("🏞️ 室外风水分析模式")
        print(f"{'='*30}")
        print("请拍5张照片：")
        print(f"\n📸 前后左右四张：")
        print("  「前」→ 站在房子往前拍（看明堂/朱雀）")
        print("  「后」→ 站在房子往后拍（看靠山/玄武）")
        print("  「左」→ 站在房子往左拍（看青龙）")
        print("  「右」→ 站在房子往右拍（看白虎）")
        print(f"\n🛰️ 俯视图（重要）：")
        print("  发手机地图/卫星截图（看整体格局）")
        print(f"\n🧭 补充朝向（提高精度）：")
        print("  「朝向 坐北朝南」或发指南针截图")
        print(f"\n拍完后发「分析」出报告")
        return

    if command == "室内":
        conv["mode"] = "indoor"
        save_conv(user_id, conv)
        print("🏠 室内风水分析模式")
        print(f"{'='*30}")
        print("按功能区拍照，每个区拍2张对角：")
        print("  「客厅」→ 拍客厅2张")
        print("  「厨房」→ 拍厨房2张")
        print("  「卧室」→ 拍卧室2张")
        print("  「卫生间」→ 拍卫生间2张")
        print("  「阳台」→ 拍阳台2张（定朝向）")
        print("  「入户门」→ 拍门口1张")
        print(f"\n📝 拍完后描述布局：")
        print("  布局 进门是客厅，左边厨房，右边卧室")
        print(f"\n🧭 补充朝向（提高精度）：")
        print("  「朝向 坐北朝南」或发指南针截图")
        print(f"\n拍完后发「分析」出报告")
        return

    # ===== 触发分析（按当前模式走） =====
    if command == "分析":
        mode = conv.get("mode", "indoor")
        
        if mode == "outdoor":
            # 室外分析
            photos = conv.get("photos", [])
            directions = conv.get("directions", {})
            
            if len(photos) < 3:
                print("📸 请先拍照：前、后、左、右 四张 + 俯视图")
                print(f"  当前已拍: {len(photos)}张")
                print(f"  已拍方向: {', '.join(directions.keys()) if directions else '无'}")
                return
            
            print("🏞️ 正在分析室外风水...")
            # 用千问分析每张
            outdoor_data = []
            for dir_name in ["前","后","左","右","俯视"]:
                if dir_name in directions:
                    dp = directions[dir_name]
                    with open(dp, "rb") as f:
                        img_b64 = base64.b64encode(f.read()).decode()
                    p = f"""分析这张{dir_name}方向照片的风水，返回JSON：
{{"方向":"{dir_name}","看到什么":"描述地形/建筑/道路","吉凶":"吉/凶/中","形煞":["列表"],"说明":"一句话"}}"""
                    req = ur.Request(VISION_API,
                        data=json.dumps({"model":"qwen-vl-plus","messages":[{"role":"user","content":[
                            {"type":"image_url","image_url":{"url":f"data:image/jpeg;base64,{img_b64}"}},
                            {"type":"text","text":p}]}],"max_tokens":1000,"temperature":0.3}).encode(),
                        headers={"Content-Type":"application/json","Authorization":f"Bearer {VISION_KEY}"},
                        method="POST")
                    with ur.urlopen(req, timeout=60) as resp:
                        content = json.loads(resp.read())["choices"][0]["message"]["content"]
                    jm = re.search(r'\{.*\}', content, re.DOTALL)
                    if jm:
                        outdoor_data.append(json.loads(jm.group()))
            
            direction = conv.get("direction", "")
            data_json = json.dumps(outdoor_data, ensure_ascii=False, indent=2)
            
            prompt = f"""你是一位专业风水师。以下是用户室外风水照片分析。

【前后左右俯视分析】
{data_json}

【朝向】
{direction if direction else "未提供"}

请以许联斌体系为主做完整室外风水分析：

1️⃣ **四象格局**
- 前朱雀（明堂）：开阔/闭塞/有煞？
- 后玄武（靠山）：有靠/无靠/形如何？
- 左青龙：高矮/吉凶？
- 右白虎：高低/吉凶？

2️⃣ **形气分析**
- 乘生气（气是否聚集）
- 形气300分评分

3️⃣ **存在的问题**（逐条列出）

4️⃣ **化解建议**

5️⃣ **一句总结**

要求：专业、具体、可操作。"""
            
            print("   🤖 室外风水分析中...")
            req = ur.Request(DEEPSEEK_API,
                data=json.dumps({"model":"deepseek-v4-flash","messages":[{"role":"user","content":prompt}],
                    "max_tokens":3000,"temperature":0.7}).encode(),
                headers={"Content-Type":"application/json","Authorization":f"Bearer {DEEPSEEK_KEY}"},
                method="POST")
            with ur.urlopen(req, timeout=180) as resp:
                report = json.loads(resp.read())["choices"][0]["message"]["content"]
            
            print(report)
            print(f"\n💡 回复「详细」展开化解方案")
            return
        
        # 室内分析
        elif mode == "indoor":
            user_layout = conv.get("user_layout", "")
            if not user_layout:
                print("📝 请先描述布局：")
                print("  布局 进门是客厅，左边厨房，右边卧室")
                return
            
            photos = conv.get("photos", [])
            zones = conv.get("zones", {})
            
            if len(photos) < 2:
                print("📸 请先拍照，每个功能区拍2张对角：")
                print("  「客厅」→ 拍客厅2张")
                print("  「厨房」→ 拍厨房2张")
                print("  「卧室」→ 拍卧室2张")
                print("  「卫生间」→ 拍卫生间2张")
                print("  「阳台」→ 拍阳台2张")
                print("  「入户门」→ 拍门口1张")
                print(f"\n当前已拍: {len(photos)}张, 区域: {', '.join(zones.keys()) if zones else '无'}")
                return
            
            # 有照片也有布局描述 → 做全面分析
            print(f"🏗️ 正在合成布局——{user_layout}...")
            print(f"📷 已拍摄{len(photos)}张，覆盖{len(zones)}个功能区")
            
            # 用千问VL分析每个功能区的照片
            zone_analyses = []
            for zone_name, zone_photos in zones.items():
                print(f"  分析 {zone_name}...")
            zone_views = []
            for zp in zone_photos[:2]:  # 每个区最多2张
                with open(zp, "rb") as f:
                    img_b64 = base64.b64encode(f.read()).decode()
                
                p = f"""分析这张{zone_name}照片，返回JSON：
{{"空间":"{zone_name}","整体评分":"优/良/中/差",
"门位置":"描述门","窗位置":"描述窗",
"横梁":"有/无","主要物品":["列表"],
"煞气问题":["列表"],"改善建议":["建议"],
"评分理由":"一句话"}}"""
                req = ur.Request(VISION_API,
                    data=json.dumps({"model":"qwen-vl-plus","messages":[{"role":"user","content":[
                        {"type":"image_url","image_url":{"url":f"data:image/jpeg;base64,{img_b64}"}},
                        {"type":"text","text":p}]}],"max_tokens":2000,"temperature":0.3}).encode(),
                    headers={"Content-Type":"application/json","Authorization":f"Bearer {VISION_KEY}"},
                    method="POST")
                with ur.urlopen(req, timeout=60) as resp:
                    content = json.loads(resp.read())["choices"][0]["message"]["content"]
                jm = re.search(r'\{.*\}', content, re.DOTALL)
                if jm:
                    zone_views.append(json.loads(jm.group()))
            
            if zone_views:
                zone_analyses.append({zone_name: zone_views})
        
        zone_json = json.dumps(zone_analyses, ensure_ascii=False, indent=2)
        direction = conv.get("direction", "")
        
        # DeepSeek合成分析（按阳宅综合流程手册8步法）
        prompt = f"""你是一位专业风水师。以下是用户家的功能区拍照+布局描述。
请严格按照《阳宅风水综合分析流程手册》的8步流程进行分析。

【用户描述的布局】
{user_layout}

【各功能区照片分析】
{zone_json}

【朝向规则】
- 室内单元（公寓/商品房）：以阳台为朝向（采光面为向）
- 单栋住宅（别墅/自建房）：以入户大门为朝向
- 本用户发送了阳台照片: {"是" if "阳台" in zones else "否"}
- 本用户发送了入户门照片: {"是" if "入户门" in zones else "否"}
- 用户补充的方向: {direction if direction else "未提供"}

请按以下8步流程分析：

**第1步：定朝向**
根据阳台/大门照片+朝向规则推断房屋坐向。

**第2步：看气口（大门）**
许联斌：大门是房子的嘴，决定70%家运。检查门冲？干净？有玄关？

**第3步：评形气（300分评分）**
形气：生气100分+藏风聚气100分+堂局100分=总分
生死二分：曲=生=吉，直=死=凶。刚局/柔局判断。

**第4步：查四象**
朝阳四象定位法（青龙/白虎分真/假/反/阴四类）
金镖门四兽诀室内化：沙发靠墙=玄武，前面开阔=朱雀

**第5步：断阴阳**
过阴（采光差/潮湿）→旺女伤男；过阳（西晒/燥热）→反之
形气光影色彩法：冷暖色温、明暗对比

**第6步：审水火**
朝阳新阳宅三要：门、厕、灶。灶不对水槽，卫生间门不对床不对灶

**第7步：配理气**
金镖门玄空飞星81局看流年应期，五黄二黑到方，太岁三煞

**第8步：出结论**
TOP3优先处理 + 每项化解建议 + 一句总结

要求：专业、具体、可操作。每步标注参考体系。术语用比喻通俗易懂。"""
        
        print("   🤖 综合风水分析中...")
        req = ur.Request(DEEPSEEK_API,
            data=json.dumps({"model":"deepseek-v4-flash","messages":[{"role":"user","content":prompt}],
                "max_tokens":4000,"temperature":0.7}).encode(),
            headers={"Content-Type":"application/json","Authorization":f"Bearer {DEEPSEEK_KEY}"},
            method="POST")
        with ur.urlopen(req, timeout=180) as resp:
            report = json.loads(resp.read())["choices"][0]["message"]["content"]
        
        print(report)
        print(f"\n💡 回复「详细」展开化解方案")
        print(f"💡 回复「朝向 坐北朝南」补充方向")
        print(f"💡 回复「重来」重新开始")
        return


    # 判断用户消息中是否包含功能区名称（在图片处理之前，但在命令处理之后）
    zone_names = {"客厅": "客厅", "厨房": "厨房", "卧室": "卧室", "卫生间": "卫生间", 
                   "阳台": "阳台", "入户门": "入户门", "大门": "入户门", 
                   "书房": "书房", "餐厅": "餐厅", "厕所": "卫生间"}
    
    detected_zone = ""
    for zn, zlabel in zone_names.items():
        if zn in " ".join(sys.argv[1:]):
            detected_zone = zlabel
            break
    
    # 如果检测到布局描述
    for arg in sys.argv[1:]:
        if arg.startswith("布局"):
            layout_desc = arg[2:].strip()
            if layout_desc:
                conv["user_layout"] = layout_desc
                save_conv(user_id, conv)
                print(f"📝 布局已记录: {layout_desc}")
                print(f"📸 现在按功能区拍照，每个区拍2张对角")
                print(f"  发「客厅」拍客厅，「厨房」拍厨房...")
                print(f"  🔑 重点拍：阳台（定朝向）和入户门（定向）")
                print(f"  拍完后发「布局」开始分析")
                return
    
    # 检测用户指定了功能区
    if detected_zone and img_path and os.path.exists(img_path):
        zones = conv.get("zones", {})
        if detected_zone not in zones:
            zones[detected_zone] = []
        zones[detected_zone].append(img_path)
        conv["zones"] = zones
        conv["photos"] = conv.get("photos", []) + [img_path]
        
        count = len(zones[detected_zone])
        print(f"✅ {detected_zone} 第{count}张")

        # 阳台 → 自动标记为朝向参考
        if detected_zone == "阳台":
            print(f"  🌅 阳台=朝向面，分析时会作为朝向参考")
        
        # 入户门 → 自动标记
        if detected_zone == "入户门":
            print(f"  🚪 入户门=定向依据")
        
        save_conv(user_id, conv)
        
        # 提示下一步
        if count < 2:
            print(f"\n📸 再拍一张{detected_zone}的对角方向")
        else:
            print(f"\n✅ {detected_zone}拍完了，换下一个区")
            print(f"  已拍区域: {', '.join(zones.keys())}")
            print(f"  拍完后发「布局」开始综合分析")
        return

    # 检测是否是指南针截图（用户发照片但没有指定功能区时）
    if img_path and os.path.exists(img_path) and not detected_zone:
        # 用千问VL快速识别是否指南针截图
        with open(img_path, "rb") as f:
            img_b64 = base64.b64encode(f.read()).decode()
        prompt = """分析这张图片是否手机指南针截图。如果是，提取朝向度数。
返回JSON：{"是指南针": true/false, "朝向度数": "如180°","朝向文字":"如正南","原始读数":"看到的文字"}"""
        req = ur.Request(VISION_API,
            data=json.dumps({"model":"qwen-vl-plus","messages":[{"role":"user","content":[
                {"type":"image_url","image_url":{"url":f"data:image/jpeg;base64,{img_b64}"}},
                {"type":"text","text":prompt}]}],"max_tokens":500,"temperature":0.1}).encode(),
            headers={"Content-Type":"application/json","Authorization":f"Bearer {VISION_KEY}"},
            method="POST")
        try:
            with ur.urlopen(req, timeout=30) as resp:
                content = json.loads(resp.read())["choices"][0]["message"]["content"]
            jm = re.search(r'\{.*\}', content, re.DOTALL)
            if jm:
                compass_result = json.loads(jm.group())
                if compass_result.get("是指南针"):
                    direction = compass_result.get("朝向文字") or compass_result.get("朝向度数") or ""
                    conv["direction"] = direction
                    save_conv(user_id, conv)
                    print(f"🧭 检测到指南针截图！")
                    print(f"  朝向: {compass_result.get('朝向文字','?')} ({compass_result.get('朝向度数','?')})")
                    print(f"  ✅ 已记录朝向，分析时会融入理气判断")
                    return
        except:
            pass

    # ===== 单张照片自动识别 =====
    if img_path and os.path.exists(img_path):
        # 不是指南针截图，也不是指定功能区 → 自动分类
        print("🔍 自动识别照片类型...")
        classify = auto_classify_photo(img_path)
        ptype = classify.get("类型", "室内")
        space = classify.get("空间", "未知")
        conf = classify.get("置信度", "低")
        print(f"  识别: {space}（{ptype}，置信度{conf}）")
        
        if ptype == "室外":
            print(f"\n🏞️ 检测到室外照片！建议进入室外分析模式：")
            print("  发「室外」→ 然后拍前后左右+俯视")
            print(f"  已保存此照片作为参考，再拍其他方向后发「分析」")
            conv.setdefault("directions", {})
            conv["directions"]["参考"] = img_path
            conv["photos"] = conv.get("photos", []) + [img_path]
            save_conv(user_id, conv)
            return
        else:
            # 室内 → 快速评估
            print(f"\n🏠 检测到{space}照片！做快速评估...")
            print("   📷 视觉识别中...")
            vision_result = vision_analyze(img_path, space)
            
            print("   📚 精读索引检索...")
            kb_hits = kb_retrieve(vision_result)
            
            print("   🤖 AI分析中...")
            report = deepseek_analyze(vision_result, kb_hits, conv.get("direction",""))
            
            reply = format_wechat_reply(report, vision_result, conv.get("direction",""), 1)
            print(reply)
            
            # 提示升级
            print(f"\n💡 想全面分析？发「室内」按功能区拍完出完整报告+户型图")
            print(f"💡 回复「详细」展开化解方案")
            return
    
    # ===== 知识问答（无图片时） =====
    text = " ".join(sys.argv[1:]).strip()
    if text and not any(text.startswith(cmd) for cmd in ["--", "@"]):
        # 用户发了文字问题 → 走知识问答
        if text not in ["详细", "化解", "重来", "朝向"]:
            print("📖 正在检索知识库...")
            answer = answer_question(text)
            print(f"\n{answer}")
            print(f"\n💡 继续提问或发照片来分析")
            return

    # ===== 处理图片 =====
    if not img_path or not os.path.exists(img_path):
        # 无图片 → 显示帮助
        print("🏠 风水评估助手 · 功能区拍照法")
        print(f"{'='*30}")
        print("按功能区拍照，每个区拍2张对角：")
        print(f"\n📸 拍照指引：")
        print("  「客厅」→ 拍客厅2张（对角）")
        print("  「厨房」→ 拍厨房2张（对角）")
        print("  「卧室」→ 拍卧室2张（对角）")
        print("  「卫生间」→ 拍卫生间2张")
        print("  「阳台」→ 拍阳台2张")
        print("  「入户门」→ 拍门口1张")
        print(f"📝 拍完后描述布局：")
        print("  布局 进门是客厅，左边厨房，右边卧室")
        print(f"\n🧭 补充朝向（提高精度）：")
        print("  「朝向 坐北朝南」→ 直接输入")
        print("  发指南针截图 → 自动识别")
        print(f"\n💡 多轮指令：")
        print("  「详细」→ 展开化解方案")
        print("  「化解」→ 具体操作步骤")
        print("  「朝向 坐北朝南」→ 补充方向")
        print("  「重来」→ 重新开始")
        return
    
    # ===== 执行评估 =====
    if direction:
        conv["direction"] = direction
    if room_type:
        conv["room"] = room_type
    
    # 累积照片
    conv["photos"].append(img_path)
    photo_count = len(conv["photos"])
    conv["step"] = photo_count
    
    print(f"🔍 正在分析照片 {photo_count}/3...")
    
    # 1. 视觉识别
    print("   📷 视觉识别中...")
    vision_result = vision_analyze(img_path, room_type)
    conv["last_vision"] = vision_result
    
    # 2. 精读索引检索
    print("   📚 精读索引检索...")
    kb_hits = kb_retrieve(vision_result)
    
    # 3. DeepSeek分析
    print("   🤖 AI分析中...")
    report = deepseek_analyze(vision_result, kb_hits, conv.get("direction",""))
    conv["report"] = report
    
    # 4. 格式化回复
    reply = format_wechat_reply(report, vision_result, conv.get("direction",""), photo_count)
    
    save_conv(user_id, conv)
    print(reply)


if __name__ == "__main__":
    main()
