#!/usr/bin/env python3
"""检查并修复所有md文件中的'头条'二字"""
from pathlib import Path
import re

OUTPUT_DIR = Path(r"C:/Users/P15/Desktop/浩说心语")

def fix_file(filepath):
    """修复文件中的'头条'"""
    content = filepath.read_text(encoding="utf-8")
    original = content
    
    # 替换标题中的"头条是..."
    patterns = [
        (r'头条是我的精神角落', '这是我唯一的出口'),
        (r'头条是我的避风港', '这里是我的避风港'),
        (r'写头条', '写文章'),
        (r'头条上的', '平台上的'),
    ]
    
    for pattern, replacement in patterns:
        content = re.sub(pattern, replacement, content)
    
    if content != original:
        filepath.write_text(content, encoding="utf-8")
        return True
    return False

def main():
    print("检查所有md文件...")
    files = list(OUTPUT_DIR.glob("*.md"))
    
    fixed = 0
    for f in files:
        if fix_file(f):
            print(f"✅ {f.name}")
            fixed += 1
        elif "头条" in f.read_text(encoding="utf-8"):
            print(f"⚠️ 仍有'头条': {f.name}")
    
    print(f"\n共修复 {fixed} 个文件")

if __name__ == "__main__":
    main()
