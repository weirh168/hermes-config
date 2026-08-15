#!/usr/bin/env python3
"""
Scrapling 定时采集脚本
每天6次，覆盖不同数据源
每次运行指定 slot (1-6)

用法:
  python scrapling_collect.py --slot=1   # 07:00 - 风水行业资讯
  python scrapling_collect.py --slot=2   # 09:00 - 酸菜竞品数据
  python scrapling_collect.py --slot=3   # 11:00 - 热搜热点
  python scrapling_collect.py --slot=4   # 14:00 - 知识库素材
  python scrapling_collect.py --slot=5   # 17:00 - 垂直数据采集
  python scrapling_collect.py --slot=6   # 20:00 - 行业日报
"""

import sys, json, os, time
from datetime import datetime
from pathlib import Path

# 引入 Scrapling
sys.path.insert(0, os.path.expanduser("~/.hermes/profiles/fengshui/home/.local/lib/python3.10/site-packages"))
from scrapling import Fetcher, StealthyFetcher
from scrapling.parser import Selector

# 采集配置
OUTPUT_DIR = "E:/课程/每日内容/scrapling_collect"
os.makedirs(OUTPUT_DIR, exist_ok=True)

SLOTS = {
    1: {
        "name": "风水行业资讯",
        "targets": [
            {"url": "https://www.baidu.com/s?wd=风水布局&rn=10", "type": "搜索", "keyword": "风水布局"},
            {"url": "https://www.baidu.com/s?wd=阳宅风水&rn=10", "type": "搜索", "keyword": "阳宅风水"},
        ]
    },
    2: {
        "name": "酸菜竞品数据",
        "targets": [
            {"url": "https://top.baidu.com/board?tab=realtime", "type": "热搜", "keyword": "食品"},
        ]
    },
    3: {
        "name": "热搜热点",
        "targets": [
            {"url": "https://www.zhihu.com/hot", "type": "热榜", "keyword": "综合"},
        ]
    },
    4: {
        "name": "知识库素材",
        "targets": [
            {"url": "https://www.baidu.com/s?wd=风水故事&rn=10", "type": "搜索", "keyword": "风水故事"},
            {"url": "https://www.baidu.com/s?wd=家居布局&rn=5", "type": "搜索", "keyword": "家居布局"},
        ]
    },
    5: {
        "name": "垂直数据采集",
        "targets": [
            {"url": "https://www.baidu.com/s?wd=厨房风水&rn=5", "type": "搜索", "keyword": "厨房风水"},
            {"url": "https://www.baidu.com/s?wd=办公室布局&rn=5", "type": "搜索", "keyword": "办公室布局"},
        ]
    },
    6: {
        "name": "行业日报素材",
        "targets": [
            {"url": "https://www.baidu.com/s?wd=今日热点&rn=10", "type": "搜索", "keyword": "今日热点"},
        ]
    }
}


def fetch_url(url, stealth=False, timeout=15):
    """抓取网页"""
    try:
        if stealth:
            f = StealthyFetcher()
        else:
            f = Fetcher()
        resp = f.get(url, timeout=timeout)
        return resp.body.decode('utf-8', errors='replace'), resp.status
    except Exception as e:
        return None, str(e)


def extract_links(html):
    """提取所有链接"""
    if not html or len(html.strip()) < 50:
        return []
    try:
        sel = Selector(content=html)
        links = sel.css("a[href]")
        results = []
        for link in links[:20]:
            href = link.attrib.get("href", "")
            text = link.text.strip() if link.text else ""
            if href and text and not href.startswith(("javascript:", "#", "mailto:")):
                results.append({"text": text[:80], "href": href[:200]})
        return results
    except Exception as e:
        print(f"      ⚠️ 提取链接失败: {str(e)[:50]}")
        return []


