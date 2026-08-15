#!/usr/bin/env python3
"""
每日图片采集脚本 (Cron版)
功能：
1. 创建以日期命名的图片目录
2. 检查图片索引状态
3. 输出统计信息

此脚本为无Agent模式（no_agent=true），直接输出结果到stdout
"""

import os
import json
from datetime import datetime

# 配置路径
COLLECT_DIR = "F:/风水/采集图片"
INDEX_FILE = "E:/课程/国学风水知识库/图片索引.json"

def count_images_in_dir(directory):
    """统计目录中的图片数量"""
    count = 0
    image_exts = ('.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp')
    if not os.path.exists(directory):
        return 0
    for root, dirs, files in os.walk(directory):
        # 跳过日期目录
        if root != directory:
            dirs[:] = []
            continue
        for f in files:
            if f.lower().endswith(image_exts):
                count += 1
    return count

def load_index_count():
    """加载索引并返回图片数量"""
    if os.path.exists(INDEX_FILE):
        try:
            with open(INDEX_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if isinstance(data, list):
                    return len(data)
                return len(data.get("images", []))
        except:
            pass
    return 0

def main():
    today = datetime.now().strftime("%Y-%m-%d")
    today_dir = os.path.join(COLLECT_DIR, today)
    
    # 创建今日目录
    os.makedirs(today_dir, exist_ok=True)
    
    # 统计信息
    today_count = count_images_in_dir(today_dir)
    index_count = load_index_count()
    
    # 输出结果
    print(f"[{today}] 图片采集状态")
    print(f"  今日目录: {today_dir}")
    print(f"  今日图片数: {today_count}")
    print(f"  索引总数: {index_count}")
    print(f"  状态: OK")
    
    return 0

if __name__ == "__main__":
    try:
        exit(main())
    except Exception as e:
        print(f"ERROR: {e}")
        exit(1)
