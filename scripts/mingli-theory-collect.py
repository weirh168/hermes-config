#!/usr/bin/env python3
"""
命理古籍理论精读采集器 — 用DeepSeek提取古籍核心理论
针对引擎偏差案例，精读《渊海子平》《滴天髓》《穷通宝鉴》《子平真诠》

输出到: E:/课程/命理知识库/00_古籍经典/theory/
"""
import json, os, sys, re, time, urllib.request
from datetime import datetime

OUTPUT_DIR = "E:/课程/命理知识库/02_八字命理/理论精读"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ===== DeepSeek API =====
def load_key():
    try:
        with open("C:/Users/P15/AppData/Local/hermes/.env") as f:
            for line in f:
                line = line.strip()
                if line.startswith("DEEPSEEK_API_KEY="):
                    return line.split("=", 1)[1].strip().strip("\"'")
    except: pass
    return os.environ.get("DEEPSEEK_API_KEY", "")

API_KEY = load_key()
API_URL = "https://api.deepseek.com/v1/chat/completions"
HEADERS = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json"
}

# ===== 精读主题（针对引擎偏差） =====
TOPICS = [
    {
        "id": "tianyuan_yiqi",
        "title": "天元一气格",
        "desc": "四柱天干相同的特殊格局，如诸葛亮丁酉丁未丁酉丁未",
        "question": """请从《渊海子平》《滴天髓》等古籍理论角度，详细解析"天元一气格"（四柱天干相同）：
1. 成格条件是什么？
2. 古籍中如何评价这种格局？
3. 什么样的天元一气为贵？什么样的为贱？
4. 诸葛亮（丁酉丁未丁酉丁未）的天元一气应该如何看待？
5. 天元一气格的评分应该比普通格局高还是低？为什么？"""
    },
    {
        "id": "shenruo_caiwang",
        "title": "身弱财旺格",
        "desc": "日主弱而财星旺的格局，如乾隆辛卯庚子甲午戊辰",
        "question": """请从《渊海子平》《穷通宝鉴》理论角度，详细解析"身弱财旺格"（日主弱而财星旺）：
1. 身弱财旺的成格条件是什么？
2. 这种格局为什么有的人大富大贵，有的人穷困潦倒？
3. 关键区分点是什么？（是否透比劫？是否有印？）
4. 乾隆（辛卯 庚子 甲午 戊辰）身弱财旺应如何看待？
5. 引擎评分时，身弱财旺应该加多少分、减多少分？"""
    },
    {
        "id": "congge_jia",
        "title": "假从格",
        "desc": "有微根但从势极强的特殊格局",
        "question": """请从古籍理论角度，详细解析"假从格"（有微根但从势极强）：
1. 假从格与真从格的核心区别是什么？
2. 古籍（《滴天髓》《子平真诠》）中如何论述假从格？
3. 假从格的成格条件：微根到什么程度仍可从？
4. 假从格的命运层次与真从格有何不同？
5. 引擎在判定从格时，当前阈值是否合理？应该如何调整？"""
    },
    {
        "id": "xiao_xiong",
        "title": "枭雄格局（杀印相生）",
        "desc": "官杀混杂但有印化解的特殊成功模式，如朱元璋/蒋介石",
        "question": """请从古籍理论角度，详细解析"杀印相生"和"官杀混杂"两种格局的关系：
1. 官杀混杂为什么在普通人身上是凶格，在枭雄身上反成格局？
2. "杀不离印，印不离杀"的理论依据是什么？
3. 朱元璋、蒋介石等人物八字多官杀混杂却大富大贵，如何从命理角度解释？
4. 引擎评分时，官杀混杂应该一律扣分，还是根据是否有印来区分？
5. 《滴天髓》中关于"带杀为权"的具体论述是什么？"""
    },
    {
        "id": "diwang_ge",
        "title": "帝王格与普通人评分差异",
        "desc": "为什么帝王、领袖的八字评分应该高于常人",
        "question": """请从古籍理论角度，分析为什么帝王将相的八字在命理上评分更高：
1. 《滴天髓》《渊海子平》中如何定义"贵格"？
2. 贵格与富格的区别是什么？
3. 清纯、流通、调候、格局，哪个对"贵"的贡献最大？
4. 当前引擎的六维评分（格局35%/调候15%/用神根20%/清纯10%/流通15%/胎元5%）
   这个权重分配是否合理？各个维度应该占多少比例？
5. 如果从古籍角度看，应该如何调整这六维的权重？"""
    },
    {
        "id": "shenwang_shenruo",
        "title": "身旺身弱判定标准",
        "desc": "月令+根气+比劫的综合判定方法",
        "question": """请从古籍理论角度，详细解析身旺身弱的判定标准：
1. 月令（得令/失令）在身旺身弱判定中占多大权重？
2. "根"的强弱如何分级？什么是强根、中根、弱根、微根？
3. 地支藏干中的根是否算根？什么情况下算、什么情况下不算？
4. 当前引擎的判定逻辑：
   - 强根（寅卯巳午申酉亥子）= 身旺
   - 余气根（辰戌丑未）= 中/偏弱
   - 藏干根 = 身弱
   - 无根 = 身弱
   这个逻辑是否合理？应该怎么调整？
5. 得令+中根 vs 失令+强根，哪个更旺？"""
    },
    {
        "id": "tiaohou",
        "title": "调候理论详解",
        "desc": "夏生用水、冬生用火的调候原则",
        "question": """请从《穷通宝鉴》角度，详细解析"调候为急"理论：
1. 《穷通宝鉴》中"调候为急"的具体含义是什么？
2. 夏生（巳午未月）见水为调候，冬生（亥子丑月）见火为调候
   这个规则在什么情况下可以破例？
3. 调候用神与格局用神冲突时，以哪个为主？
4. 当前引擎调候权重15%是否合理？是否应该根据季节调整权重？
5. 什么情况下调候可以加2分以上？什么情况下调候本身就构成格局？"""
    },
    {
        "id": "qingzhuo",
        "title": "清浊理论",
        "desc": "命局清纯与浑浊的判定标准",
        "question": """请从古籍理论角度，详细解析命局"清浊"理论：
1. 《滴天髓》中如何定义"清"与"浊"？
2. 清浊判定的核心指标是什么？
3. "浊中取清"和"清中带浊"分别如何理解？
4. 当前引擎的清浊判定：
   - 官杀混杂→浊+2
   - 食伤混杂→浊+1
   - 比劫多→浊+1
   - 财印打架→浊+2
   - 冲刑→浊+2
   这个评分逻辑是否全面？
5. 清浊修正应该在什么评分范围内生效？"""
    },
]

