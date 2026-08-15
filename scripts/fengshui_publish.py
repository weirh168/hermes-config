#!/usr/bin/env python3
"""
风水知识库 A级文章 自动发布器
每天执行一次，按排期顺序发布下一篇
"""

import json
import os
import sys
import requests
from datetime import datetime
from pathlib import Path

# ===== 配置 =====
FSKB = Path("E:/课程/国学风水知识库/09_风水文章")
OUT = Path("C:/Users/P15/AppData/Local/hermes/profiles/mingli/cache/daily_articles")
TRACKING_FILE = Path("C:/Users/P15/AppData/Local/hermes/profiles/mingli/cache/fengshui_publish_track.json")

# 排期表
SCHEDULE = [
    {"file": "入户大门风水.md", "title": "入户大门风水：门朝开错方向，财运从你眼皮底下溜走", "platforms": ["公众号", "头条", "小红书"]},
    {"file": "客厅风水.md", "title": "客厅不是用来看电视的——你家最贵的明堂", "platforms": ["公众号", "头条", "小红书"]},
    {"file": "卧室风水.md", "title": "卧室风水：你每天躺的那个方向，决定了你醒来的状态", "platforms": ["公众号", "头条", "小红书"]},
    {"file": "厨房风水.md", "title": "厨房风水：灶台放错位置，全家跟着上火", "platforms": ["公众号", "头条", "小红书"]},
    {"file": "选房风水.md", "title": "选房风水：售楼小姐不会告诉你的6条铁律", "platforms": ["公众号", "头条", "小红书"]},
    {"file": "餐饮店风水.md", "title": "餐饮店风水：为什么隔壁那家天天排队，你家却冷冷清清", "platforms": ["公众号", "头条", "小红书"]},
    {"file": "找旺铺.md", "title": "如何找旺铺：一条街为什么左边比右边生意好", "platforms": ["公众号", "头条", "小红书"]},
    {"file": "办公室风水.md", "title": "办公室风水：座位摆对，老板主动给你加工资", "platforms": ["公众号", "头条", "小红书"]},
    {"file": "公司选址风水.md", "title": "公司选址风水：你的办公室选对了，公司就成功了一半", "platforms": ["公众号", "头条", "小红书"]},
    {"file": "大运流年_什么时候走运.md", "title": "大运流年：普通人怎么知道自己什么时候走运？", "platforms": ["公众号", "头条", "小红书"]},
    {"file": "自建房大门风水.md", "title": "自建房大门朝哪开？五个选址铁律让你少走十年弯路", "platforms": ["公众号", "头条"]},
    {"file": "寻龙诀.md", "title": "寻龙诀：风水师不会告诉你的四步寻龙法", "platforms": ["公众号", "头条"]},
    {"file": "水口重要性.md", "title": "水口：风水师看一块地，第一眼看的就是它", "platforms": ["公众号", "头条"]},
    {"file": "横龙结穴特点.md", "title": "横龙结穴：这种格局能出大地，但99%的人看不懂", "platforms": ["公众号", "头条"]},
    {"file": "葫芦地_形气篇.md", "title": "这种地形能调理身体？看完我信了", "platforms": ["小红书", "头条"]},
]


def get_next_index():
    """读取或创建追踪文件"""
    if TRACKING_FILE.exists():
        with open(TRACKING_FILE, 'r') as f:
            data = json.load(f)
        return data.get("next_index", 0)
    return 0


def save_tracking(index):
    """保存追踪状态"""
    TRACKING_FILE.parent.mkdir(parents=True, exist_ok=True)
    data = {"next_index": index, "last_updated": datetime.now().isoformat()}
    with open(TRACKING_FILE, 'w') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def publish_article(article):
    """发布一篇文章（生成JSON供后续流水线使用）"""
    today = datetime.now().strftime("%Y%m%d")
    
    # 读取文章
    path = FSKB / article["file"]
    if not path.exists():
        print(f"❌ 文件不存在: {path}")
        return False
    
    with open(path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    lines = content.strip().split('\n')
    title = lines[0].strip('# ')
    word_count = len(content)
    
    print(f"✅ 已读取: {article['file']} ({word_count}字)")
    
    # 保存JSON
    json_data = {
        "title": article["title"],
        "content": content,
        "source": f"09_风水文章/{article['file']}",
        "date": today,
        "platforms": article["platforms"],
    }
    
    json_path = OUT / f"fengshui_{today}.json"
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(json_data, f, ensure_ascii=False, indent=2)
    
    print(f"✅ JSON已保存: {json_path}")
    print(f"📱 目标平台: {', '.join(article['platforms'])}")
    print(f"📅 发布日期: {today}")
    
    return True


if __name__ == '__main__':
    next_idx = get_next_index()
    
    if next_idx >= len(SCHEDULE):
        print("🎉 所有文章已发布完毕！排期共 {} 篇".format(len(SCHEDULE)))
        sys.exit(0)
    
    article = SCHEDULE[next_idx]
    print(f"📋 风水知识库 · 自动发布")
    print(f"{'='*50}")
    print(f"📝 第 {next_idx+1}/{len(SCHEDULE)} 篇")
    print(f"📄 {article['file']}")
    print(f"🏷️ {article['title']}")
    print(f"{'='*50}")
    
    success = publish_article(article)
    
    if success:
        save_tracking(next_idx + 1)
        print(f"\n✅ 发布成功！下一篇: 第 {next_idx+2} 篇")
    else:
        print(f"\n❌ 发布失败")
        sys.exit(1)
