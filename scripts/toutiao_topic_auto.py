#!/usr/bin/env python3
"""
头条热点自动采集与选题生成器
用法: python toutiao_topic_auto.py [今日日期 YYYY-MM-DD]
输出: E:/课程/福运堂命理知识库/01_文案素材/热点选题_{date}.md
"""
import sys
import os
from datetime import datetime, timedelta
from pathlib import Path

# 配置
KB_PATH = Path(r"E:/课程/福运堂命理知识库/01_文案素材")
OUTPUT_DIR = KB_PATH
TOPIC_POOL_FILE = KB_PATH / "热点选题池.json"

# 十大赛道定义
TRACKS = {
    "中年失业": {"keywords": ["35岁", "失业", "被裁", "中年", "找工作"], "pain": "职业危机"},
    "负债逆袭": {"keywords": ["负债", "欠债", "还钱", "翻身", "逆袭"], "pain": "经济压力"},
    "婚姻危机": {"keywords": ["离婚", "婚姻", "出轨", "冷战", "单亲"], "pain": "情感困境"},
    "子女焦虑": {"keywords": ["孩子", "教育", "学区房", "辅导", "作业"], "pain": "教育压力"},
    "父母养老": {"keywords": ["父母", "养老", "住院", "陪护", "子欲养"], "pain": "家庭责任"},
    "职场内耗": {"keywords": ["内耗", "被针对", "玻璃心", "讨好型", "职场"], "pain": "精神压力"},
    "原生家庭": {"keywords": ["原生家庭", "控制欲", "被否定", "讨好", "创伤"], "pain": "成长创伤"},
    "健康危机": {"keywords": ["生病", "查出", "大病", "陪护", "医院"], "pain": "生命威胁"},
    "漂泊孤独": {"keywords": ["打工人", "出租屋", "大城市", "孤独", "漂泊"], "pain": "归属感缺失"},
    "转型失败": {"keywords": ["创业失败", "副业", "亏钱", "转型", "止损"], "pain": "选择困境"},
}

# 情绪曲线定义
EMOTION_CURVE = ["绝望", "希望", "坚持", "升华"]

def get_today_str():
    return datetime.now().strftime("%Y-%m-%d")

def generate_topic_suggestion(date_str):
    """根据日期和当前热点生成选题建议"""
    weekday = datetime.strptime(date_str, "%Y-%m-%d").weekday()
    
    # 周一职场，周三家庭/情感，周五自我成长
    if weekday == 0:  # 周一
        track_pool = ["中年失业", "职场内耗", "转型失败"]
    elif weekday == 2:  # 周三
        track_pool = ["婚姻危机", "子女焦虑", "原生家庭"]
    elif weekday == 4:  # 周五
        track_pool = ["中年失业", "负债逆袭", "健康危机"]
    else:
        track_pool = list(TRACKS.keys())
    
    suggestions = []
    for track in track_pool[:3]:  # 取前3个
        keywords = TRACKS[track]["keywords"]
        pain = TRACKS[track]["pain"]
        suggestions.append({
            "track": track,
            "keywords": keywords,
            "pain_point": pain,
            "template": f"《{pain}中的普通人：我是如何{track.replace('失业', '翻身').replace('焦虑', '和解')}的》"
        })
    
    return suggestions

def load_topic_pool():
    """加载已有选题池"""
    if TOPIC_POOL_FILE.exists():
        try:
            import json
            return json.loads(TOPIC_POOL_FILE.read_text(encoding="utf-8"))
        except:
            return {"topics": [], "history": []}
    return {"topics": [], "history": []}

def save_topic_pool(pool):
    """保存选题池"""
    import json
    TOPIC_POOL_FILE.write_text(json.dumps(pool, ensure_ascii=False, indent=2), encoding="utf-8")

