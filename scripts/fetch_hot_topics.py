#!/usr/bin/env python3
"""获取今日热点热搜（微博/头条/百度），输出与职场/心理/民生相关的热点
用于头条文章蹭热点选题
"""
import json
import re
import urllib.request

# 关键词过滤器：与职场/心理/民生/人生相关才输出
RELEVANT_KW = [
    '职场', '工作', '裁员', '失业', '求职', '加班', '工资', '晋升', '老板', '同事', '饭碗', '行业', 'AI', '人工智能',
    '35岁', '中年', '老年', '退休', '养老', '独居', '寂寞', '婚', '恋', '感情', '离婚', '家庭',
    '焦虑', '抑郁', '失眠', '心理', '压力', '内卷', '躺平', '迷茫', '人生',
    '存钱', '买房', '房贷', '消费', '物价', '高考', '毕业', '教育', '孩子',
    '运势', '命运', '生肖', '健康', '疾病', '养生', '节气', '立秋', '秋',
]

def fetch_json(url, headers=None):
    req = urllib.request.Request(url, headers=headers or {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    })
    with urllib.request.urlopen(req, timeout=10) as resp:
        return resp.read().decode('utf-8', errors='ignore')

def get_weibo_hot():
    """微博热搜（备用接口）"""
    try:
        data = json.loads(fetch_json(
            'https://weibo.com/ajax/side/hotSearch',
            headers={'User-Agent': 'Mozilla/5.0', 'Referer': 'https://weibo.com/'}
        ))
        items = data.get('data', {}).get('realtime', [])
        return [i.get('word', '') for i in items[:30]]
    except Exception as e:
        return []

def get_toutiao_hot():
    """头条热榜"""
    try:
        text = fetch_json(
            'https://www.toutiao.com/hot-event/hot-board/?origin=toutiao_pc'
        )
        data = json.loads(text)
        items = data.get('data', [])
        return [i.get('Title', '') for i in items[:30]]
    except Exception as e:
        return []

def get_baidu_hot():
    """百度热搜"""
    try:
        text = fetch_json('https://top.baidu.com/api/board?platform=wise&tab=realtime')
        data = json.loads(text)
        items = data.get('data', {}).get('cards', [{}])[0].get('content', [])
        return [i.get('word', '') for i in items[:30]]
    except Exception as e:
        return []

def main():
    print("🔥 今日热点热搜采集...")
    all_hot = []
    sources = {'微博': get_weibo_hot(), '头条': get_toutiao_hot(), '百度': get_baidu_hot()}
    for name, items in sources.items():
        print(f"  {name}: 抓到{len(items)}条")
        all_hot.extend(items)

    # 过滤相关热点
    relevant = []
    for item in all_hot:
        if any(kw in item for kw in RELEVANT_KW):
            if item not in relevant:
                relevant.append(item)

    print(f"\n📌 与职场/心理/民生相关热点（{len(relevant)}条）：")
    for i, item in enumerate(relevant[:12], 1):
        print(f"  {i}. {item}")

    if not relevant:
        print("  (无强相关热点，可用真人故事开头)")

if __name__ == '__main__':
    main()