def extract_texts(html, css_selector):
    """提取指定选择器的文本"""
    if not html or len(html.strip()) < 50:
        return []
    try:
        sel = Selector(content=html)
        elements = sel.css(css_selector)
        return [el.text.strip() for el in elements if el.text]
    except Exception:
        return []


def run_slot(slot_num):
    """执行指定 slot 的采集"""
    slot = SLOTS.get(slot_num)
    if not slot:
        print(f"错误: 不存在 slot {slot_num}")
        return
    
    today = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    slot_name = slot["name"]
    
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Slot {slot_num}: {slot_name}")
    print(f"目标数: {len(slot['targets'])}")
    print("")
    
    all_results = []
    
    for i, target in enumerate(slot["targets"], 1):
        url = target["url"]
        keyword = target["keyword"]
        target_type = target["type"]
        
        print(f"  [{i}] {target_type}: {keyword}")
        print(f"      URL: {url[:80]}...")
        
        html, status = fetch_url(url)
        
        if html:
            # 提取链接
            links = extract_links(html)
            print(f"      ✅ 状态: {status}, 提取链接: {len(links)}")
            
            result = {
                "type": target_type,
                "keyword": keyword,
                "url": url,
                "status": status,
                "links": links[:15],
                "time": datetime.now().strftime("%H:%M:%S")
            }
            all_results.append(result)
        else:
            print(f"      ❌ 失败: {status}")
            all_results.append({
                "type": target_type,
                "keyword": keyword,
                "url": url,
                "status": status,
                "links": [],
                "time": datetime.now().strftime("%H:%M:%S")
            })
        
        time.sleep(1)  # 礼貌间隔
    
    # 保存结果
    filename = f"slot{slot_num}_{slot_name}_{today}.json"
    filepath = os.path.join(OUTPUT_DIR, filename)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump({
            "slot": slot_num,
            "name": slot_name,
            "time": today,
            "results": all_results,
            "total_links": sum(len(r["links"]) for r in all_results)
        }, f, ensure_ascii=False, indent=2)
    
    print(f"\n✅ 保存到: {filename}")
    print(f"   总链接数: {sum(len(r['links']) for r in all_results)}")


def list_slots():
    """列出所有 slot"""
    print("可用的采集 Slot:")
    for num, slot in sorted(SLOTS.items()):
        print(f"  Slot {num}: {slot['name']} ({len(slot['targets'])}个目标)")
    print(f"\n输出目录: {OUTPUT_DIR}")


# Slot 到小时的映射（供 Cron 自动检测）
SLOT_HOUR_MAP = {
    7: 1,   # 07:00 → Slot1 风水行业资讯
    9: 2,   # 09:00 → Slot2 酸菜竞品数据
    11: 3,  # 11:00 → Slot3 热搜热点
    14: 4,  # 14:00 → Slot4 知识库素材
    17: 5,  # 17:00 → Slot5 垂直数据采集
    20: 6,  # 20:00 → Slot6 行业日报
}

def auto_detect_slot():
    """根据当前小时自动判断应该运行哪个Slot"""
    current_hour = datetime.now().hour
    slot = SLOT_HOUR_MAP.get(current_hour)
    if slot:
        print(f"[auto-detect] 当前时间 {datetime.now().strftime('%H:%M')}, 自动选择 Slot {slot}")
    return slot

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description='Scrapling 定时采集')
    parser.add_argument('--slot', type=int, help='采集Slot编号 (1-6)')
    parser.add_argument('--list', action='store_true', help='列出所有Slot')
    args = parser.parse_args()
    
    if args.list:
        list_slots()
    elif args.slot:
        run_slot(args.slot)
    else:
        # Cron 模式: 自动根据时间检测Slot
        slot = auto_detect_slot()
        if slot:
            run_slot(slot)
        else:
            print(f"当前时间 {datetime.now().strftime('%H:%M')} 不在预定义的采集时段")
            print("可用时段: 07:00, 09:00, 11:00, 14:00, 17:00, 20:00")