def main():
    date_str = sys.argv[1] if len(sys.argv) > 1 else get_today_str()
    
    print(f"📅 正在处理日期: {date_str}")
    
    # 生成选题建议
    suggestions = generate_topic_suggestion(date_str)
    
    # 加载历史
    pool = load_topic_pool()
    
    # 添加到今日
    day_entry = {
        "date": date_str,
        "suggestions": suggestions,
        "high_priority": suggestions[:1],  # 取第1个作为高优先级
        "collected_at": datetime.now().isoformat()
    }
    pool["topics"].append(day_entry)
    
    # 保存
    save_topic_pool(pool)
    
    # 输出报告
    output_file = OUTPUT_DIR / f"热点选题_{date_str}.md"
    content = f"""# 热点选题建议 — {date_str}

> 自动生成时间：{datetime.now().strftime("%Y-%m-%d %H:%M")}
> 来源：头条选题自动采集系统

---

## 今日推荐选题

"""
    
    for i, s in enumerate(suggestions, 1):
        priority = "🔴 高" if i == 1 else "🟡 中"
        content += f"""### {priority} 选题 {i}：{s['track']}

- **赛道**：{s['track']}
- **核心痛点**：{s['pain_point']}
- **关键词**：{', '.join(s['keywords'][:3])}
- **标题模板**：{s['template']}
- **情绪曲线**：{' → '.join(EMOTION_CURVE)}

**建议展开**：
1. 开头：具体场景 + ≥5个数字细节
2. 绝望段：连续失败铺垫
3. 转机：第一篇爆款 + 评论区共鸣（2条）
4. 金句：态度型，可截图
5. 结尾：重复金句 + 互动提问

---

"""
    
    content += f"""## 本周发布计划

| 日期 | 星期 | 选题 | 赛道 |
|:----:|:----:|------|------|
| {get_next_day_str(date_str, 0)} | 一 | TZ-001 | {suggestions[0]['track'] if len(suggestions) > 0 else '-'} |
| {get_next_day_str(date_str, 2)} | 三 | TZ-002 | {suggestions[1]['track'] if len(suggestions) > 1 else '-'} |
| {get_next_day_str(date_str, 4)} | 五 | TZ-003 | {suggestions[2]['track'] if len(suggestions) > 2 else '-'} |

---

## 执行清单

- [ ] 确认今日选题方向
- [ ] 填充具体细节（时间/地点/金额/原话）
- [ ] 生成配图（3张摄影级实景图）
- [ ] 转docx交付
- [ ] 头条发布

---

*由 toutiao_topic_auto.py 自动生成*
"""
    
    output_file.write_text(content, encoding="utf-8")
    print(f"✅ 已生成: {output_file}")
    
    # 同时更新每日采集表
    update_daily_template(date_str, suggestions)

def get_next_day_str(base_str, days_offset):
    base = datetime.strptime(base_str, "%Y-%m-%d")
    next_day = base + timedelta(days=days_offset)
    return next_day.strftime("%Y-%m-%d")

def update_daily_template(date_str, suggestions):
    """更新每日采集表"""
    template_file = KB_PATH / "头条选题每日采集表.md"
    if not template_file.exists():
        return
    
    # 读取模板，替换占位符
    content = template_file.read_text(encoding="utf-8")
    content = content.replace("__年__月__日 星期__", f"{date_str}")
    
    # 添加今日选题到高优先级区
    topic_list = []
    for i, s in enumerate(suggestions[:3], 1):
        topic_list.append(f"| TZ-{i:03d} | {s['template']} | {s['track']} | 绝望→希望→坚持→升华 | 1200 | □待写 |")
    
    high_priority_section = """### 3.1 高优先级（立即写）

| 编号 | 标题 | 赛道 | 人设 | 情绪曲线 | 预计字数 | 状态 |
|:----:|------|------|------|---------|:--------:|:----:|
""" + "\n".join(topic_list)
    
    # 替换占位内容
    content = content.split("### 3.1 高优先级（立即写）")[0] + high_priority_section + "\n\n" + content.split("### 3.1 高优先级（立即写）")[1] if "### 3.1 高优先级（立即写）" in content else content
    
    template_file.write_text(content, encoding="utf-8")
    print(f"✅ 已更新每日采集表")

if __name__ == "__main__":
    main()
