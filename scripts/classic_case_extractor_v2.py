#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
古籍案例提取器 — 从经典命理古籍中提取真实历史案例
"""

import os
import re
import json
from pathlib import Path
from typing import List, Dict
from datetime import datetime

# 古籍目录配置
CLASSIC_BOOKS_DIR = Path("E:/课程/福运堂知识库/02_八字命理")

# 需要提取的案例模式
CASE_PATTERNS = {
    # 古代案例格式
    'ancient': r'(?P<name>[\u4e00-\u9fa5]{2,4})[，,]生(?P<year>\d{4})年(?P<month>\d{1,2})月(?P<day>\d{1,2})日',
    # 八字格式
    'bazi': r'[戊己庚辛壬癸甲乙丙丁]{4}\s*[子丑寅卯辰巳午未申酉戌亥]{4}',
    # 案例标记
    'case_mark': r'(案例|命例|验案|实例|实事|断案)',
}

class ClassicCaseExtractor:
    def __init__(self):
        self.cases = []
        self.stats = {
            'total_files': 0,
            'files_with_cases': 0,
            'cases_extracted': 0,
            'sources': {}
        }
    
    def extract_from_file(self, file_path: Path) -> List[Dict]:
        """从单个文件提取案例"""
        cases = []
        try:
            content = file_path.read_text(encoding='utf-8', errors='ignore')
            self.stats['total_files'] += 1
            
            # 提取八字组合
            bazi_pattern = r'([戊己庚辛壬癸甲乙丙丁]{4})\s*([子丑寅卯辰巳午未申酉戌亥]{4})'
            bazi_matches = re.findall(bazi_pattern, content)
            
            # 提取日期信息
            date_pattern = r'(生|出生于)\s*(\d{4})年(\d{1,2})月(\d{1,2})日'
            date_matches = re.findall(date_pattern, content)
            
            # 提取人名
            name_pattern = r'([一二三四五六七八九十百千万亿亿兆零壹贰叁肆伍陆柒捌玖拾佰仟万亿兆]{2,4})[，,]生'
            name_matches = re.findall(name_pattern, content)
            
            # 组合案例
            for i, (ganzhi, dizhi) in enumerate(bazi_matches[:5]):  # 限制每个文件最多5个案例
                case = {
                    'bazi': f"{ganzhi} {dizhi}",
                    'source': file_path.name,
                    'source_type': 'classic',
                    'extracted_at': datetime.now().isoformat()
                }
                
                # 添加日期（如果有）
                if i < len(date_matches):
                    year, month, day = date_matches[i]
                    case['birth_year'] = year
                    case['birth_month'] = month
                    case['birth_day'] = day
                
                # 添加人名（如果有）
                if i < len(name_matches):
                    case['name'] = name_matches[i]
                
                cases.append(case)
            
            if cases:
                self.stats['files_with_cases'] += 1
                self.stats['cases_extracted'] += len(cases)
                self.stats['sources'][file_path.name] = len(cases)
                
        except Exception as e:
            print(f"  ❌ 处理失败: {file_path.name} - {e}")
        
        return cases
    
    def run(self):
        """执行提取"""
        print("\n" + "="*60)
        print("📚 古籍案例提取器")
        print("="*60)
        print(f"执行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"目标目录: {CLASSIC_BOOKS_DIR}")
        print("="*60 + "\n")
        
        # 扫描所有markdown文件
        md_files = list(CLASSIC_BOOKS_DIR.rglob("*.md"))
        print(f"📁 发现 {len(md_files)} 个markdown文件\n")
        
        all_cases = []
        for i, file_path in enumerate(md_files, 1):
            print(f"[{i}/{len(md_files)}] 处理: {file_path.name}")
            cases = self.extract_from_file(file_path)
            all_cases.extend(cases)
        
        # 保存结果
        output_file = Path("C:/Users/P15/AppData/Local/hermes/data/classic_cases_20260808.json")
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump({
                'extracted_at': datetime.now().isoformat(),
                'stats': self.stats,
                'cases': all_cases
            }, f, ensure_ascii=False, indent=2)
        
        print("\n" + "="*60)
        print("✅ 提取完成!")
        print("="*60)
        print(f"总文件数: {self.stats['total_files']}")
        print(f"含案例文件: {self.stats['files_with_cases']}")
        print(f"提取案例数: {len(all_cases)}")
        print(f"结果保存: {output_file}")
        print("="*60)

if __name__ == '__main__':
    extractor = ClassicCaseExtractor()
    extractor.run()
