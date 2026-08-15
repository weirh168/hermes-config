#!/usr/bin/env python3
"""
酸菜内容质量门 — 自动评分 + 去重检查
用法:
  python sauerkraut-quality-gate.py              # 检查今日内容
  python sauerkraut-quality-gate.py --date YYYY-MM-DD
输出: 评分结果到 stdout + 标签索引记录
"""
import os, re, glob, json, sys
from datetime import datetime, timedelta

KB_DIR = "E:/课程/知识库"
DAILY_DIR = "E:/课程/每日内容"
today = datetime.now().strftime("%Y-%m-%d")

# 解析参数
if "--date" in sys.argv:
    idx = sys.argv.index("--date")
    today = sys.argv[idx + 1]

# ── 评分维度 ──
def score_hook(content):
    """Hook强度：开头是否3秒抓人"""
    first_100 = content[:100].strip()
    triggers = ["?", "！", "震惊", "千万别", "后悔", "原来", "为什么",
                "一招", "3秒", "1分钟", "学会", "告别", "别再", "警惕",
                "99%", "90%", "很多人都", "你是不是也", "我说"]
    score = 0
    for t in triggers:
        if t in first_100:
            score += 1.5
    # 数字开头加分
    if re.search(r'^[0-9]', first_100):
        score += 1
    # 问句加分
    if "?" in first_100[:50] or "？" in first_100[:50]:
        score += 1
    return min(10, score + 4)  # 基础分4


def score_depth(content):
    """洞察深度：是否有真实观点和具体案例"""
    indicators = ["比如", "例如", "案例", "有个朋友", "我之前", "我们店",
                  "实测", "试过", "对比", "数据", "统计", "调查",
                  "行业", "市场", "趋势", "增长", "下降"]
    score = 3  # 基础分
    for ind in indicators:
        if ind in content:
            score += 1
    # 数据加分
    nums = re.findall(r'\d+%|\d+倍|\d+万|\d+亿', content)
    score += min(3, len(nums))
    return min(10, score)


def score_platform(content, platform=""):
    """平台匹配度"""
    # 检查平台特定的元素
    platform_checks = {
        "抖音": ["口播", "镜头", "画面", "钩子", "秒", "bgm"],
        "快手": ["老铁", "双击", "关注", "实用", "接地气"],
        "小红书": ["姐妹", "分享", "种草", "好物", "推荐"],
        "公众号": ["关注", "转发", "在看", "深度", "分析"],
        "知乎": bool("谢邀" in content or "先说结论" in content or 
                 bool(re.search(r'第[一二三四五]', content))),
        "视频号": bool("品质" in content or "信任" in content or "故事" in content),
    }
    
    score = 4  # 基础分
    for plat, keywords in platform_checks.items():
        if isinstance(keywords, bool):
            if keywords:
                score += 2
        elif platform and plat in platform:
            for kw in keywords:
                if kw in content:
                    score += 1
    return min(10, score)


def score_cta(content):
    """转化潜力：CTA是否明确"""
    ctas = ["关注", "点赞", "收藏", "转发", "评论", "下单", "购买",
            "链接", "橱窗", "点击", "试试", "行动", "联系", "私信",
            "下方", "评论区", "小黄车", "购物车"]
    score = 2  # 基础分
    for cta in ctas:
        if cta in content[-500:]:  # 只查末尾500字
            score += 1.5
    return min(10, score)


def score_human(content):
    """去AI味：真人感检测"""
    ai_markers = ["在这个快节奏的时代", "值得注意的是", "不可否认",
                  "综上所述", "总而言之", "从某种角度来说",
                  "让我们", "本文将", "我们来", "让我们看看"]
    human_markers = ["说实话", "讲真", "我觉得", "我个人", "我试过",
                     "我朋友", "我们店", "之前有", "上次", "后来",
                     "结果", "没想到", "居然", "真的", "特别"]
    
    ai_score = 0
    for m in ai_markers:
        if m in content:
            ai_score -= 1  # AI味扣分
    
    human_score = 0
    for m in human_markers:
        if m in content:
            human_score += 1.5  # 真人感加分
    
    # 口语化表达加分
    spoken = re.findall(r'[啊呀哦嗯嘛呗了吧呢]', content[-300:])
    human_score += min(2, len(spoken) * 0.5)
    
    # 案例加分
    if re.search(r'我[的一个]?[朋友客户邻居亲戚]', content):
        human_score += 2
    
    return min(10, max(1, 5 + human_score + ai_score))  # 基础分5


