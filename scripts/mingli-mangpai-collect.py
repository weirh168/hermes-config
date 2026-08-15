#!/usr/bin/env python3
"""
盲派/素水古籍理论精读采集器 — 补充交互验证
输出到: E:/课程/命理知识库/02_八字命理/理论精读2_盲派/
"""
import json, os, urllib.request, time
from datetime import datetime

OUTPUT_DIR = "E:/课程/命理知识库/02_八字命理/理论精读2_盲派"
os.makedirs(OUTPUT_DIR, exist_ok=True)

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
HEADERS = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}

TOPICS = [
    {
        "id": "mangpai_intro",
        "title": "盲派命理核心理论",
        "q": "请详细介绍盲派命理（盲人派）的核心理论体系：1.起源和代表人物 2.与子平派的核心区别 3.'做功'理论具体指什么 4.'宾主/体用/家里家外'如何定义 5.断命五步法 6.优缺点"
    },
    {
        "id": "zuogong",
        "title": "做功理论详解",
        "q": "请从盲派理论角度详细解析'做功'：1.定义和判断标准 2.做功方式(制用/化用/合用/冲用) 3.正局/反局/暗局 4.不做功的命局 5.做功大小与成就关系 6.功成与功败的区别"
    },
    {
        "id": "binzhu_tiyong",
        "title": "宾主体用家里家外",
        "q": "请从盲派角度解析宾主体用家里家外：1.宾(年月)主(日时)如何划分 2.宾生主vs主生宾 3.体(日主比劫印)vs用(食伤财官杀) 4.家里(日时支)家外(年月支)财官位置解读 5.家里家外全在家内/全在家外各有何特征"
    },
    {
        "id": "yingqi",
        "title": "盲派应期理论",
        "q": "请从盲派角度解析应期理论：1.与其他流派的区别 2.六类应期方法(冲合刑穿墓空) 3.大运vs流年应期关系 4.应期优先顺序 5.什么情况下应期不应"
    },
    {
        "id": "cai_zhuan",
        "title": "盲派财官论",
        "q": "请从盲派角度解析财官：1.财的得失判断 2.财入墓库吉凶 3.官杀混杂处理 4.盲派财官与子平派的异同 5.财透vs财藏的吉凶差异"
    },
    {
        "id": "duibi",
        "title": "盲派 vs 子平派对比验证",
        "q": "请对比盲派和子平派的核心差异：1.九条易理vs十神体系是否矛盾 2.做功能否替代格局 3.什么情况结论相反 4.哪些命例适合哪一派 5.两派互补的最佳实践"
    },
]

def call_deepseek(topic):
    payload = json.dumps({
        "model": "deepseek-v4-flash",
        "messages": [
            {"role": "system", "content": "你精通盲派命理和子平派命理两大体系，请根据经典理论回答。引用来源。2000-4000字。中文。"},
            {"role": "user", "content": topic["q"]}
        ],
        "temperature": 0.3,
        "max_tokens": 4000,
    }).encode()
    for a in range(3):
        try:
            req = urllib.request.Request(
                "https://api.deepseek.com/v1/chat/completions",
                data=payload, method="POST"
            )
            for k, v in HEADERS.items(): req.add_header(k, v)
            resp = urllib.request.urlopen(req, timeout=60)
            r = json.loads(resp.read().decode())
            return r["choices"][0]["message"]["content"]
        except Exception as e:
            print(f"  ⚠️ 第{a+1}次失败: {e}")
            time.sleep(3)
    return None

def main():
    print(f"📚 盲派/素水理论精读采集器")
    print(f"   输出: {OUTPUT_DIR}")
    print(f"   主题: {len(TOPICS)} 个\n")
    for i, topic in enumerate(TOPICS):
        print(f"{'='*60}")
        print(f"[{i+1}/{len(TOPICS)}] {topic['title']}")
        print(f"{'='*60}")
        print(f"  🤖 调用DeepSeek...")
        content = call_deepseek(topic)
        if content:
            today = datetime.now().strftime("%Y%m%d")
            path = f"{OUTPUT_DIR}/{today}_{topic['id']}.md"
            with open(path, "w", encoding="utf-8") as f:
                f.write(f"# {topic['title']}\n\n")
                f.write(f"> 精读采集: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n---\n\n")
                f.write(content)
            print(f"  ✅ 已保存: {os.path.basename(path)} ({len(content)}字)")
        else:
            print(f"  ❌ 采集失败")
        print()
    print(f"{'='*60}")
    print(f"🏁 全部完成: {OUTPUT_DIR}/")

if __name__ == "__main__":
    main()
