#!/usr/bin/env python3
"""酸菜视频素材灵感采集 — 改用Bing搜索爬虫"""
import os
from datetime import datetime

today = datetime.now().strftime("%Y-%m-%d")
output_dir = "E:/课程/知识库/07_视频素材灵感"
os.makedirs(output_dir, exist_ok=True)

print("===VIDEO_INSPO===")
print(f"===DATE==={today}")
print(f"===OUTPUT==={output_dir}")
print("===TASK===请执行以下步骤：")
print("1. 用 web_search 搜索以下关键词（每条搜索5条结果）：")
print("   - '酸菜 美食 短视频'")
print("   - '老坛酸菜 做法 厨房'")
print("   - '泡菜 下饭菜 抖音 热门'")
print("   - '酸菜 零添加 健康'")
print("2. 从搜索结果中提取热门视频的：标题、点赞数、评论关键词")
print("3. 分析爆款标题的钩子模式（如：对比型/悬念型/痛点型）")
print(f"4. 整理输出到 {output_dir}/视频灵感_{today}.md")
print("5. 同步更新 01_爆款文案/ 下的标题库")
print("===PRODUCT===丰润一品酸菜,零添加,可溯源,中高端")
