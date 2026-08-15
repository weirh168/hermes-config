#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
古籍案例深度提取器 — 从完整古籍中解析历史命例
"""

import os
import re
import json
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime

# 古籍目录配置
CLASSIC_BOOKS_DIR = Path("E:/课程/福运堂知识库/02_八字命理")

class DeepClassicExtractor:
    def __init__(self):
        self.cases = []
        self.stats = {
            'total_files': 0,
            'files_processed': 0,
            'cases_found': 0,
            'examples_by_book': {},
            'extraction_errors': 0
        }
    
    def parse_ganzhi(self, text: str) -> List[str]:
        """解析干支组合"""
        # 天干地支字符
        tian_gan = '戊己庚辛壬癸甲乙丙丁'
        di_zhi = '子丑寅卯辰巳午未申酉戌亥'
        
        # 匹配四字干支组合（年柱、月柱、日柱、时柱）
        pattern = f'([{tian_gan}]{{4}})\\s*([{di_zhi}]{{4}})'
        matches = re.findall(pattern, text)
        
        results = []
        for ganzhi, dizhi in matches:
            if len(ganzhi) == 4 and len(dizhi) == 4:
                results.append(f"{ganzhi} {dizhi}")
        
        return results
    
    def extract_case_context(self, text: str, position: int, context_size: int = 200) -> Optional[Dict]:
        """提取案例上下文"""
        start = max(0, position - context_size)
        end = min(len(text), position + context_size)
        context = text[start:end]
        
        # 提取关键信息
        case_info = {
            'context': context.strip(),
            'key_patterns': []
        }
        
        # 查找人名
        name_patterns = [
            r'(?P<name>[\u4e00-\u9fa5]{2,4})[，,]生',
            r'(?P<name>[\u4e00-\u9fa5]{2,4})[，,]命',
            r'(?P<name>[\u4e00-\u9fa5]{2,4})[，,]造',
        ]
        
        for pattern in name_patterns:
            match = re.search(pattern, context)
            if match:
                case_info['name'] = match.group('name')
                break
        
        # 查找日期
        date_patterns = [
            r'(?P<year>\d{4})年(?P<month>\d{1,2})月(?P<day>\d{1,2})日',
            r'生于(?P<year>\d{4})年(?P<month>\d{1,2})月(?P<day>\d{1,2})日',
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, context)
            if match:
                case_info['year'] = match.group('year')
                case_info['month'] = match.group('month')
                case_info['day'] = match.group('day')
                break
        
        # 查找断语/结论
        conclusion_patterns = [
            r'(?P<conclusion>断.{0,50}年)',
            r'(?P<conclusion>.{0,30}岁.{0,30}年)',
            r'(?P<conclusion>.{0,50}运势.{0,30})',
        ]
        
        for pattern in conclusion_patterns:
            match = re.search(pattern, context)
            if match:
                case_info['key_patterns'].append(match.group('conclusion'))
        
        return case_info if case_info.get('context') else None
    
    def process_book(self, file_path: Path) -> List[Dict]:
        """处理单个古籍文件"""
        cases = []
        try:
            content = file_path.read_text(encoding='utf-8', errors='ignore')
            self.stats['total_files'] += 1
            
            # 查找所有干支组合
            bazi_matches = list(re.finditer(r'([戊己庚辛壬癸甲乙丙丁]{4})\s*([子丑寅卯辰巳午未申酉戌亥]{4})', content))
            
            for match in bazi_matches:
                ganzhi = match.group(1)
                dizhi = match.group(2)
                position = match.start()
                
                # 提取上下文
                context = self.extract_case_context(content, position)
                
                if context:
                    case = {
                        'bazi': f"{ganzhi} {dizhi}",
                        'source': file_path.name.replace('.md', ''),
                        'source_type': 'classic',
                        'extraction_method': 'regex',
                        'name': context.get('name', '未知'),
                        'birth_year': context.get('year', ''),
                        'birth_month': context.get('month', ''),
                        'birth_day': context.get('day', ''),
                        'key_patterns': context.get('key_patterns', []),
                        'context_snippet': context['context'][:100] if context.get('context') else '',
                        'extracted_at': datetime.now().isoformat()
                    }
                    cases.append(case)
            
            if cases:
                self.stats['files_processed'] += 1
                self.stats['cases_found'] += len(cases)
                self.stats['examples_by_book'][file_path.name] = len(cases)
                
        except Exception as e:
            self.stats['extraction_errors'] += 1
            print(f"  ❌ 处理失败: {file_path.name} - {e}")
        
        return cases
    
    def run(self):
        """执行提取"""
        print("\n" + "="*70)
        print("📚 古籍案例深度提取器 v2.0")
        print("="*70)
        print(f"执行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"目标目录: {CLASSIC_BOOKS_DIR}")
        print("="*70 + "\n")
        
        # 扫描所有markdown文件
        md_files = list(CLASSIC_BOOKS_DIR.rglob("*.md"))
        print(f"📁 发现 {len(md_files)} 个markdown文件\n")
        
        all_cases = []
        for i, file_path in enumerate(md_files, 1):
            # 跳过已经处理过的文件（基于案例内容）
            if file_path.stat().st_size < 1000:  # 跳过小于1KB的文件
                continue
            
            print(f"[{i}/{len(md_files)}] 处理: {file_path.name}")
            cases = self.process_book(file_path)
            all_cases.extend(cases)
            
            if i % 50 == 0:
                print(f"  已处理 {i} 个文件，提取 {len(all_cases)} 个案例")
        
        # 保存结果
        output_file = Path("C:/Users/P15/AppData/Local/hermes/data/deep_classic_cases_20260808.json")
        output_data = {
            'metadata': {
                'extraction_date': datetime.now().isoformat(),
                'version': '2.0',
                'source_directory': str(CLASSIC_BOOKS_DIR),
                'total_files': self.stats['total_files'],
                'files_processed': self.stats['files_processed'],
                'cases_found': self.stats['cases_found'],
                'extraction_errors': self.stats['extraction_errors']
            },
            'stats': self.stats,
            'examples_by_book': self.stats['examples_by_book'],
            'cases': all_cases
        }
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, ensure_ascii=False, indent=2)
        
        # 保存摘要
        summary_file = Path("C:/Users/P15/AppData/Local/hermes/data/deep_extraction_summary_20260808.md")
        summary = f"""# 古籍案例深度提取报告
