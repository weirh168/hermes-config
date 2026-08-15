#!/usr/bin/env python3
"""
命理标题工厂 — 营销知识库 × 案例库 融合产出每日爆款标题
每天从case_index.json选10个案例 + 8大标题公式 → 80条标题

用法:
  python mingli-title-factory.py                  # 每日产出
  python mingli-title-factory.py --count 20       # 指定数量
  python mingli-title-factory.py --case-id 1234   # 指定案例
"""
import sys, os, json, random
from datetime import datetime

SCRIPTS = "C:/Users/P15/AppData/Local/hermes/scripts"
INDEX_PATH = f"{SCRIPTS}/case_index.json"
OUTPUT_DIR = "E:/课程/命理知识库/01_文案素材/titles"

# ===== 8大标题公式（营销知识库融合） =====
FORMULAS = [
    # 公式1: 数字背书型 — "研究了6000个命例发现..."
    {
        "name": "数字背书型",
        "desc": "用数字增强权威感",
        "templates": [
            lambda n,s,b: f"研究了6000个命例后发现：{n}的八字藏着一个秘密",
            lambda n,s,b: f"6000个命例中，{n}的这个八字最特别",
            lambda n,s,b: f"3000年古籍里的智慧：从{n}的八字看古人怎么识人",
        ]
    },
    # 公式2: 实录/曝光型 — "实录：八字推算全过程"
    {
        "name": "实录曝光型",
        "desc": "满足好奇心，点击率高",
        "templates": [
            lambda n,s,b: f"实录：{n}的八字推算全过程，原来古人是这样看人的",
            lambda n,s,b: f"曝光：{s}里记载的这个八字，藏着什么秘密？",
            lambda n,s,b: f"第一次公开：{n}的八字分析全过程",
        ]
    },
    # 公式3: 反常识型 — "八字到底准不准？"
    {
        "name": "反常识型",
        "desc": "颠覆认知，引发争议",
        "templates": [
            lambda n,s,b: f"八字到底准不准？{n}的例子告诉你答案",
            lambda n,s,b: f"你信吗？{n}的八字已经流传了上千年",
            lambda n,s,b: f"看完{n}的八字，颠覆了我对命理的认知",
        ]
    },
    # 公式4: 数字+古籍背书型
    {
        "name": "古籍背书型",
        "desc": "用古籍增强可信度",
        "templates": [
            lambda n,s,b: f"康熙皇帝的真实八字：故宫档案里藏着的秘密",
            lambda n,s,b: f"{s}里的一个案例，让现代学者都惊叹",
            lambda n,s,b: f"古籍{s}记载：{n}的八字是这样写的",
        ]
    },
    # 公式5: 对比型 — "同一个八字不同人生"
    {
        "name": "对比型",
        "desc": "制造比较，引发讨论",
        "templates": [
            lambda n,s,b: f"同一个八字，不同人生：从{n}看命理到底看什么",
            lambda n,s,b: f"{n}的八字 vs 普通人的八字：差距在哪",
            lambda n,s,b: f"富翁和乞丐的八字，区别就在这一个字",
        ]
    },
    # 公式6: 教程型 — "教你一分钟看懂八字"
    {
        "name": "教程型",
        "desc": "实用价值高，收藏率高",
        "templates": [
            lambda n,s,b: f"教你一分钟看懂{n}的八字，其实很简单",
            lambda n,s,b: f"三步看懂古籍里的八字记录，以{n}为例",
            lambda n,s,b: f"从{n}的八字学起：零基础也能看懂的命理入门",
        ]
    },
    # 公式7: 情感共鸣型
    {
        "name": "情感共鸣型",
        "desc": "情绪驱动转发",
        "templates": [
            lambda n,s,b: f"人到中年才读懂{n}的八字，古人诚不欺我",
            lambda n,s,b: f"看完{n}的一生，我才明白什么是命理",
            lambda n,s,b: f"{n}的八字看哭了我：人生真的如戏",
        ]
    },
    # 公式8: 古籍钩子型
    {
        "name": "古籍钩子型",
        "desc": "神秘感驱动点击",
        "templates": [
            lambda n,s,b: f"{s}里最准的一句话，说的就是{n}这类人",
            lambda n,s,b: f"古籍{s}中记载了一个惊人的案例：{n}",
            lambda n,s,b: f"《{s}》中的这个八字，让人细思极恐",
        ]
    },
]

# ===== 各平台专属公式 =====
PLATFORM_TITLES = {
    "视频号": [
        lambda n,s,b: f"{n}的八字，看完我沉默了",
        lambda n,s,b: f"老祖宗留下的智慧：{n}的八字分析",
        lambda n,s,b: f"真实命例：{n}的一生，八字早就写好了",
    ],
    "抖音": [
        lambda n,s,b: f"一分钟看懂{n}的八字 #国学 #命理",
        lambda n,s,b: f"{n}八字曝光，你敢信？#传统文化",
        lambda n,s,b: f"研究了{n}的八字，我发现了一个规律",
    ],
    "公众号": [
        lambda n,s,b: f"深度解析{n}的八字：从{list(b.split())[0] if b else '古籍'}年开始说起",
        lambda n,s,b: f"从{s}看{n}：一个真实命例的学术解读",
        lambda n,s,b: f"6000命例精讲：{n}的八字给了我们什么启示",
    ],
    "小红书": [
        lambda n,s,b: f"八字小白也能看懂：{n}的案例拆解",
        lambda n,s,b: f"不是迷信！{n}的八字其实是古代大数据",
        lambda n,s,b: f"看完{n}的八字，我学会了看自己",
    ],
}

