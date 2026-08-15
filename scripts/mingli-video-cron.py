#!/usr/bin/env python3
"""
命理短视频自动化生产 (cron 入口)
从 case_index.json 轮换选题 → AI生成脚本 → 流水线渲染 → 推微信

用法:
  python mingli-video-cron.py                    # 自动选题
  python mingli-video-cron.py --case-id 1234     # 指定案例
  python mingli-video-cron.py --dry-run          # 仅看选题不渲染
"""
import sys, os, json, subprocess, random
from datetime import datetime

SCRIPTS = "C:/Users/P15/AppData/Local/hermes/scripts"
INDEX_PATH = f"{SCRIPTS}/case_index.json"
PIPELINE = f"{SCRIPTS}/daily-video-pipeline.py"
TODAY = datetime.now().strftime("%Y-%m-%d")

DOMAINS = ["古籍经典", "帝王名人", "网络反馈", "现当代名人"]

def log(msg):
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")

def pick_case(day_offset=0):
    """从案例索引中选当天的选题"""
    idx = json.load(open(INDEX_PATH, encoding="utf-8"))
    log(f"案例库总计: {len(idx)} 条")
    
    # 过滤掉太短的name（纯占位符跳过）
    candidates = [c for c in idx if len(c.get("name", "")) >= 1 and c.get("bazi")]
    log(f"可用案例: {len(candidates)} 条")
    
    if not candidates:
        return None
    
    # 按日期轮换（确保每天不同）
    seed = datetime.now().timetuple().tm_yday + day_offset
    rng = random.Random(seed)
    rng.shuffle(candidates)
    
    # 优先选有真人姓名且有详实来源的
    named = [c for c in candidates if len(c.get("name", "")) > 1 and "×" not in c.get("name", "")]
    if named:
        case = rng.choice(named[:50])  # 从真人姓名中选
    else:
        case = candidates[seed % len(candidates)]
    
    return case

def generate_script(case):
    """基于命例生成短视频脚本"""
    bazi = case.get("bazi", "")
    name = case.get("name", "")
    source = case.get("source", "")
    rizhu = bazi.split()[2][0] if bazi else "?"
    
    # 年份推断
    tg_map = {"甲": 4, "乙": 5, "丙": 6, "丁": 7, "戊": 8,
              "己": 9, "庚": 0, "辛": 1, "壬": 2, "癸": 3}
    year_gan = bazi[0] if bazi else ""
    last_digit = tg_map.get(year_gan, "?")
    
    log(f"选题: {name} | {bazi} | {source}")
    
    # 构建命理解读文案
    title = f"{name}的八字"
    if len(name) > 6:
        title = f"古人{name[:4]}的命"
    
    if "×" in name:
        title = f"这个八字{rizhu}日主"
    
    narration = (
        f"今天看一个真实命例。{name}，八字是{bazi}。"
        f"日主{rizhu}，从这个八字能看出什么？"
        f"这个案例收录于{source}，是经过验证的真实案例。"
        f"八字不是玄学，是古人对人生规律的总结。"
        f"关注我，每天一个真实命例，带你读懂八字。"
    )
    
    # 场景词（Pexels搜索用）
    scenes_map = {
        "古籍经典": "ancient Chinese book scroll Ba Zi||Chinese calligraphy ink brush tradition||Yin Yang Tai Chi philosophy",
        "帝王名人": "Chinese emperor portrait ancient||Chinese history ancient palace||Chinese astrology fate prediction",
        "网络反馈": "Chinese fortune telling consultation||Chinese tea ceremony wisdom||modern Chinese life philosophy",
        "现当代名人": "Chinese celebrity portrait photography||modern lifestyle Chinese culture||wisdom quotes inspiration",
    }
    domain_key = "古籍经典"
    for d in DOMAINS:
        if d in source:
            domain_key = d
            break
    
    # 如果是v2采集的标签
    if source and ("反馈" in source or "论坛" in source or "贴吧" in source):
        domain_key = "网络反馈"
    
    scenes = scenes_map.get(domain_key, scenes_map["古籍经典"])
    
    return {
        "title": title,
        "narration": narration,
        "scenes": scenes,
        "domain": "命理",
        "date": TODAY,
        "source": "mingli_case",
        "case_id": case.get("id", 0),
        "bazi": bazi,
        "name": name,
    }

def run_pipeline(script, output_name):
    """调视频流水线渲染"""
    cmd = [
        sys.executable, PIPELINE,
        "--title", script["title"],
        "--narration", script["narration"],
        "--scenes", script["scenes"],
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
    return None

def main():
    dry_run = "--dry-run" in sys.argv
    case_id = None
    for i, a in enumerate(sys.argv[1:]):
        if a == "--case-id" and i + 1 < len(sys.argv) - 1:
            case_id = int(sys.argv[i + 2])
    
    # 选题
    if case_id:
        idx = json.load(open(INDEX_PATH, encoding="utf-8"))
        case = next((c for c in idx if c.get("id") == case_id), None)
        if not case:
            log(f"❌ 未找到案例 id={case_id}")
            sys.exit(1)
        log(f"指定案例: id={case_id}")
    else:
        case = pick_case()
    
    if not case:
        log("❌ 无可用案例")
        sys.exit(1)
    
    # 生成脚本
    script = generate_script(case)
    log(f"📝 标题: {script['title']}")
    log(f"📝 配音: {len(script['narration'])}字")
    
    if dry_run:
        print(json.dumps(script, ensure_ascii=False, indent=2))
        log("🏁 Dry-run 模式，不渲染")
        return
    
    # 渲染
    output_name = f"命理案例_{script.get('case_id',0)}_{TODAY}"
    video_path = run_pipeline(script, output_name)
    
    if video_path:
        log(f"🎬 今日命理视频完成 ✅")
    else:
        log(f"❌ 今日命理视频失败")
        sys.exit(1)

if __name__ == "__main__":
    main()
