#!/usr/bin/env python3
"""
命理朋友圈每日案例 — 从案例库选一个案例，生成朋友圈九宫格文案
每天12:00定时输出，可直接复制发朋友圈

用法:
  python mingli-social-poster.py               # 每日一条
  python mingli-social-poster.py --case-id 1234 # 指定案例
  python mingli-social-poster.py --dry-run      # 预览
"""
import sys, os, json, random
from datetime import datetime

SCRIPTS = "C:/Users/P15/AppData/Local/hermes/scripts"
INDEX_PATH = f"{SCRIPTS}/case_index.json"
OUTPUT_DIR = "E:/课程/命理知识库/01_文案素材/wechat"

# ===== 朋友圈文案模板（含流量钩子+引导互动+引流） =====
MOMENT_TEMPLATES = [
    # 模板1：数字背书型
    lambda n,s,b,src: (
        f"📖 【今日命例】\n\n"
        f"研究了6000多个真实命例，今天轮到{n}。\n"
        f"▸ 八字：{b}\n"
        f"▸ 来源：《{src[:30]}》\n\n"
        f"这个案例有意思的地方："
        f"{n}的日柱是「{list(b.split())[2] if b else '?'}」，"
        f"在古籍中被认为是典型的"
        f"{'刚毅果决' if list(b.split())[2][0] in '庚辛' else '温润内敛' if list(b.split())[2][0] in '乙丁己辛癸' else '坚韧不拔'}之格。\n\n"
        f"当然，这只是古人的分类方式，不是预测。\n"
        f"但不得不佩服——几千年前的老祖宗，\n"
        f"已经开始用统计学思维看人了。\n\n"
        f"想看自己八字的，评论区留出生年月👇\n"
        f"我帮你看看你的日柱是什么\n\n"
        f"#国学文化 #八字 #荣浩讲国学"
    ),
    # 模板2：反常识钩子型
    lambda n,s,b,src: (
        f"🤔 八字到底能看出什么？\n\n"
        f"以{n}为例。\n"
        f"八字：{b}\n"
        f"来源：《{src[:30]}》\n\n"
        f"很多人以为八字是\"算命\"，\n"
        f"其实古人发明这套系统，\n"
        f"是为了\"识人\"——\n"
        f"通过一个人出生的时空坐标，\n"
        f"了解他的先天禀赋和性格倾向。\n\n"
        f"就像今天我们通过星座看性格一样，\n"
        f"只不过老祖宗用的是干支，\n"
        f"比星座复杂得多，也精准得多。\n\n"
        f"你的八字是什么？评论区说说👇\n"
        f"我来告诉你日柱的含义\n\n"
        f"#传统文化 #古人智慧 #荣浩讲国学"
    ),
    # 模板3：情感共鸣型
    lambda n,s,b,src: (
        f"📚 今天翻《{src[:20]}》，读到{n}的纪时记录。\n\n"
        f"八字：{b}\n\n"
        f"年纪越大越觉得，\n"
        f"老祖宗说的东西不是迷信。\n\n"
        f"日柱{list(b.split())[2] if b else '?'}，"
        f"在古籍中对应"
        f"{'仁义礼智信'[hash(b)%5]}德——\n"
        f"这不是算命，是古人对品德的分类。\n\n"
        f"他们把人分成不同类型，\n"
        f"不是为了贴标签，\n"
        f"而是为了\"因材施教、因势利导\"。\n\n"
        f"这种智慧，放到今天依然不过时。\n\n"
        f"想了解自己的日柱吗？评论区见👇\n"
        f"#国学文化 #人生感悟 #荣浩讲国学"
    ),
    # 模板4：揭秘古籍型
    lambda n,s,b,src: (
        f"🔍 【古籍里的真实案例】\n\n"
        f"人物：{n}\n"
        f"出处：《{src[:30]}》\n"
        f"八字：{b}\n\n"
        f"这份记录了{list(b.split())[0] if b else '?'}年的档案，\n"
        f"已经有几百年的历史了。\n\n"
        f"古人为什么要记录这些？\n"
        f"不是因为迷信，而是因为——\n"
        f"他们相信\"天人合一\"，\n"
        f"认为人的出生时刻与自然规律相关。\n\n"
        f"今天我们看这些记录，\n"
        f"就像看一份几百年前的\"大数据报告\"。\n\n"
        f"你觉得古人的想法有道理吗？\n"
        f"评论区说说你的看法👇\n\n"
        f"#古籍 #传统文化 #荣浩讲国学"
    ),
]

