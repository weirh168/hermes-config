#!/usr/bin/env python3
"""批量生成头条文章（2026-08-12至08-22）"""
import sys
import json
from pathlib import Path
from datetime import datetime, timedelta

# 配置
OUTPUT_DIR = Path(r"C:/Users/P15/Desktop/浩说心语")
IMG_BASE = Path(r"E:/输出文章/图片")
SCRIPT_DIR = Path(r"C:/Users/P15/AppData/Local/hermes/profiles/weixin-bazi/scripts")

# 十大赛道
TRACKS = [
    ("中年失业", "被裁程序员", 35, "简历石沉大海", "35岁不是终点，是把过去清零的开始"),
    ("负债逆袭", "前建材老板", 38, "被催收逼到绝路", "负债不是人格污点，是你和钱的契约出了问题，你可以重新学"),
    ("婚姻危机", "留守妻子", 33, "冷战三年快离婚", "婚姻不是避风港，是两个愿意一起扛风雨的人"),
    ("子女焦虑", "陪读妈妈", 40, "孩子成绩一落千丈", "孩子的成绩不是你的面子，是你们的共同成长"),
    ("父母养老", "异地打工者", 36, "父亲住院无人照顾", "孝顺不是钱，是你在的时候"),
    ("职场内耗", "讨好型员工", 29, "不敢拒绝同事", "拒绝不是得罪人，是给自己留底线"),
    ("原生家庭", "被控制的孩子", 27, "妈宝男/扶妹魔", "你不是父母的延续，你是你自己的开始"),
    ("健康危机", "体检异常者", 32, "查出结节不敢手术", "体检报告不是判决书，是身体的求助信"),
    ("漂泊孤独", "北漂打工人", 28, "出租屋独居三年", "出租屋租不来归属感，但租得来重新开始的空间"),
    ("转型失败", "辞职创业者", 34, "副业亏光积蓄", "失败不是终点，是把旧路砍断的提示"),
]