def load_cases():
    return json.load(open(INDEX_PATH, encoding="utf-8"))

def pick_cases(count=10):
    """从案例库选案例（优先有真人名、有八字、来源详实的）"""
    idx = load_cases()
    # 过滤：有八字、有姓名、姓名不是占位符、姓名不含异常字符
    import re
    good = [c for c in idx if c.get("bazi") and c.get("name") 
            and c["name"] not in ("某", "案", "例", "")
            and len(c.get("bazi","").split()) == 4
            and not re.search(r'[_0-9]', c["name"])  # 过滤带下划线或数字的异常名
            and len(c["name"]) <= 15]  # 过滤超长名
    # 优先真人实名
    named = [c for c in good if "×" not in c.get("name","")]
    
    seed = datetime.now().timetuple().tm_yday
    rng = random.Random(seed)
    rng.shuffle(good)
    rng.shuffle(named)
    
    # 混合：实名案例优先，不足用匿名补
    result = named[:count]
    if len(result) < count:
        remaining = [c for c in good if c not in result]
        rng.shuffle(remaining)
        result.extend(remaining[:count - len(result)])
    
    return result[:count]

def generate_titles(cases):
    """为每个案例生成所有公式的标题"""
    output = []
    for case in cases:
        name = case.get("name", "古人")
        source = case.get("source", "古籍")
        bazi = case.get("bazi", "")
        case_id = case.get("id", 0)
        
        titles = []
        for formula_group in FORMULAS:
            for tmpl in formula_group["templates"]:
                try:
                    t = tmpl(name, source, bazi)
                    titles.append({
                        "title": t,
                        "formula": formula_group["name"],
                        "platform": "通用",
                    })
                except:
                    pass
        
        # 各平台专属标题
        for platform, tmpls in PLATFORM_TITLES.items():
            for tmpl in tmpls:
                try:
                    t = tmpl(name, source, bazi)
                    titles.append({
                        "title": t,
                        "formula": f"{platform}专属",
                        "platform": platform,
                    })
                except:
                    pass
        
        output.append({
            "case_id": case_id,
            "name": name,
            "bazi": bazi,
            "source": source,
            "titles": titles,
        })
    
    return output

def main():
    count = 10
    for i, a in enumerate(sys.argv[1:]):
        if a == "--count" and i+1 < len(sys.argv)-1:
            count = int(sys.argv[i+2])
    
    cases = pick_cases(count)
    result = generate_titles(cases)
    
    # 输出到文件
    today = datetime.now().strftime("%Y%m%d")
    out_dir = f"{OUTPUT_DIR}/{today}"
    os.makedirs(out_dir, exist_ok=True)
    
    md_lines = [f"# 命理标题工厂 · {datetime.now().strftime('%Y-%m-%d')}\n"]
    md_lines.append(f"> 来源：8大标题公式 × 案例库 {len(cases)}个案例\n")
    md_lines.append(f"> 总计：{sum(len(r['titles']) for r in result)} 条标题\n\n")
    
    all_titles = []
    for r in result:
        md_lines.append(f"---\n")
        md_lines.append(f"## 📌 {r['name']} | {r['bazi']}\n")
        md_lines.append(f"> 来源：{r['source']} | 案例ID：{r['case_id']}\n\n")
        
        # 按公式分组
        by_formula = {}
        for t in r["titles"]:
            by_formula.setdefault(t["formula"], []).append(t["title"])
        
        for fname, titles in by_formula.items():
            md_lines.append(f"### {fname}\n")
            for t in titles:
                md_lines.append(f"- {t}\n")
                all_titles.append({"formula": fname, "title": t, "case_id": r["case_id"]})
            md_lines.append("\n")
    
    md_content = "".join(md_lines)
    
    # 保存markdown
    md_path = f"{out_dir}/titles_{today}.md"
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(md_content)
    
    # 保存JSON（方便程序调用）
    json_path = f"{out_dir}/titles_{today}.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(all_titles, f, ensure_ascii=False, indent=2)
    
    print(f"📊 命理标题工厂 · {datetime.now().strftime('%Y-%m-%d')}")
    print(f"  案例: {len(cases)} 个")
    print(f"  标题: {len(all_titles)} 条")
    print(f"  📄 {md_path}")
    print(f"  📋 {json_path}")
    
    # 打印精选（每个案例选一条最好的）
    print(f"\n🏆 今日精选标题:")
    for r in result:
        best = r["titles"][0]["title"] if r["titles"] else ""
        if best:
            print(f"  · {best}")

if __name__ == "__main__":
    main()
