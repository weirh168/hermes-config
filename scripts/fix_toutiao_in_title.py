#!/usr/bin/env python3
"""修复标题中的'头条'二字"""
from pathlib import Path

OUTPUT_DIR = Path(r"C:/Users/P15/Desktop/浩说心语")

# 需要修复的文件
FILES_TO_FIX = [
    "头条_漂泊孤独_0820_v3.md",
]

# 替换规则：将标题中的"头条"替换为更自然的表达
REPLACEMENTS = {
    "头条是我的精神角落": "这是我唯一的出口",
    "头条_漂泊孤独_0820_v3.md": "头条_漂泊孤独_0820_v3.md",
}

def main():
    for filename in FILES_TO_FIX:
        filepath = OUTPUT_DIR / filename
        if not filepath.exists():
            print(f"❌ 文件不存在: {filename}")
            continue
        
        content = filepath.read_text(encoding="utf-8")
        original = content
        
        # 替换标题中的"头条"
        for old, new in REPLACEMENTS.items():
            if old in content:
                content = content.replace(old, new)
                print(f"✅ 已替换: '{old}' -> '{new}'")
        
        if content != original:
            filepath.write_text(content, encoding="utf-8")
            print(f"✅ 已保存: {filename}")
        else:
            print(f"⏭️ 无需修改: {filename}")

if __name__ == "__main__":
    main()
