#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
从古籍经典中提取命理案例
利用大模型分析古籍，提取真实案例
"""

import json
import re
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional

class ClassicCaseExtractor:
    """古籍案例提取器"""
    
    def __init__(self):
        home = Path.home()
        if home.name == "P15":
            self.source_dir = Path("E:/课程/福运堂知识库/02_八字命理/BlindSchool")
            self.output_dir = Path("C:/Users/P15/AppData/Local/hermes/data/classic_cases")
        else:
            self.source_dir = home / ".hermes" / "data" / "classic_cases"
            self.output_dir = home / ".hermes" / "data" / "classic_cases"
        
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # 经典古籍列表
        self.classics = [
            {"name": "滴天髓", "file": "滴天髓_正文.md", "type": "经典"},
            {"name": "子平真诠", "file": None, "type": "经典"},
            {"name": "穷通宝鉴", "file": None, "type": "经典"},
            {"name": "盲派案例", "file": "案例精读库.md", "type": "实战"},
            {"name": "京南369例", "file": "京南带徒369例精解_上册.md", "type": "实战"},
            {"name": "素水命理", "file": "素水命理网络三期.md", "type": "现代"},
        ]
    
    def extract_cases_from_file(self, file_path: Path) -> List[Dict]:
        """从文件中提取案例"""
        cases = []
        
        if not file_path.exists():
            print(f"⚠️  文件不存在: {file_path}")
            return cases
        
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 提取八字案例（常见格式）
        patterns = [
            # 案例标题 + 八字 + 分析
            r'【(.+?)】\s*\n\s*八字[：:]\s*([丙丁戊己庚辛壬癸甲乙][辰戌丑未申酉亥子巳午][ \s]*[丙丁戊己庚辛壬癸甲乙][辰戌丑未申酉亥子巳午][ \s]*[丙丁戊己庚辛壬癸甲乙][辰戌丑未申酉亥子巳午][ \s]*[丙丁戊己庚辛壬癸甲乙][辰戌丑未申酉亥子巳午])\s*\n\s*(.+?)(?=\n\s*【|$)',
            
            # 直接提取八字
            r'([丙丁戊己庚辛壬癸甲乙][辰戌丑未申酉亥子巳午][ \s]*[丙丁戊己庚辛壬癸甲乙][辰戌丑未申酉亥子巳午][ \s]*[丙丁戊己庚辛壬癸甲乙][辰戌丑未申酉亥子巳午][ \s]*[丙丁戊己庚辛壬癸甲乙][辰戌丑未申酉亥子巳午])',
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, content, re.DOTALL)
            for match in matches:
                if isinstance(match, tuple):
                    if len(match) == 3:
                        name, bazi, analysis = match
                        cases.append({
                            'name': name.strip(),
                            'bazi': bazi.strip(),
                            'analysis': analysis.strip()[:1000],
                            'source': file_path.name,
                            'type': 'classic'
                        })
                    elif len(match) == 1:
                        bazi = match[0]
                        cases.append({
                            'name': f'案例_{len(cases)+1}',
                            'bazi': bazi.strip(),
                            'analysis': '',
                            'source': file_path.name,
                            'type': 'classic'
                        })
        
        return cases
    
    def extract_all_cases(self) -> List[Dict]:
        """提取所有古籍案例"""
        all_cases = []
        
        print("\n" + "="*70)
        print("📚 古籍案例提取")
        print("="*70)
        
        for classic in self.classics:
            file_path = self.source_dir / classic['file'] if classic['file'] else None
            if file_path and file_path.exists():
                print(f"\n📖 处理: {classic['name']}")
                cases = self.extract_cases_from_file(file_path)
                print(f"   ✅ 提取 {len(cases)} 个案例")
                all_cases.extend(cases)
            else:
                print(f"\n⚠️  跳过: {classic['name']} (文件不存在)")
        
        print(f"\n{'='*70}")
        print(f"✅ 总共提取 {len(all_cases)} 个案例")
        print(f"{'='*70}\n")
        
        return all_cases
    
    def save_cases(self, cases: List[Dict]):
        """保存案例"""
        if not cases:
            print("⚠️  无案例可保存")
            return
        
        output_file = self.output_dir / "classic_cases.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(cases, f, ensure_ascii=False, indent=2)
        
        print(f"💾 案例已保存: {output_file}")
        print(f"📊 案例数量: {len(cases)}")
    
    def merge_with_main_library(self, new_cases: List[Dict]):
        """合并到主案例库"""
        main_library = Path("C:/Users/P15/AppData/Local/hermes/profiles/weixin-bazi/scripts/mingli_private_tutor/data/case_master_unified.json")
        
        if not main_library.exists():
            print("⚠️  主案例库不存在")
            return
        
        with open(main_library, 'r', encoding='utf-8') as f:
            library_data = json.load(f)
        
        existing_cases = library_data.get('cases', [])
        existing_bazis = {c.get('bazi') for c in existing_cases if c.get('bazi')}
        
        # 去重合并
        merged_cases = existing_cases.copy()
        new_count = 0
        for case in new_cases:
            bazi = case.get('bazi', '')
            if bazi and bazi not in existing_bazis:
                case['id'] = len(merged_cases) + 1
                case['source'] = f"古籍:{case.get('source', '未知')}"
                merged_cases.append(case)
                existing_bazis.add(bazi)
                new_count += 1
        
        # 保存
        library_data['cases'] = merged_cases
        library_data['total_cases'] = len(merged_cases)
        library_data['last_updated'] = datetime.now().isoformat()
        
        with open(main_library, 'w', encoding='utf-8') as f:
            json.dump(library_data, f, ensure_ascii=False, indent=2)
        
        print(f"\n📚 案例库已更新:")
        print(f"  原有案例: {len(existing_cases)}")
        print(f"  新增案例: {new_count}")
        print(f"  总计案例: {len(merged_cases)}")


async def main():
    extractor = ClassicCaseExtractor()
    
    # 提取案例
    cases = extractor.extract_all_cases()
    
    # 保存案例
    extractor.save_cases(cases)
    
    # 合并到主库
    if cases:
        extractor.merge_with_main_library(cases)
    
    print("\n✅ 古籍案例提取完成！")


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
