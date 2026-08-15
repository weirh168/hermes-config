#!/usr/bin/env python3
"""
每日短视频自动生产 (cron 入口) — AI 驱动版
1. AI 生成脚本（DeepSeek API）
2. 如果 AI 失败 → 预置内容兜底
3. 调用视频流水线
4. 推微信
"""
import sys, os, json, subprocess
from datetime import datetime

# ===== 预置兜底话题库 (AI 失败时使用) =====
FALLBACK = {
    "命理知识": {
        "titles": ["八字到底准不准？", "你的命里缺什么？", "从八字看性格", "什么是五行？", "日柱决定你的一生？"],
        "narrations": [
            "很多人问我，八字算命到底准不准？其实八字不是迷信，它是古人对自然规律的一种总结。每个人出生的那一刻，天地之间的气场就决定了你的先天禀赋。八字看的不是命运，而是性格的倾向、能量的分布。",
            "你的命里缺什么？金木水火土，每个人都有自己的能量密码。有人天生火旺，性格热情但容易急躁；有人水多，聪明灵活但缺乏定力。补足五行，不是改命，而是让人生更平衡。",
            "八字看性格，准确率有多高？我排过上千个命例，发现同一个日柱的人，性格确实有惊人的相似。比如庚金日主的人，天生刚毅果断；乙木日主的人，温柔善解人意。这不是玄学，是统计规律。",
            "五行不是金木水火土五个符号那么简单。木主生发，代表成长和创造力；火主炎上，代表热情和行动力；土主中和，代表稳定和包容；金主变革，代表决断和规则；水主润下，代表智慧和流动性。",
            "日柱是你八字的核心。它代表你这个人本身——你的性格、你的体质、你的思维方式。日柱的天干是你的外在表现，地支是你的内心世界。读懂日柱，就读懂了一半的自己。",
        ],
        "scenes": [
            "Chinese fortune telling ancient scroll traditional||Book of Changes Yin Yang symbol||Chinese astrology Ba Zi chart",
            "Five elements Chinese philosophy Wu Xing||Chinese wisdom tradition ancient||Yin Yang energy balance",
            "Chinese Ba Zi fortune teller reading||Yin Yang Tai Chi symbol calligraphy||Chinese traditional culture wisdom",
            "Chinese Five Elements metal wood water fire earth||Chinese philosophy nature elements||Traditional Chinese art ink painting",
            "Chinese astrology birth chart reading||Yin Yang philosophy balance||Traditional Chinese culture wisdom scroll",
        ]
    },
    "酸菜文化": {
        "titles": ["为什么东北人爱吃酸菜？", "酸菜的营养价值", "酸菜的前世今生", "零添加才是好酸菜", "酸菜怎么吃最香？"],
        "narrations": [
            "东北人的冬天，离不开一缸酸菜。过去冬天没有新鲜蔬菜，人们就把白菜腌起来，自然发酵产生的乳酸菌，不仅保存了蔬菜，还产生了独特的风味。一缸好酸菜，是一个家庭的底气。",
            "酸菜不仅仅是好吃，它的营养价值也相当高。自然发酵的酸菜富含乳酸菌和维生素C，对肠道健康非常有益。每天吃一点酸菜，就是给肠道补充益生菌。",
            "酸菜的历史可以追溯到三千年前。周朝的《诗经》里就有关于腌菜的记载。从北方的酸菜白肉，到南方的酸菜鱼，酸菜征服了整个中国的味蕾。",
            "什么样的酸菜才是好酸菜？第一，看配料表——只有白菜和盐。第二，看颜色——自然发酵的酸菜是金黄色。第三，闻味道——好的酸菜有自然的酸香。零添加才是回归本味。",
            "酸菜最好吃的做法：酸菜炖五花肉，肥而不腻。酸菜鱼，酸味中和鱼腥。酸菜炒粉条，简单快手却是最温暖的家常味道。",
        ],
        "scenes": [
            "traditional Chinese clay jar pickled cabbage sauerkraut||Chinese grandma making sauerkraut traditional kitchen||fermented vegetables winter food storage",
            "healthy fermented food sauerkraut nutrition||probiotic food Chinese cabbage fermentation||farmers market fresh vegetables healthy eating",
            "Chinese cuisine sauerkraut fish traditional dish||Sichuan pickled cabbage hot pot||Chinese food culture history ancient cooking",
            "natural organic pickled cabbage no additives||traditional food fermentation process artisan||healthy natural ingredients zero preservatives",
            "braised pork with sauerkraut Chinese home cooking||steaming hot sauerkraut fish appetizing food||Chinese noodle stir fry with vegetables comfort food",
        ]
    },
    "人生感悟": {
        "titles": ["人生就像腌酸菜", "慢下来，才能入味", "最苦的菜，最养人", "时间是最好的厨师", "简单就是高级"],
        "narrations": [
            "人生就像腌酸菜。刚入坛的时候又硬又生涩，但只要给它时间，在盐水中慢慢发酵，就会变得柔软、金黄、有味道。经历过的苦难不会白费，都会被时间发酵成智慧。",
            "酸菜为什么好吃？因为在坛子里待够了时间。有些事情快不得。感情要慢慢处，本事要慢慢练。急火快炒出不了味道。",
            "芥菜是最苦的菜，但腌成酸菜之后反而最美味。人生也是如此。当下觉得最苦最难的事，将来回头看，往往是你成长最快的时候。",
            "最好的酸菜不是加了多少调料，而是时间本身赋予了它味道。做人也一样，不需要花架子。简单的人，真诚的心，经历岁月沉淀就是最动人的味道。",
            "最高级的食材只需要最简单的烹饪。最高级的人生也只需要最简单的活法。像一坛好酸菜一样，安安静静发酵，不声不响有味道。",
        ],
        "scenes": [
            "philosophical metaphor pickled cabbage life lesson||Chinese wisdom patience fermentation time||life philosophy ancient Chinese proverb",
            "slow living patience fermentation Chinese wisdom||traditional craftsman patience time||zen philosophy simple living peace",
            "mustard greens bitter vegetable Chinese farming||hard work perseverance growth inspiration||Chinese countryside farmer hard life",
            "minimalist lifestyle simple living Chinese wisdom||zen aesthetic nature simple beauty||traditional Japanese wabi sabi aesthetic",
            "simple food cooking minimal ingredients||zen monk peaceful life meditation||Chinese tea ceremony simplicity elegance",
        ]
    }
}

