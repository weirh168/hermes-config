#!/usr/bin/env python3
"""
头条文章自动生成脚本（每日7点执行）
按选题轮转排期，自动生成文章到C:/Users/P15/Desktop/浩说心语/
用法: python toutiao_daily_auto.py [YYYY-MM-DD]
"""
import sys
import json
from pathlib import Path
from datetime import datetime, timedelta
import subprocess

# 配置路径
DESKTOP_FOLDER = Path(r"C:/Users/P15/Desktop/浩说心语")
KB_PATH = Path(r"E:/课程/福运堂命理知识库/01_文案素材")
IMG_BASE = Path(r"E:/输出文章/图片")
PYTHON = r"C:/Users/P15/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe"

# 十大赛道（按轮转顺序）
TRACKS = [
    "中年失业",      # #1
    "负债逆袭",      # #2
    "婚姻危机",      # #3
    "子女焦虑",      # #4
    "父母养老",      # #5
    "职场内耗",      # #6
    "原生家庭",      # #7
    "健康危机",      # #8
    "漂泊孤独",      # #9
    "转型失败",      # #10
]

# 人设模板（每个赛道对应）
PERSONAS = {
    "中年失业": {"identity": "被裁程序员", "age": 35, "pain": "简历石沉大海"},
    "负债逆袭": {"identity": "前建材老板", "age": 38, "pain": "被催收逼到绝路"},
    "婚姻危机": {"identity": "留守妻子", "age": 33, "pain": "冷战三年快离婚"},
    "子女焦虑": {"identity": "陪读妈妈", "age": 40, "pain": "孩子成绩一落千丈"},
    "父母养老": {"identity": "异地打工者", "age": 36, "pain": "父亲住院无人照顾"},
    "职场内耗": {"identity": "讨好型员工", "age": 29, "pain": "不敢拒绝同事"},
    "原生家庭": {"identity": "被控制的孩子", "age": 27, "pain": "妈宝男/扶妹魔"},
    "健康危机": {"identity": "体检异常者", "age": 32, "pain": "查出结节不敢手术"},
    "漂泊孤独": {"identity": "北漂/沪漂", "age": 28, "pain": "出租屋独居三年"},
    "转型失败": {"identity": "辞职创业者", "age": 34, "pain": "副业亏光积蓄"},
}

# 金句模板
QUOTES = {
    "中年失业": "35岁不是终点，是把过去清零的开始。",
    "负债逆袭": "负债不是人格污点，是你和钱的契约出了问题，你可以重新学。",
    "婚姻危机": "婚姻不是避风港，是两个愿意一起扛风雨的人。",
    "子女焦虑": "孩子的成绩不是你的面子，是你们的共同成长。",
    "父母养老": "孝顺不是钱，是你在的时候。",
    "职场内耗": "拒绝不是得罪人，是给自己留底线。",
    "原生家庭": "你不是父母的延续，你是你自己的开始。",
    "健康危机": "体检报告不是判决书，是身体的求助信。",
    "漂泊孤独": "出租屋租不来归属感，但租得来重新开始的空间。",
    "转型失败": "失败不是终点，是把旧路砍断的提示。",
}

def get_today_tracks(today_str):
    """根据日期计算今日应写的赛道"""
    # 基准日期：2026-08-11是第1篇（中年失业）
    base_date = datetime(2026, 8, 11)
    today = datetime.strptime(today_str, "%Y-%m-%d")
    days_diff = (today - base_date).days
    if days_diff < 0:
        days_diff = 0
    track_idx = days_diff % len(TRACKS)
    return TRACKS[track_idx]

def load_existing_topics():
    """加载已有选题记录"""
    pool_file = KB_PATH / "热点选题池.json"
    if not pool_file.exists():
        return []
    try:
        with open(pool_file, encoding="utf-8") as f:
            data = json.load(f)
        return data.get("topics", [])
    except:
        return []

def check_article_exists(topic_name, date_str):
    """检查文章是否已生成"""
    expected_files = [
        DESKTOP_FOLDER / f"头条_{topic_name}_v3.md",
        DESKTOP_FOLDER / f"头条_{topic_name}_v3_最终版.docx",
    ]
    return any(f.exists() for f in expected_files)

