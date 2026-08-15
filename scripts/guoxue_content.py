#!/usr/bin/env python3
"""
国学文化内容生产器 — 合规替代方案
从命理案例库提取素材，转化为合规学术/文化内容

输出:
  - 公众号长文 → E:/课程/命理知识库/01_文案素材/guoxue/{date}/
  - 短视频脚本 → E:/课程/命理知识库/01_文案素材/shorts/{date}/
  - 朋友圈文案 → E:/课程/命理知识库/01_文案素材/wechat/{date}.md
"""

import os, sys, json, re, random
from datetime import datetime

SCRIPTS = "C:/Users/P15/AppData/Local/hermes/scripts"
INDEX_PATH = f"{SCRIPTS}/case_index.json"

OUTPUT_BASE = "E:/课程/命理知识库/01_文案素材"

# ===== 合规素材池 =====
# 可以直接用的合规选题（从案例库提炼）
CULTURE_TOPICS = [
    "六十甲子纳音体系的文化内涵",
    "天干地支与古代天文观测",
    "二十四节气中的生存智慧",
    "古代纪时制度与日常生活",
    "从《渊海子平》看宋代学术转向",
    "干支纪年法的数学原理",
    "古人为什么用十天干十二地支",
    "《三命通会》中的古人智慧",
    "古代文人的时间观与生命哲学",
    "农历闰月的科学依据",
    "二十四节气与中医养生",
    "从王安石变法的年份看纪年方式",
    "古代科举考试的时间选择",
    "火历与阴阳历：古人的双轨计时",
]

# 合规案例素材（可安全讲的历史人物）
SAFE_HISTORICAL_FIGURES = [
    ("朱元璋", "明代开国皇帝的出生记录反映了当时的纪时习惯"),
    ("曾国藩", "曾国藩家书中的时间观念与近代历法变迁"),
    ("李白", "唐代大诗人的生辰与盛唐文化"),
    ("苏轼", "北宋文人的时间观与节气文化"),
    ("王安石", "从变法与年份纪事看宋代政治时间"),
]

# ===== 八类命理爆款标题公式（营销知识库融合） =====
TITLE_FORMULAS = [
    # 公式1: 数字背书型
    lambda n,s: f"研究了6000个命例后发现：{n}的八字藏着一个秘密",
    lambda n,s: f"3000年古籍里的智慧：从{n}的八字看古人怎么识人",
    # 公式2: 实录/曝光型
    lambda n,s: f"实录：{n}的八字推算全过程，原来古人是这样看人的",
    lambda n,s: f"曝光：{s}里记载的这个八字，藏着什么秘密？",
    # 公式3: 反常识型
    lambda n,s: f"八字到底准不准？{n}的例子告诉你答案",
    lambda n,s: f"你信吗？{n}的八字已经流传了上千年",
    # 公式4: 数字+古籍背书型
    lambda n,s: f"康熙皇帝的真实八字：故宫档案里藏着的帝王命",
    lambda n,s: f"{s}里的一个案例，让现代学者都惊叹",
    # 公式5: 对比型
    lambda n,s: f"同一个八字，不同人生：从{n}看命理到底看什么",
    lambda n,s: f"从{s}看古人与现代人的时间观差异",
    # 公式6: 教程型
    lambda n,s: f"教你一分钟看懂{n}的八字，其实很简单",
    lambda n,s: f"三步看懂古籍里的八字记录，以{n}为例",
    # 公式7: 情感共鸣型
    lambda n,s: f"人到中年才读懂{n}的八字，古人诚不欺我",
    lambda n,s: f"看完{n}的一生，我才明白什么是命理",
    # 公式8: 古籍钩子型
    lambda n,s: f"{s}里最准的一句话，说的就是{n}这类人",
    lambda n,s: f"古籍{s}中记载了一个惊人的案例：{n}",
]

# ===== SEO关键词体系（微信搜一搜优化） =====
SEO_KEYWORDS = {
    "primary": [
        "八字怎么看", "怎么算自己的八字", "八字日柱查询",
        "五行缺什么", "天干地支怎么看", "八字入门",
        "古代纪时方法", "传统文化国学", "古籍中的智慧",
    ],
    "secondary": [
        "八字分析", "日柱查询表", "五行属性",
        "出生时间与性格", "古代天文历法", "六十甲子纳音",
        "命理案例", "古人智慧", "国学入门知识",
    ],
    "hashtags": ["#国学", "#传统文化", "#八字入门", "#日柱查询", "#古人智慧"],
}