# ── 去重检查 ──
def check_duplicates(content, days_back=7):
    """检查最近 days_back 天是否有重复主题"""
    # 提取核心关键词（3-5字中文词组）
    keywords = set(re.findall(r'[\u4e00-\u9fff]{3,5}', content[:300]))
    # 过滤停用词
    stopwords = {"的时候", "为什么", "怎么做", "怎么办", "怎么样",
                 "是不是", "可以说", "就是", "一个", "可以", "这个",
                 "那个", "什么", "所以", "不是", "没有", "我们", "你们"}
    keywords = keywords - stopwords
    
    # 搜索最近文件
    recent_files = []
    for i in range(days_back):
        d = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
        day_dir = f"{DAILY_DIR}/{d}"
        if os.path.isdir(day_dir):
            recent_files.extend(glob.glob(f"{day_dir}/*.md"))
    
    duplicates = []
    for fp in recent_files:
        try:
            with open(fp, "r", encoding="utf-8", errors="ignore") as f:
                text = f.read()[:1000]
            # 计算关键词重叠
            existing_kw = set(re.findall(r'[\u4e00-\u9fff]{3,5}', text[:300])) - stopwords
            overlap = keywords & existing_kw
            if len(overlap) >= 3:  # 3个以上关键词重叠判定为重复
                fname = os.path.basename(fp)
                duplicates.append((fname, overlap, len(overlap)))
        except:
            continue
    
    return duplicates


# ── 主流程 ──
def scan_and_score():
    """扫描今日生成内容，逐条评分"""
    results = []
    
    daily_path = f"{DAILY_DIR}/{today}"
    if not os.path.isdir(daily_path):
        print(f"⚠️ 今日尚未生成内容: {daily_path}")
        return results
    
    files = sorted(glob.glob(f"{daily_path}/*.md"))
    if not files:
        print(f"⚠️ 今日无MD文件")
        return results
    
    print(f"📊 质量门检测 | {today}")
    print(f"   扫描目录: {daily_path}")
    print(f"   文件数: {len(files)}")
    print()
    
    for fp in files:
        with open(fp, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
        
        fname = os.path.basename(fp)
        hook = score_hook(content)
        depth = score_depth(content)
        plat = score_platform(content, fname)
        cta = score_cta(content)
        human = score_human(content)
        avg = round((hook + depth + plat + cta + human) / 5, 1)
        
        # 去重检查
        dups = check_duplicates(content)
        
        results.append({
            "file": fname,
            "scores": {"Hook": hook, "深度": depth, "平台": plat, "CTA": cta, "真人感": human},
            "avg": avg,
            "duplicates": dups,
        })
        
        # 单条输出
        dup_warn = f" ⚠️ 重复: {len(dups)}条" if dups else ""
        status = "✅" if avg >= 7 else ("⚠️" if avg >= 5 else "❌")
        print(f"  {status} {fname} 均分{avg} [Hook{hook} 深度{depth} 平台{plat} CTA{cta} 真人{human}]{dup_warn}")
    
    # 汇总
    avg_all = round(sum(r["avg"] for r in results) / len(results), 1) if results else 0
    print()
    print(f"─── 汇总 ───")
    print(f"  平均分: {avg_all}")
    print(f"  通过(≥7): {sum(1 for r in results if r['avg'] >= 7)}/{len(results)}")
    print(f"  警告(5-7): {sum(1 for r in results if 5 <= r['avg'] < 7)}/{len(results)}")
    print(f"  不通过(<5): {sum(1 for r in results if r['avg'] < 5)}/{len(results)}")
    print(f"  主题重复: {sum(1 for r in results if r['duplicates'])}/{len(results)}")
    
    return results, avg_all


if __name__ == "__main__":
    results, avg = scan_and_score()
    
    # 输出结构化结果给Agent
    print()
    print("===QUALITY_GATE_RESULT===")
    if results:
        print(f"AVG_SCORE={avg}")
        print(f"PASS_COUNT={sum(1 for r in results if r['avg'] >= 7)}")
        print(f"TOTAL={len(results)}")
        print(f"OVERALL={'PASS' if avg >= 6 else 'WARN' if avg >= 4 else 'FAIL'}")
    else:
        print("NO_CONTENT")
