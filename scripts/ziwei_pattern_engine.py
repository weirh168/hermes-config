"""
紫微斗数格局检测引擎
来源: https://github.com/Renhuai123/ziwei-doushu
迁移时间: 2026-08-11
"""
import json
from pathlib import Path
from typing import List, Dict, Optional

# 格局知识库
PATTERNS = json.loads(Path(r"E:/课程/紫微斗数知识库/patterns/ziwei_patterns.json").read_text(encoding="utf-8"))

# 格局等级映射
LEVEL_MAP = {
    "excellent": "上等",
    "good": "中上",
    "neutral": "中等",
    "caution": "需注意"
}

def get_all_patterns() -> List[Dict]:
    """获取所有格局规则"""
    return PATTERNS

def search_pattern(keyword: str) -> List[Dict]:
    """按关键词搜索格局"""
    keyword = keyword.lower()
    return [p for p in PATTERNS if keyword in p["name"].lower() or keyword in p["desc"].lower()]

def get_pattern_detail(name: str) -> Optional[Dict]:
    """获取单个格局详情"""
    for p in PATTERNS:
        if p["name"] == name:
            return p
    return None

def format_pattern(pattern: Dict) -> str:
    """格式化输出格局信息"""
    return f"【{pattern['name']}】\n{pattern['desc']}"

def main():
    """测试入口"""
    print("="*60)
    print("紫微斗数格局检测引擎")
    print("="*60)
    print(f"\n共收录 {len(PATTERNS)} 个格局规则\n")
    
    # 显示前10个
    print("前10个格局:")
    for i, p in enumerate(PATTERNS[:10], 1):
        print(f"  {i}. {p['name']}")
    
    # 测试搜索
    print("\n搜索'贪'字相关格局:")
    results = search_pattern("贪")
    for r in results:
        print(f"  - {r['name']}: {r['desc'][:50]}...")
    
    print("\n" + "="*60)

if __name__ == "__main__":
    main()
