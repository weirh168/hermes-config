#!/usr/bin/env python3
"""更新选题排期表"""
from pathlib import Path

pool_file = Path(r"E:/课程/福运堂命理知识库/01_文案素材/选题轮转排期.md")
content = pool_file.read_text(encoding='utf-8')

# 替换状态
old_line = "|| 2026-08-15 | 六 | 父母养老 | #5 | ⏳ 待写 |"
new_line = "|| 2026-08-15 | 六 | 父母养老 | #5 | ✅ 已生成(v3) |"

if old_line in content:
    content = content.replace(old_line, new_line)
    pool_file.write_text(content, encoding='utf-8')
    print("✅ 排期表已更新：父母养老状态改为已生成")
else:
    print("❌ 未找到对应行")
