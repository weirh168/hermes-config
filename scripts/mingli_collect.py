#!/usr/bin/env python3
"""命理知识采集 v4 — 共享引擎(Bing搜索) + 开源古籍"""
import os, sys, re, time
from datetime import datetime

sys.path.insert(0, "C:/Users/P15/AppData/Local/hermes/scripts")
from search_bridge import search_bing, search_site

KB = "E:/课程/命理知识库/古籍"
os.makedirs(KB, exist_ok=True)

TOPICS = [
    ("八字命理基础", "八字入门 子平八字 八字排盘"),
    ("天干地支", "十天干 十二地支 地支藏干"),
    ("五行生克", "五行相生相克 五行属性"),
    ("十神详解", "正官七杀 正印偏印 食神伤官"),
    ("命理格局", "八字格局 从格 化气格"),
    ("大运流年", "大运排法 流年断法 岁运并临"),
    ("命理经典", "渊海子平 滴天髓 三命通会"),
    ("姓名学基础", "五格剖象 三才配置 姓名笔画"),
    ("日课择日", "择日方法 黄道吉日 二十八宿"),
]

# 通过Bing搜索替代直连（天涯/龙隐直连DNS不通）
BING_SITES = [
    ("天涯命理", "tianya.cn", "八字命理"),
    ("龙隐网", "86y.org", "八字案例分析"),
    ("周易天地", "zyy120.com", "八字命理"),
    ("国学大师", "guoxuedashi.com", "八字"),
    ("汉典古籍", "zdic.net", "天干地支"),
]

def main():
    print(f"🔮 命理知识采集 v4 - {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    total = 0
    
    # 方案A: Bing直接搜命理主题
    print("\n📡 方案A: Bing主题搜索")
    for topic, keywords in TOPICS:
        texts = search_bing(keywords.split()[0])
        if texts:
            content = "\n\n".join(list(dict.fromkeys(texts))[:25])
            if len(content) > 300:
                safe = re.sub(r'[\\/:*?"<>|]', '_', topic)
                path = os.path.join(KB, f"{safe}.md")
                with open(path, "w", encoding="utf-8") as f:
                    f.write(f"# {topic}\n\n> 采集: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n{content}\n")
                print(f"  ✅ {topic}: {len(content)}字")
                total += 1
        time.sleep(1)
    
    # 方案B: 通过Bing搜特定站点内容
    print("\n📡 方案B: 站点内容采集(通过Bing)")
    from search_bridge import search_bing, search_site
    for label, site, kw in BING_SITES:
        texts = search_site(site, kw)
        if texts:
            content = "\n\n".join(list(dict.fromkeys(texts))[:20])
            if len(content) > 300:
                path = os.path.join(KB, f"{datetime.now().strftime('%Y-%m-%d')}_{label}.md")
                with open(path, "w", encoding="utf-8") as f:
                    f.write(f"# {label}\n\n> 来源: Bing site:{site}\n\n{content}\n")
                print(f"  ✅ {label}: {len(content)}字")
                total += 1
        time.sleep(1)
    
    print(f"\n✅ 完成: {total} 篇 | 知识库: {KB}")

if __name__ == "__main__":
    main()