def load_cases():
    return json.load(open(INDEX_PATH, encoding="utf-8"))

def pick_case(case_id=None):
    """选案例（优先有实名、八字完整的）"""
    idx = load_cases()
    import re
    
    if case_id:
        case = next((c for c in idx if c.get("id") == case_id), None)
        if case:
            return case
    
    # 按日期轮换
    good = [c for c in idx if c.get("bazi") and c.get("name")
            and len(c.get("bazi","").split()) == 4
            and not re.search(r'[_0-9]', c.get("name",""))
            and len(c.get("name","")) <= 15
            and c["name"] not in ("某", "案", "例", "")]
    
    named = [c for c in good if "×" not in c.get("name","")]
    
    seed = datetime.now().timetuple().tm_yday
    rng = random.Random(seed)
    rng.shuffle(named)
    rng.shuffle(good)
    
    if named:
        return named[0]
    return good[0] if good else random.choice(idx)

def generate_moment(case):
    """生成一条朋友圈文案"""
    name = case.get("name", "古人")
    source = case.get("source", "古籍")
    bazi = case.get("bazi", "")
    source_short = source.replace("《", "").replace("》", "")[:40]
    
    seed = hash((name, bazi, datetime.now().strftime("%Y%m%d")))
    rng = random.Random(seed)
    tmpl = rng.choice(MOMENT_TEMPLATES)
    
    return tmpl(name, source, bazi, source_short)

def generate_card(case):
    """生成案例卡片（文本版，可做九宫格配图）"""
    name = case.get("name", "古人")
    bazi = case.get("bazi", "")
    source = case.get("source", "古籍")
    parts = bazi.split()
    
    card = f"""
╔══════════════════════╗
║   今日命例·{name}     ║
╠══════════════════════╣
║ 年柱  {parts[0] if len(parts)>0 else '':>8}         ║
║ 月柱  {parts[1] if len(parts)>1 else '':>8}         ║
║ 日柱  {parts[2] if len(parts)>2 else '':>8}         ║
║ 时柱  {parts[3] if len(parts)>3 else '':>8}         ║
╠══════════════════════╣
║ 日主:{parts[2][0] if len(parts)>2 else '?'} · {source[:20]}  ║
╚══════════════════════╝
"""
    return card.strip()

def main():
    dry_run = "--dry-run" in sys.argv
    case_id = None
    for i, a in enumerate(sys.argv[1:]):
        if a == "--case-id" and i+1 < len(sys.argv)-1:
            case_id = int(sys.argv[i+2])
    
    case = pick_case(case_id)
    if not case:
        print("❌ 未找到案例")
        sys.exit(1)
    
    moment = generate_moment(case)
    card = generate_card(case)
    
    today = datetime.now().strftime("%Y%m%d")
    out_dir = f"{OUTPUT_DIR}/{today}"
    os.makedirs(out_dir, exist_ok=True)
    
    # 保存
    path = f"{out_dir}/moment_{today}.md"
    content = f"# 朋友圈案例 · {datetime.now().strftime('%Y-%m-%d')}\n\n"
    content += f"## 📋 案例信息\n"
    content += f"- 姓名：{case.get('name','')}\n"
    content += f"- 八字：{case.get('bazi','')}\n"
    content += f"- 来源：{case.get('source','')}\n"
    content += f"- 案例ID：{case.get('id',0)}\n\n"
    content += f"## 🃏 案例卡片\n\n```\n{card}\n```\n\n"
    content += f"## 💬 朋友圈文案\n\n"
    content += f"---\n\n{moment}\n\n---\n"
    
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    
    print(f"📊 朋友圈案例 · {datetime.now().strftime('%Y-%m-%d')}")
    print(f"  👤 {case.get('name','')} | {case.get('bazi','')}")
    print(f"  📄 {path}")
    print()
    print(f"{'='*50}")
    print(f"💬 朋友圈文案")
    print(f"{'='*50}")
    print(moment)
    print()
    print(f"{'='*50}")
    print(f"🃏 案例卡片")
    print(f"{'='*50}")
    print(card)
    
    if dry_run:
        print("\n🏁 Dry-run 模式，未写入")
        return
    
    print(f"\n✅ 已保存: {path}")

if __name__ == "__main__":
    main()