DOMAINS = list(FALLBACK.keys())
TODAY = datetime.now().strftime("%Y-%m-%d")


def log(msg):
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}] {msg}")


def pick_domain(preferred=None):
    if preferred and preferred in DOMAINS:
        return preferred
    return DOMAINS[datetime.now().timetuple().tm_yday % len(DOMAINS)]


def ai_generate(domain):
    """调用 AI 生成脚本"""
    try:
        r = subprocess.run(
            [sys.executable, "C:/Users/P15/AppData/Local/hermes/scripts/ai-video-script.py", domain],
            capture_output=True, text=True, timeout=30
        )
        if r.returncode == 0 and r.stdout.strip():
            data = json.loads(r.stdout)
            if data.get("title") and data.get("narration") and data.get("scenes"):
                return data
    except Exception as e:
        log(f"  AI生成失败: {e}")
    return None


def fallback_script(domain):
    """预置内容兜底"""
    topic = FALLBACK[domain]
    idx = datetime.now().timetuple().tm_yday % len(topic["titles"])
    return {
        "title": topic["titles"][idx],
        "narration": topic["narrations"][idx],
        "scenes": topic["scenes"][idx],
        "domain": domain,
        "date": TODAY,
        "source": "fallback"
    }


def run_pipeline(title, narration, scenes, output_name):
    """调用视频流水线"""
    cmd = [
        sys.executable, "C:/Users/P15/AppData/Local/hermes/scripts/daily-video-pipeline.py",
        "--title", title,
        "--narration", narration,
        "--scenes", scenes,
        "--output", output_name,
    ]
    log(f"启动流水线...")
    
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    if r.returncode != 0:
        log(f"❌ 流水线失败: {r.stderr[:500]}")
        log(f"stdout: {r.stdout[:200]}")
        return None
    
    for line in r.stdout.split("\n"):
        if "🎉 完成:" in line:
            path = line.split("🎉 完成:")[-1].strip()
            log(f"✅ 视频生成: {path}")
            return path
    
    log("⚠️ 未找到完成标记")
    return "unknown"


if __name__ == "__main__":
    # 话题选择
    preferred = None
    for i, a in enumerate(sys.argv[1:]):
        if a == "--topic" and i + 1 < len(sys.argv) - 1:
            preferred = sys.argv[i + 2]
            break
        elif a in DOMAINS:
            preferred = a
            break
    
    domain = pick_domain(preferred)
    log(f"📅 {TODAY} 每日视频启动 | 领域: {domain}")
    
    # 1) AI 生成
    log("  🤖 AI 生成脚本中...")
    script = ai_generate(domain)
    
    # 2) 兜底
    if not script:
        log("  ⚠️ AI失败，使用预置内容")
        script = fallback_script(domain)
    
    log(f"  标题: {script['title']}")
    log(f"  配音: {len(script['narration'])}字")
    
    # 3) 运行流水线
    output_name = f"{domain}_{script.get('date', TODAY)}"
    video_path = run_pipeline(
        script["title"], script["narration"], script["scenes"], output_name
    )
    
    if video_path:
        log(f"🎬 今日视频完成 ✅")
    else:
        log(f"❌ 今日视频失败")
        sys.exit(1)