# 执行时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

---

## 执行统计

| 指标 | 数值 |
|------|------|
| **扫描文件数** | {self.stats['total_files']} |
| **处理文件数** | {self.stats['files_processed']} |
| **提取案例数** | {self.stats['cases_found']} |
| **提取错误** | {self.stats['extraction_errors']} |

---

## 各书籍案例数

"""
        for book, count in sorted(self.stats['examples_by_book'].items(), key=lambda x: -x[1]):
            summary += f"- {book}: {count}个案例\n"
        
        summary += f"""
---

## 案例示例（前20个）

"""
        for i, case in enumerate(all_cases[:20], 1):
            summary += f"{i}. **{case['bazi']}** - {case.get('name', '未知')}\n"
        
        summary += f"""
---

## 输出文件

- 详细数据: `{output_file}`
- 此报告: `{summary_file}`
"""
        
        with open(summary_file, 'w', encoding='utf-8') as f:
            f.write(summary)
        
        print("\n" + "="*70)
        print("✅ 提取完成!")
        print("="*70)
        print(f"总文件数: {self.stats['total_files']}")
        print(f"处理文件: {self.stats['files_processed']}")
        print(f"提取案例: {self.stats['cases_found']}")
        print(f"提取错误: {self.stats['extraction_errors']}")
        print(f"\n结果保存:")
        print(f"  - 详细数据: {output_file}")
        print(f"  - 摘要报告: {summary_file}")
        print("="*70)

if __name__ == '__main__':
    extractor = DeepClassicExtractor()
    extractor.run()
