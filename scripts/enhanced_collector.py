#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
命理案例增强采集器 - 多源采集
目标：100例真实案例（验证用）
"""

import json
import re
import time
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional

class EnhancedMingliCollector:
    """增强版命理案例采集器"""
    
    def __init__(self):
        self.data_dir = Path("C:/Users/P15/AppData/Local/hermes/data/case_collector")
        self.main_library = Path("C:/Users/P15/AppData/Local/hermes/profiles/weixin-bazi/scripts/mingli_private_tutor/data/case_master_unified.json")
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        # 加载现有案例库
        self.library_cases = self._load_library()
        self.existing_bazis = {c.get('bazi') for c in self.library_cases if c.get('bazi')}
        
        # 目标
        self.target_count = 100
    
    def _load_library(self) -> List[Dict]:
        """加载现有案例库"""
        if not self.main_library.exists():
            return []
        
        with open(self.main_library, 'r', encoding='utf-8') as f:
            data = json.load(f)
            return data.get('cases', [])
    
    def _save_library(self, cases: List[Dict]):
        """保存案例库"""
        library_data = {
            'version': '3.1',
            'generated_at': datetime.now().isoformat(),
            'total_cases': len(cases),
            'source': 'E盘知识库 + 网络采集',
            'cases': cases
        }
        
        with open(self.main_library, 'w', encoding='utf-8') as f:
            json.dump(library_data, f, ensure_ascii=False, indent=2)
    
    def _extract_bazi(self, text: str) -> Optional[str]:
        """提取八字"""
        pattern = r'([丙丁戊己庚辛壬癸甲乙][辰戌丑未申酉亥子巳午])[ \s]*([丙丁戊己庚辛壬癸甲乙][辰戌丑未申酉亥子巳午])[ \s]*([丙丁戊己庚辛壬癸甲乙][辰戌丑未申酉亥子巳午])[ \s]*([丙丁戊己庚辛壬癸甲乙][辰戌丑未申酉亥子巳午])'
        match = re.search(pattern, text)
        if match:
            return ' '.join(match.groups())
        return None
    
    def _is_duplicate(self, bazi: str) -> bool:
        """检查重复"""
        return bazi in self.existing_bazis
    
    def _add_to_library(self, case: Dict):
        """添加到案例库"""
        bazi = case.get('bazi', '')
        if bazi:
            self.existing_bazis.add(bazi)
    
    def _collect_from_历代命例库(self) -> List[Dict]:
        """从历代命例库提取"""
        cases = []
        
        source_dir = Path("E:/课程/福运堂知识库/02_八字命理/历代命例库")
        
        if not source_dir.exists():
            print("  ⚠️ 历代命例库目录不存在")
            return cases
        
        print(f"\n📂 扫描: {source_dir.name}")
        
        count = 0
        for md_file in source_dir.rglob("*.md"):
            try:
                with open(md_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # 提取案例
                extracted = self._extract_cases_from_content(content, md_file.name)
                cases.extend(extracted)
                count += len(extracted)
                
                if extracted:
                    print(f"    📄 {md_file.name}: {len(extracted)}例")
                
                # 达到目标停止
                if len(cases) >= self.target_count:
                    break
                    
            except Exception as e:
                print(f"    ⚠️ 读取失败: {md_file.name} - {e}")
        
        print(f"  ✅ 总计: {count}例")
        return cases
    
    def _collect_from_BlindSchool(self) -> List[Dict]:
        """从盲派学校提取"""
        cases = []
        
        source_dir = Path("E:/课程/福运堂知识库/02_八字命理/BlindSchool")
        
        if not source_dir.exists():
            print("  ⚠️ BlindSchool目录不存在")
            return cases
        
        print(f"\n📂 扫描: {source_dir.name}")
        
        count = 0
        for md_file in source_dir.rglob("*.md"):
            try:
                with open(md_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                extracted = self._extract_cases_from_content(content, md_file.name)
                cases.extend(extracted)
                count += len(extracted)
                
                if extracted:
                    print(f"    📄 {md_file.name}: {len(extracted)}例")
                
                if len(cases) >= self.target_count:
                    break
                    
            except Exception as e:
                print(f"    ⚠️ 读取失败: {md_file.name} - {e}")
        
        print(f"  ✅ 总计: {count}例")
        return cases
    
    def _collect_from_素水命理(self) -> List[Dict]:
        """从素水命理提取"""
        cases = []
        
        source_dir = Path("E:/课程/福运堂知识库/02_八字命理")
        
        if not source_dir.exists():
            return cases
        
        print(f"\n📂 扫描: 素水命理系列")
        
        keywords = ['素水', '命理网络', '命理课程']
        
        count = 0
        for md_file in source_dir.rglob("*.md"):
            # 只处理素水相关
            if not any(kw in md_file.name for kw in keywords):
                continue
            
            try:
                with open(md_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                extracted = self._extract_cases_from_content(content, md_file.name)
                cases.extend(extracted)
                count += len(extracted)
                
                if extracted:
                    print(f"    📄 {md_file.name}: {len(extracted)}例")
                
                if len(cases) >= self.target_count:
                    break
                    
            except Exception as e:
                print(f"    ⚠️ 读取失败: {md_file.name} - {e}")
        
        print(f"  ✅ 总计: {count}例")
        return cases
    
    def _extract_cases_from_content(self, content: str, source: str) -> List[Dict]:
        """从内容提取案例"""
        cases = []
        
        # 按段落分割
        paragraphs = re.split(r'\n\s*\n', content)
        
        for para in paragraphs:
            para = para.strip()
            if len(para) < 200:
                continue
            
            # 提取八字
            bazi = self._extract_bazi(para)
            if not bazi:
                continue
            
            # 检查重复
            if self._is_duplicate(bazi):
                continue
            
            # 质量验证（简化版）
            score = 0.3
            if re.search(r'(19|20)\d{2}年', para):
                score += 0.2
            if any(w in para for w in ['反馈', '结果', '应验', '后来', '验证', '测试']):
                score += 0.2
            if re.search(r'(\d{1,2})岁', para):
                score += 0.2
            if any(p in para for p in ['去年', '今年', '三年后', '五年后']):
                score += 0.1
            
            # 有效案例
            case = {
                'id': len(self.library_cases) + len(cases) + 1,
                'source': f"E盘:{source}",
                'content': para[:2000],
                'bazi': bazi,
                'quality_score': score,
                'collected_at': datetime.now().isoformat(),
                'status': 'collected'
            }
            cases.append(case)
            self._add_to_library(case)
        
        return cases
    
    def _collect_from_京南369(self) -> List[Dict]:
        """从京南369例提取"""
        cases = []
        
        source_file = Path("E:/课程/福运堂知识库/02_八字命理/BlindSchool/京南带徒369例精解_上册.md")
        
        if not source_file.exists():
            print("  ⚠️ 京南369例上册不存在")
            return cases
        
        print(f"\n📂 扫描: 京南带徒369例")
        
        try:
            with open(source_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            extracted = self._extract_cases_from_content(content, source_file.name)
            cases.extend(extracted)
            
            print(f"  ✅ 提取: {len(extracted)}例")
            
        except Exception as e:
            print(f"  ⚠️ 读取失败: {e}")
        
        # 下册
        source_file_2 = Path("E:/课程/福运堂知识库/02_八字命理/BlindSchool/京南带徒369例精解_下册.md")
        
        if source_file_2.exists() and len(cases) < self.target_count:
            try:
                with open(source_file_2, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                extracted = self._extract_cases_from_content(content, source_file_2.name)
                cases.extend(extracted)
                
                print(f"  ✅ 下册提取: {len(extracted)}例")
                
            except Exception as e:
                print(f"  ⚠️ 读取失败: {e}")
        
        return cases
    
    async def run_collection(self) -> Dict:
        """执行采集任务"""
        print("\n" + "="*70)
        print(f"🕷️  命理案例增强采集器 v1.0")
        print(f"⏰ 执行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"🎯 目标: {self.target_count} 例")
        print("="*70)
        
        all_new_cases = []
        
        # 多源采集
        sources = [
            ("京南369例", self._collect_from_京南369),
            ("历代命例库", self._collect_from_历代命例库),
            ("盲派学校", self._collect_from_BlindSchool),
            ("素水命理", self._collect_from_素水命理),
        ]
        
        for name, collector in sources:
            if len(all_new_cases) >= self.target_count:
                break
            
            cases = collector()
            all_new_cases.extend(cases)
            print(f"\n  📊 {name}: {len(cases)}例")
        
        # 更新案例库
        if all_new_cases:
            self.library_cases.extend(all_new_cases)
            self._save_library(self.library_cases)
            
            print(f"\n{'='*70}")
            print(f"✅ 采集完成！")
            print(f"📊 新增案例: {len(all_new_cases)} 例")
            print(f"📈 累计总数: {len(self.library_cases)} 例")
            print(f"🎯 目标达成: {'✅' if len(all_new_cases) >= self.target_count else '❌'}")
            print(f"{'='*70}\n")
            
            return {
                'new_cases': len(all_new_cases),
                'total_cases': len(self.library_cases),
                'target': self.target_count,
                'achieved': len(all_new_cases) >= self.target_count
            }
        else:
            print("\n⚠️ 未发现新案例")
            return {
                'new_cases': 0,
                'total_cases': len(self.library_cases),
                'target': self.target_count,
                'achieved': False
            }


async def main():
    collector = EnhancedMingliCollector()
    result = await collector.run_collection()
    
    print("\n📊 最终结果:")
    print(f"  新增案例: {result['new_cases']} 例")
    print(f"  累计总数: {result['total_cases']} 例")
    print(f"  目标达成: {'✅' if result['achieved'] else '❌'}")
    
    return result


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