def call_deepseek(topic):
    """调用DeepSeek采集古籍理论"""
    system_prompt = """你是一个精通中国传统命理古籍的学者，专攻《渊海子平》《滴天髓》《穷通宝鉴》《子平真诠》《三命通会》等经典。
请根据古籍原文和正统理论，回答以下命理学术问题。
要求：
1. 引用古籍原文时标注出处
2. 理论解释清晰，有层次
3. 能指导实际的命理分析参数调整
4. 回答在1500-3000字之间
5. 使用中文回答"""

    payload = json.dumps({
        "model": "deepseek-v4-flash",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": topic["question"]}
        ],
        "temperature": 0.3,
        "max_tokens": 4000,
    }).encode()

    for attempt in range(3):
        try:
            req = urllib.request.Request(API_URL, data=payload, method="POST")
            for k, v in HEADERS.items():
                req.add_header(k, v)
            resp = urllib.request.urlopen(req, timeout=60)
            result = json.loads(resp.read().decode())
            content = result["choices"][0]["message"]["content"]
            # 提取JSON（如果被包裹在代码块中）
            if "```" in content:
                parts = content.split("```")
                for p in parts:
                    if "{" in p and "}" in p:
                        try:
                            return json.loads(p.strip("json\n"))
                        except: pass
            return content
        except Exception as e:
            print(f"  ⚠️ 第{attempt+1}次失败: {e}")
            time.sleep(3)
    return None

def main():
    print(f"📚 命理古籍理论精读采集器")
    print(f"   输出: {OUTPUT_DIR}")
    print(f"   主题: {len(TOPICS)} 个\n")
    
    for i, topic in enumerate(TOPICS):
        print(f"{'='*60}")
        print(f"[{i+1}/{len(TOPICS)}] {topic['title']}")
        print(f"   {topic['desc']}")
        print(f"{'='*60}")
        
        print(f"  🤖 调用DeepSeek采集...")
        content = call_deepseek(topic)
        
        if content:
            today = datetime.now().strftime("%Y%m%d")
            path = f"{OUTPUT_DIR}/{today}_{topic['id']}.md"
            with open(path, "w", encoding="utf-8") as f:
                f.write(f"# {topic['title']}\n\n")
                f.write(f"> 精读采集: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
                f.write(f"> 主题: {topic['desc']}\n\n")
                f.write("---\n\n")
                f.write(content)
            print(f"  ✅ 已保存: {os.path.basename(path)} ({len(content)}字)")
        else:
            print(f"  ❌ 采集失败")
        
        print()
    
    print(f"{'='*60}")
    print(f"🏁 全部完成: {OUTPUT_DIR}/")

if __name__ == "__main__":
    main()
