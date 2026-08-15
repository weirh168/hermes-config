#!/usr/bin/env python3
"""
月级应期分析工具
用法：
  python3 yingqi_monthly.py "丙辰 甲午 甲辰 戊辰" 2026          # 指定年份
  python3 yingqi_monthly.py "丙辰 甲午 甲辰 戊辰" 2026 韦荣浩   # 带姓名
  python3 yingqi_monthly.py "丙辰 甲午 甲辰 戊辰"               # 默认2026-2030
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import yingqi_monthly, yingqi_monthly_narrative

def main():
    args = sys.argv[1:]
    if len(args) < 1:
        print("用法: python3 yingqi_monthly.py <八字> [年份] [姓名]")
        print("示例: python3 yingqi_monthly.py '丙辰 甲午 甲辰 戊辰' 2026 韦荣浩")
        sys.exit(1)
    
    bazi = args[0]
    year = int(args[1]) if len(args) >= 2 else 2026
    name = args[2] if len(args) >= 3 else ""
    
    if len(args) >= 2 and len(args) < 3:
        # 只有八字+年份，给叙事体输出
        print(yingqi_monthly_narrative(bazi, year))
    else:
        # 完整的带名称
        print(yingqi_monthly_narrative(bazi, year, name))
    
    # 简要数据行
    monthly = yingqi_monthly(bazi, year)
    if monthly:
        high = [m for m in monthly if m["强度"] >= 3]
        print(f"\n📊 数据摘要: {year}年共{len(high)}个关键月，全年能量{sum(m['强度'] for m in monthly)}/60")
        for m in high:
            print(f"  ★ {m['month']}月(强度{m['强度']}/5) → {m['事件倾向']}")

if __name__ == "__main__":
    main()
