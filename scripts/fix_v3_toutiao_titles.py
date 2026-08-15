#!/usr/bin/env python3
"""批量修复v3/md文章标题中的'头条'二字"""
from pathlib import Path
import re

OUTPUT_DIR = Path(r"C:/Users/P15/Desktop/浩说心语")

# 替换规则：将标题中的"头条是..."改为更自然的表达
REPLACEMENTS = [
    (r'头条是我的救命稻草', '这是我唯一的出路'),
    (r'头条是我唯一的出口', '这是我唯一的出口'),
    (r'头条是我的记录本', '这里是我的备忘录'),
    (r'头条是我的反击', '这是我最后的底线'),
    (r'头条是我的情绪出口', '这里是我的宣泄口'),
    (r'头条记录我的挣扎', '这里记录我的挣扎'),
    (r'头条是我的觉醒笔记', '这是我觉醒的开始'),
    (r'头条是我的复盘', '这里是我的复盘'),
]

def fix_file(filepath):
    """修复文件中的'头条'"""
    try:
        content = filepath.read_text(encoding="utf-8")
        original = content
        
        for pattern, replacement in REPLACEMENTS:
            content = re.sub(pattern, replacement, content)
        
        if content != original:
            filepath.write_text(content, encoding="utf-8")
            return True
        return False
    except Exception as e:
        print(f"❌ {filepath.name}: {e}")
        return False

def main():
    print("=" * 60)
    print("批量修复v3/md文章标题中的'头条'二字")
    print("=" * 60)
    
    # 只处理v3版本的md文件（排除报告文件）
    md_files = list(OUTPUT_DIR.glob("头条_*_v3.md")) + list(OUTPUT_DIR.glob("头条_*_08*.md"))
    
    fixed = 0
    for f in md_files:
        if fix_file(f):
            print(f"✅ {f.name}")
            fixed += 1
    
    print(f"\n共修复 {fixed} 个文件")
    
    # 验证
    print("\n验证剩余'头条'...")
    for f in OUTPUT_DIR.glob("*.md"):
        content = f.read_text(encoding="utf-8")
        if "头条是我" in content:
            print(f"⚠️ {f.name}: 仍有'头条是我'")

if __name__ == "__main__":
    main()
