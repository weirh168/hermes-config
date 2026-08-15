#!/usr/bin/env python3
"""Wrapper to convert all 2026-07-15酸菜 MD files to DOCX."""
import sys
sys.path.insert(0, 'C:/Users/P15/AppData/Local/hermes/scripts')
from md_to_docx import md_to_docx

md_dir = 'E:/课程/每日内容/2026-07-15'
files = [
    '酸菜_抖音脚本_01_2026-07-15',
    '酸菜_抖音脚本_02_2026-07-15',
    '酸菜_抖音脚本_03_2026-07-15',
    '酸菜_快手脚本_01_2026-07-15',
    '酸菜_快手脚本_02_2026-07-15',
    '酸菜_快手脚本_03_2026-07-15',
    '酸菜_小红书文案_01_2026-07-15',
    '酸菜_小红书文案_02_2026-07-15',
    '酸菜_公众号推文_2026-07-15',
    '酸菜_视频号脚本_2026-07-15',
    '酸菜_知乎回答_2026-07-15',
]

for name in files:
    md_path = f'{md_dir}/{name}.md'
    docx_path = f'{md_dir}/{name}.docx'
    try:
        result = md_to_docx(md_path, docx_path, md_dir)
        print(f'✅ {name}.docx')
    except Exception as e:
        print(f'❌ {name}: {e}')
