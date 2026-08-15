#!/usr/bin/env python3
"""
每日知识库微信日报
汇报: 图片标注进度 + 采集成果 + 待发布文章
"""
import json, os, subprocess
from datetime import datetime
from pathlib import Path

def count_indexed():
    idx = "E:/课程/国学风水知识库/图片索引.json"
    if os.path.exists(idx):
        with open(idx) as f:
            return len(json.load(f))
    return 0

def count_collected():
    today = datetime.now().strftime("%Y-%m-%d")
    d = f"F:/风水/采集图片/{today}"
    if os.path.exists(d):
        return len(list(Path(d).glob("*")))
    return 0

def count_pending():
    d = "E:/课程/待发布"
    if os.path.exists(d):
        return len(list(Path(d).glob("*.title")))
    return 0

def count_articles():
    d = "E:/课程/国学风水知识库"
    return len(list(Path(d).glob("*.md")))

def count_courses():
    d = "E:/课程/国学风水知识库/课程文字/许联斌形势精讲"
    if os.path.exists(d):
        return len(list(Path(d).glob("*.txt")))
    return 0

def get_trends():
    """获取风水热点(快速模式)"""
    skill = "C:/Users/P15/AppData/Local/hermes/profiles/fengshui/skills/last30days-cn/scripts/last30days.py"
    if not os.path.exists(skill):
        return "last30days-cn未安装"
    try:
        r = subprocess.run(
            ["python3", skill, "家居风水趋势", "--quick", "--emit", "compact"],
            capture_output=True, text=True, timeout=60, cwd=os.path.dirname(skill)
        )
        # Extract key findings
        lines = r.stdout.split('\n')
        findings = [l for l in lines if l.startswith('**') and '微博' not in l][:3]
        return '\n'.join(findings) if findings else "暂无热点"
    except:
        return "热点搜索失败"

def generate_report():
    today = datetime.now().strftime("%Y-%m-%d %H:%M")
    
    indexed = count_indexed()
    collected = count_collected()
    pending = count_pending()
    articles = count_articles()
    courses = count_courses()
    trends = get_trends()

    report = f"""📊 风水知识库日报 | {today}

━━━━━━━━━━━━━━━━━━━━
📈 今日数据
━━━━━━━━━━━━━━━━━━━━
• 图片标注: {indexed}/3802 ({indexed*100//3802}%)
• 今日采集: {collected} 张新图
• 原创文章: {articles} 篇
• 课程文字: {courses} 节已提取
• 待发布: {pending} 篇就绪

━━━━━━━━━━━━━━━━━━━━
🔥 今日热点
━━━━━━━━━━━━━━━━━━━━
{trends[:300]}

━━━━━━━━━━━━━━━━━━━━
📂 知识库路径
━━━━━━━━━━━━━━━━━━━━
文章: E:\\课程\\国学风水知识库\\
待发布: E:\\课程\\待发布\\
图片: F:\\风水\\
"""
    return report

if __name__ == "__main__":
    print(generate_report())