# 按日期轮换SEO关键词
def pick_seo_keywords():
    day = datetime.now().timetuple().tm_yday
    rng = random.Random(day)
    primary = rng.choice(SEO_KEYWORDS["primary"])
    secondary = rng.choice(SEO_KEYWORDS["secondary"])
    tags = rng.sample(SEO_KEYWORDS["hashtags"], 3)
    return primary, secondary, tags

def load_cases():
    with open(INDEX_PATH, encoding="utf-8") as f:
        return json.load(f)

def pick_case_by_source(source_keyword, limit=5):
    """按来源筛选合规案例"""
    idx = load_cases()
    matches = [e for e in idx if source_keyword.lower() in e.get("source","").lower()]
    random.shuffle(matches)
    return matches[:limit]

def generate_article(case, depth="short"):
    """生成公众号长文"""
    name = case.get("name", "某历史人物")
    bazi = case.get("bazi", "")
    source = case.get("source", "古籍")
    note = case.get("note", "")
    
    gans = [p[0] for p in bazi.split()]
    dzs = [p[1] for p in bazi.split()]
    
    tg_names = {"甲":"甲木·阳木","乙":"乙木·阴木","丙":"丙火·阳火","丁":"丁火·阴火",
                "戊":"戊土·阳土","己":"己土·阴土","庚":"庚金·阳金","辛":"辛金·阴金",
                "壬":"壬水·阳水","癸":"癸水·阴水"}
    
    parts = [f"年柱{gans[0]}{dzs[0]}（天干{tg_names.get(gans[0],gans[0])}，地支{dzs[0]}）",
             f"月柱{gans[1]}{dzs[1]}",
             f"日柱{gans[2]}{dzs[2]}（天干{tg_names.get(gans[2],gans[2])}）",
             f"时柱{gans[3]}{dzs[3]}"]
    
    title = random.choice(TITLE_FORMULAS)(name, source)
    title = title.replace("《", "").replace("》", "")
    
    # SEO: 关键词嵌入（微信搜一搜优化）
    seo_primary, seo_secondary, seo_tags = pick_seo_keywords()
    if seo_primary not in title:
        title = f"{seo_primary}：{title}"
    
    article = f"""# {title}

> 本文为传统文化学术研究，不涉及个人命运预测。

## 引言

{name}，{note}。在《{source}》中记载了其出生时间信息。今天我们就从{seo_primary}的角度，来看看这份珍贵的纪时记录。从现代学术视角看，这份纪时记录本身就是一个珍贵的文化标本——它告诉我们古人如何记录时间、理解时间。

## 什么是"四柱"？

古人用"年、月、日、时"四个时间维度来标记一个人的出生时刻，每个维度由一个天干+一个地支组成，共八个字，称为"四柱"。

{name}的纪时记录：
| 维度 | 干支 | 解读 |
|------|------|------|
| {' | '.join(parts)} |

这里的每一个干支符号，都是古人时间哲学的一部分。天干代表"天道"的运行节奏，地支代表"地道"的循环规律。

## 干支体系的文化内涵

### 天干：古人的十进制时间观

十干（甲、乙、丙、丁、戊、己、庚、辛、壬、癸）是古人观察自然现象后总结出的十种状态变化。

以{name}的日柱天干「{gans[2]}」为例：
- {tg_names.get(gans[2], gans[2])}
- 古人用它来描述{random.choice(['事物的生长状态','气候的变化特征','人的精神面貌'])}
- 这不是宿命论，而是古人对自然规律的归纳

### 地支：古人的十二进制空间观

十二地支（子、丑、寅、卯、辰、巳、午、未、申、酉、戌、亥）对应着一年中的十二个月、一天的十二个时辰。

    month_meanings = ["子月是冬至所在月","寅月是立春所在月","辰月是清明所在月","午月是夏至所在月","酉月是秋分所在月","亥月是冬至所在月"]
    
    title = f"从{name}的生辰看{random.choice(['古代纪时文化','宋明历法演变','传统时间哲学'])}"

## 古人如何理解时间？

这份纪时记录背后，是古人的一种思维方式：**他们认为时间是立体的**。

> 年有四季，月有朔望，日有昼夜，时有更点——时间不是一条线，而是一张网。

这就是为什么古人要在四个维度上同时记录时间。他们想捕捉的，是一个人在宇宙时空坐标系中的位置。

## 现代视角

我们今天看这些纪时记录，不需要把它神秘化。它本质上是：
1. **一套计时系统** — 古人版的"年月日时分秒"
2. **一套分类体系** — 古人版的"性格分析标签"
3. **一套文化符号** — 承载了古人的自然哲学观

## 结语

{name}的纪时记录让我们看到：**古人不是在算命，而是在用他们的方式理解世界**。

作为现代人，我们可以从这些文化遗产中汲取智慧，但不必拘泥于其原始的功能定位。了解传统文化，是为了更好地理解中国人的思维方式，而不是为了预测什么。

---

📚 参考文献
- {source}
- 《中国天文学史》
- 干支纪年法研究（学术论文）

*本文为传统文化学术研究，不涉及个人命运预测。*
{" ".join(seo_tags)}
"""
    return article.strip()