def generate_article(topic_name, date_str):
    """生成文章（委托给marketing智能体）"""
    persona = PERSONAS.get(topic_name, PERSONAS["中年失业"])
    quote = QUOTES.get(topic_name, QUOTES["中年失业"])
    
    prompt = f"""生成一篇头条文章，要求：

【选题信息】
- 主题：{topic_name}（十大赛道第{TRACKS.index(topic_name)+1}名）
- 日期：{date_str}
- 人设：{persona['identity']}，{persona['age']}岁
- 核心痛点：{persona['pain']}
- 金句：{quote}

【v3标准格式要求】
1. 标题公式：自嘲身份+数字对比+出路
   示例：《35岁，我被裁后把自己卖给了外卖：从年薪30万到负债47万，头条是我的救命稻草》

2. 开头≥5个细节（时间/地点/金额/动作/原话）
3. 绝望段：连续失败铺垫，每段有数字
4. 情绪爆点：家人原话或孩子原话
5. 转机：第一篇爆款数据 + 2条评论区共鸣引语
6. 坚持过程：具体动作描写（瘦了几斤/跑了多少单等）
7. 金句：态度型，可截图（非道理型）
8. 结尾重复金句 + 互动提问

【文件输出】
- md源文：C:/Users/P15/Desktop/浩说心语/头条_{topic_name}_v3.md
- docx交付：C:/Users/P15/Desktop/浩说心语/头条_{topic_name}_v3_最终版.docx
- 配图目录：E:/输出文章/图片/{topic_name}_插图/插图1-3.jpg

【注意事项】
- 全文无markdown符号（去掉# **等）
- 配图3张：开头/中间/结尾
- 无印章无乱码无水印
- 1200-1500字

请直接生成文章，完成后输出：
✅ 文章已生成：头条_{topic_name}_v3.md
✅ 配图已生成：{topic_name}_插图/插图1-3.jpg
✅ docx已转换：头条_{topic_name}_v3_最终版.docx
"""
    
    # 调用marketing智能体
    result = subprocess.run(
        [r"C:/Users/P15/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe",
         "-c", f'''
import subprocess, sys
result = subprocess.run(
    ["hermes", "-p", "marketing", "chat", "-q", ''' + f'"""{prompt}"""' + '''],
    capture_output=True, text=True, timeout=300
)
print(result.stdout)
if result.returncode != 0:
    print("STDERR:", result.stderr, file=sys.stderr)
sys.exit(result.returncode)
'''
        ],
        capture_output=True, text=True, timeout=320,
        cwd=r"C:/Users/P15/AppData/Local/hermes"
    )
    
    return result.returncode == 0, result.stdout

def update_topic_pool(topic_name, date_str):
    """更新选题池"""
    pool_file = KB_PATH / "热点选题池.json"
    pool = []
    if pool_file.exists():
        try:
            with open(pool_file, encoding="utf-8") as f:
                pool = json.load(f).get("topics", [])
        except:
            pass
    
    # 添加今日记录
    pool.append({
        "date": date_str,
        "track": topic_name,
        "status": "generated",
        "created_at": datetime.now().isoformat()
    })
    
    with open(pool_file, "w", encoding="utf-8") as f:
        json.dump({"topics": pool}, f, ensure_ascii=False, indent=2)

def main():
    date_str = sys.argv[1] if len(sys.argv) > 1 else datetime.now().strftime("%Y-%m-%d")
    
    print(f"📅 开始生成 {date_str} 头条文章...")
    
    # 确保输出目录存在
    DESKTOP_FOLDER.mkdir(parents=True, exist_ok=True)
    
    # 确定今日赛道
    topic = get_today_tracks(date_str)
    print(f"🎯 今日选题：{topic}（#{TRACKS.index(topic)+1}）")
    
    # 检查是否已生成
    if check_article_exists(topic, date_str):
        print(f"⏭️  {topic} 文章已存在，跳过")
        return 0
    
    # 生成文章
    print(f"📝 生成文章...")
    success, output = generate_article(topic, date_str)
    
    if success:
        print(f"✅ 文章生成成功")
        print(output)
        update_topic_pool(topic, date_str)
        
        # 验证文件
        md_file = DESKTOP_FOLDER / f"头条_{topic}_v3.md"
        docx_file = DESKTOP_FOLDER / f"头条_{topic}_v3_最终版.docx"
        
        if md_file.exists() and docx_file.exists():
            print(f"✅ 验证通过")
            print(f"   MD: {md_file.name} ({md_file.stat().st_size} bytes)")
            print(f"   DOCX: {docx_file.name} ({docx_file.stat().st_size} bytes)")
        else:
            print(f"⚠️  文件缺失，请手动检查")
    else:
        print(f"❌ 文章生成失败")
        print(output)
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
