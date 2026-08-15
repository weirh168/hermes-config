#!/usr/bin/env python3
"""Convert 微信推送摘要 to DOCX."""
import sys
sys.path.insert(0, 'C:/Users/P15/AppData/Local/hermes/scripts')
from md_to_docx import md_to_docx
md_to_docx('E:/课程/每日内容/2026-07-15/微信推送摘要_2026-07-15.md',
           'E:/课程/每日内容/2026-07-15/微信推送摘要_2026-07-15.docx',
           'E:/课程/每日内容/2026-07-15/')