def generate_short_script(topic):
    """生成短视频脚本（60秒）"""
    scripts = {
        "六十甲子纳音": """【画面：古籍翻页特写，背景古风音乐】
	
很多人问我六十甲子纳音是什么。今天我们从学术角度，一分钟讲清楚。

纳音，是古人把六十个干支组合，每两个一组，配上一种"声音"。比如"甲子乙丑海中金"。

注意这个"海中金"——不是说你命里有金子。而是古人觉得：甲子、乙丑这两个组合，就像大海里的宝藏，深沉、丰富。

这是一种修辞，一种分类方法，不是算命工具。

古人用声音来分类事物，其实很有道理——世界上最早的科学分类，很多都跟声音有关。

所以，六十甲子纳音，本质上是古人的一种分类哲学。不是神秘学，是古代的分类学。

关注我，每天一个传统文化知识点。""",
        
        "天干地支由来": """【画面：板书书写天干地支】

你知道古人为什么用十天干、十二地支吗？

有人说是因为十个手指头。不对。

天干十，地支十二，最小公倍数是六十——这才是一个甲子。

古人发现：月亮绕地球一圈大约29.5天，一年354天。太阳回归年365天。这两个周期怎么对齐？

天干地支就是对这两个周期的数学处理。十天干记录太阳周期，十二地支记录月亮周期。两个叠加，六十一循环。

所以，干支本质上是中国古代的"阴阳合历"算法。

不是迷信，是天文学。

关注我，每天一个传统文化硬核知识。""",
        
        "二十四节气": """【画面：四季更替的动画】

二十四节气不是玄学，它是中国古代的天文学成就。

公元前104年，《太初历》正式把二十四节气纳入历法。比西方早了不知道多少年。

古人怎么分的？把太阳在黄道上的运行轨迹，分成24份。每一份15度，就是一个节气。

厉害在哪？——没有望远镜，没有计算机，靠的是土圭测影。立一根八尺的竿子，看影子长短变化，就能精确判断节气。

这不是迷信，这是科学。

所以下次有人说节气是封建迷信，你可以告诉他：二十四节气是中国古代的天文学，2016年已经列入联合国非遗了。

关注我，每天学一个传统文化冷知识。"""
    }
    
    return scripts.get(topic, scripts["二十四节气"])

def generate_wechat_moment(name, source, bazi=""):
    """生成朋友圈文案（含流量钩子）"""
    hooks = [
        f"📖 【今日案例】\n"
        f"研究了6千个命例，今天看到{name}的记录，来自《{source}》。\n"
        f"八字：{bazi}\n\n"
        f"古人不是算命，是在用干支记录时间。\n"
        f"这套系统用了几千年，背后是天文学+数学的智慧。\n\n"
        f"你觉得古人的思维方式跟现代人有什么不同？评论区聊聊👇\n"
        f"#国学文化 #古人智慧 #荣浩讲国学",
        
        f"🤔 八字到底准不准？\n\n"
        f"今天翻《{source}》，看到{name}的纪时记录。\n"
        f"八字：{bazi}\n\n"
        f"其实八字不是预测，它是古人的一种\"时间坐标\"——\n"
        f"用年、月、日、时四个维度，定位一个人出生的时空点。\n\n"
        f"与其说算命，不如说是在算\"时空位置\"。\n\n"
        f"你怎么看？👇\n"
        f"#传统文化 #国学 #荣浩讲国学",
        
        f"🔍 今天读到一个有意思的案例\n\n"
        f"人物：{name}\n"
        f"来源：《{source}》\n"
        f"八字：{bazi}\n\n"
        f"这个案例最吸引我的是——古人对时间的记录方式。\n"
        f"他们不满足于只记年、只记月，\n"
        f"而是把年月日时四个维度全记下来。\n\n"
        f"这种\"多维记录\"的思维，放到今天看，\n"
        f"其实就是数据思维——多一个维度，多一层信息。\n\n"
        f"老祖宗比我们想象的要聪明得多。\n\n"
        f"想看更多案例？关注我，每天一个真实命例👇\n"
        f"#传统文化 #古人智慧 #古籍研究",
        
        f"📚 古籍里的宝藏\n\n"
        f"《{source}》中记载了{name}的出生信息。\n"
        f"八字：{bazi}\n\n"
        f"这份记录的价值不在于\"算命运\"，\n"
        f"而在于它是古人的\"时间胶囊\"——\n"
        f"告诉我们几百年前的人是如何理解时间的。\n\n"
        f"读古籍，不是为了预测未来，\n"
        f"而是为了理解今天中国人的思维方式从何而来。\n\n"
        f"认同的点个赞👍\n"
        f"#古籍研究 #国学 #文化传承",
    ]
    return random.choice(hooks)