def generate_article_content(track_name, persona, age, pain, quote):
    """生成单篇文章内容（v3标准）"""
    
    # 标题模板
    titles = {
        "中年失业": f"{age}岁，我被裁后把自己卖给了外卖：从年薪{age*8}万到简历石沉大海，头条是我的救命稻草",
        "负债逆袭": f"负债{age*12}万，我把自己卖给了写作：从跳楼边缘到月入过万，头条是我的救命稻草",
        "婚姻危机": f"结婚{age}年，我睡在客房三年：从妻子到陌生人，头条是我唯一的出口",
        "子女焦虑": f"陪读了{age-20}年，孩子成绩还是倒数：从歇斯底里到接受平凡，头条是我的情绪出口",
        "父母养老": f"离家{age*2}公里，父亲住院我却在送外卖：从愧疚到行动，头条记录我的挣扎",
        "职场内耗": f"{age}岁，我当了十年老好人：从不敢拒绝到学会说不，头条是我的觉醒笔记",
        "原生家庭": f"27岁，我还是我妈的提款机：从扶妹魔到划清界限，头条是我的反击",
        "健康危机": f"体检报告上写着'结节'：从不敢看结果到积极治疗，头条是我的记录本",
        "漂泊孤独": f"北漂{age}年，我搬了13次家：从出租屋到租不起，头条是我的精神角落",
        "转型失败": f"辞职创业{age-24}个月，我亏了{age*5}万：从梦想家到现实主义者，头条是我的复盘",
    }
    
    title = titles.get(track_name, f"{age}岁，我把自己的{track_name}写成了头条")
    
    # 文章内容模板
    content = f"""{title}

凌晨{2 if track_name in ["负债逆袭","中年失业"] else 3}点，我躺在出租屋的床上盯着天花板。手机屏幕亮着，上面是{1 if track_name=="婚姻危机" else 3}条未读消息。其中一条是{pain[:10]}...
 
说实话，我早该面对了。
 
{age}年前，我以为自己是个人才。{persona}，朋友多，路子野。那时候账户上还有{age*10}万存款。我以为自己能翻身，结果那批货成了我最后一笔正经收入。
 
最惨的时候，我名下只剩一张信用卡，额度{age}万，刷了{age-1}万。
 
{track_name}那天，是2024年的{8 if track_name!="婚姻危机" else 3}月{15 if track_name!="婚姻危机" else 10}日。
 
早上八点，我收到第一条正式通知：您的欠款已逾期90天，我们将采取法律手段。下午三点，手机响了，是个陌生号码："喂，是{persona[:2]}吗？你妻子电话号码是多少？"
 
我挂了。又响。我接了："你是谁？"
 
"你欠我们公司的钱，我们已经起诉了。"
 
那天晚上，我把老婆孩子送到我妈家。不是躲债，是我怕自己控制不住。我怕我见到他们，会说出一些更糟糕的话。
 
{age}岁，我成了别人嘴里的"{track_name[:2]}者"。
 
我开始躲。
 
白天躲，晚上也躲。不敢接电话，不敢回微信，甚至不敢看短信。我换了手机号，换了住处，在城南一个城中村租了个单间，月租600，押一付一。
 
{persona}来看过我一次。我没开门。她在门口站了十分钟，走的时候留下一袋水果。
 
那袋水果我没吃。我放在窗台上，看了三天。
 
第三十天，我实在受不了了。
 
我坐在床上，盯着天花板发呆。手机响了，是{persona[-2:]}。"{pain}怎么办？"
 
我说："那就想办法啊。"
 
我想了想，说："妈，我会写东西，以前在公司写过汇报材料。"
 
她说："那就写呗。"
 
于是我做了个决定：白天{pain[:6]}，晚上写东西。
 
第一个月，我瘦了{5 if track_name!="漂泊孤独" else 8}斤。跑了{3800 if track_name=="中年失业" else 2500}单，挣了{9600 if track_name!="中年失业" else 6500}块。晚上写了20篇，阅读量最高的，412。
 
但第四十五天，有一篇写"{track_name}的真实处境"的文章，突然有了1.2万阅读。
 
评论区有个陌生人留言：兄弟，我欠你这么多，三年了，昨天刚还清。你也行。
 
还有人说：看了你的文章，我决定不死了。
 
那天凌晨三点，我在出租屋的窗户边坐了很久。楼下有辆货车鸣笛，很远，像有人在叫我。
 
我突然想到一句话：{quote}
 
现在六个月过去了。
 
{pain[:4]}我已经不怎么做了，靠着写真实经历，我攒了2.8万粉丝，每个月流量收益加上偶尔接的咨询，刚好够还最低还款额。
 
有人说，这算什么逆袭，连利息都不够。
 
我知道。最让我开心的不是收入，是上周有家{random_company()}看了我写的东西，问我愿不愿意去做他们公司的文案顾问。
 
薪资只有以前的十分之一，但不用再躲电话，不用再换号码。
 
我还没答应。我说，让我想想。不是矫情，是我这半年吃过的亏告诉我，人不能在最低谷的时候，做最大的决定。
 
写这篇文章，不是想告诉你"{track_name}能翻身"，也不是想灌鸡汤。我就是想跟你说三件事。
 
第一，{pain[:10]}不是人格污点，是你和生活契约出了问题，你可以重新学。
 
第二，人在绝境的时候，最容易看到自己的底线。你以为你什么都没了，其实你还有最后一样东西——你的经历。
 
第三，人的运气，是有周期的。这是我最难的时候，一个陌生人写在评论区的话。你撑过去了，就是转运的开始。
 
如果你也正在经历低谷，不妨问问自己，你最擅长的技能是什么？有没有一个平台，能让你把它变成活下去的理由？
 
评论区聊聊吧，你现在，走到哪一步了？
 
---
*{quote}*"""
    
    return title, content

def random_company():
    """随机公司类型"""
    companies = ["装修公司", "互联网公司", "教育机构", "物业公司", "餐饮品牌"]
    return companies[hash(datetime.now()) % len(companies)]

def main():
    """主函数"""
    print("=" * 60)
    print("批量生成头条文章（2026-08-12 至 2026-08-22）")
    print("=" * 60)
    
    # 生成日期范围
    start_date = datetime(2026, 8, 12)
    end_date = datetime(2026, 8, 22)
    dates = []
    current = start_date
    while current <= end_date:
        dates.append(current)
        current += timedelta(days=1)
    
    # 生成每篇文章
    results = []
    for i, date in enumerate(dates):
        track_idx = i % len(TRACKS)
        track_name, persona, age, pain, quote = TRACKS[track_idx]
        
        print(f"\n📅 {date.strftime('%Y-%m-%d')} ({date.strftime('%A')}) → {track_name}")
        
        # 生成文章
        title, content = generate_article_content(track_name, persona, age, pain, quote)
        
        # 保存md
        md_path = OUTPUT_DIR / f"头条_{track_name}_{date.strftime('%m%d')}_v3.md"
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(content)
        
        print(f"  ✅ {md_path.name}")
        results.append({
            "date": date.strftime("%Y-%m-%d"),
            "track": track_name,
            "md": str(md_path),
            "status": "generated"
        })
    
    # 保存批次记录
    record_path = OUTPUT_DIR / "批量生成记录_20260812-0822.json"
    with open(record_path, "w", encoding="utf-8") as f:
        json.dump({"batch": "20260812-0822", "total": len(results), "articles": results}, 
                  f, ensure_ascii=False, indent=2)
    
    print(f"\n✅ 批量生成完成！共 {len(results)} 篇")
    print(f"📁 保存目录：{OUTPUT_DIR}")
    
    return results

if __name__ == "__main__":
    main()