def output_article(content, fname):
    """保存内容到输出目录"""
    today = datetime.now().strftime("%Y%m%d")
    d = f"{OUTPUT_BASE}/guoxue/{today}"
    os.makedirs(d, exist_ok=True)
    path = f"{d}/{fname}"
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"  ✅ 已保存: {path}")
    return path

def output_short(content, fname):
    today = datetime.now().strftime("%Y%m%d")
    d = f"{OUTPUT_BASE}/shorts/{today}"
    os.makedirs(d, exist_ok=True)
    path = f"{d}/{fname}"
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"  ✅ 已保存: {path}")
    return path

def output_wechat(content, fname="moments.md"):
    today = datetime.now().strftime("%Y%m%d")
    d = f"{OUTPUT_BASE}/wechat/{today}"
    os.makedirs(d, exist_ok=True)
    path = f"{d}/{fname}"
    with open(path, "a", encoding="utf-8") as f:
        f.write(content + "\n\n---\n\n")
    print(f"  ✅ 已写入: {path}")
    return path

def daily_batch():
    """日更批次：3篇文章+3个脚本+3条朋友圈"""
    print(f"\n{'='*50}")
    print(f"📅 国学内容日更: {datetime.now().strftime('%Y-%m-%d')}")
    print(f"{'='*50}\n")
    
    idx = load_cases()
    
    # 01 公众号长文 × 3
    print("📝 [公众号长文]")
    count = 0
    for cat in ["古籍", "典籍", "历代"]:
        cases = [e for e in idx if cat.lower() in e.get("source","").lower() and e.get("name")]
        if cases:
            case = random.choice(cases)
            article = generate_article(case)
            fname = f"{count+1:02d}_{case['name']}_{datetime.now().strftime('%Y%m%d')}.md"
            output_article(article, fname)
            count += 1
    if count < 3:
        for _ in range(3-count):
            case = random.choice(idx)
            article = generate_article(case)
            fname = f"{count+1:02d}_{case.get('name','古籍')}_{datetime.now().strftime('%Y%m%d')}.md"
            output_article(article, fname)
            count += 1
    
    # 02 短视频脚本 × 3
    print("\n🎬 [短视频脚本]")
    topics = ["六十甲子纳音", "天干地支由来", "二十四节气"]
    for i, t in enumerate(topics):
        script = generate_short_script(t)
        fname = f"short_{i+1:02d}_{datetime.now().strftime('%Y%m%d')}.md"
        output_short(script, fname)
    
    # 03 朋友圈 × 3
    print("\n💬 [朋友圈]")
    wechat_content = f"## {datetime.now().strftime('%Y-%m-%d')} 朋友圈文案\n\n"
    for i in range(3):
        case = random.choice(idx)
        moment = generate_wechat_moment(case.get("name","古人"), case.get("source","古籍"), case.get("bazi",""))
        wechat_content += f"### 文案 {i+1}\n\n{moment}\n\n"
    output_wechat(wechat_content, "moments.md")
    
    print(f"\n{'='*50}")
    print(f"✅ 日更完成: {count}篇文章 + 3个脚本 + 3条朋友圈")
    print(f"{'='*50}")

def batch_quick():
    """快速生成：1篇文章+1个脚本+2条朋友圈"""
    idx = load_cases()
    
    print("📝 快速生成中...")
    
    # 一篇
    case = random.choice(idx)
    article = generate_article(case)
    fname = f"quick_{case.get('name','古籍')}_{datetime.now().strftime('%Y%m%d')}.md"
    output_article(article, fname)
    
    # 一个脚本
    script = generate_short_script("二十四节气")
    output_short(script, f"quick_short_{datetime.now().strftime('%Y%m%d')}.md")
    
    # 朋友圈
    wc = "## 快速内容\n\n"
    for _ in range(2):
        case = random.choice(idx)
        wc += generate_wechat_moment(case.get("name","古人"), case.get("source","古籍"), case.get("bazi","")) + "\n\n"
    output_wechat(wc, f"quick_moments_{datetime.now().strftime('%Y%m%d')}.md")
    
    print("\n✅ 快速生成完成")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--quick":
        batch_quick()
    else:
        daily_batch()
