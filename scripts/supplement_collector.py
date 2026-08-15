#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
命理案例补充采集器 - 从更多数据源提取
目标：500例新案例（去除已入库的）
"""

import json
import re
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional

class SupplementMingliCollector:
    """补充命理案例采集器"""
    
    def __init__(self):
        self.data_dir = Path("C:/Users/P15/AppData/Local/hermes/data/case_collector")
        self.main_library = Path("C:/Users/P15/AppData/Local/hermes/profiles/weixin-bazi/scripts/mingli_private_tutor/data/case_master_unified.json")
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        # 加载现有案例库
        self.library_cases = self._load_library()
        self.existing_bazis = {c.get('bazi') for c in self.library_cases if c.get('bazi')}
        
        # 目标：获取500例（可能部分重复）
        self.target_count = 500
        self.new_cases = []
        self.all_extracted = []  # 所有提取的案例（包括重复）
    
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
            'version': '3.3',
            'generated_at': datetime.now().isoformat(),
            'total_cases': len(cases),
            'source': 'E盘知识库 + 补充采集',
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
    
    def _extract_cases_from_file(self, file_path: Path, source_name: str) -> List[Dict]:
        """从文件提取案例"""
        cases = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 按段落分割
            paragraphs = re.split(r'\n\s*\n', content)
            
            for para in paragraphs:
                para = para.strip()
                if len(para) < 150:
                    continue
                
                # 提取八字
                bazi = self._extract_bazi(para)
                if not bazi:
                    continue
                
                # 检查是否已入库
                if self._is_duplicate(bazi):
                    continue
                
                # 构建案例
                case = {
                    'id': len(self.library_cases) + len(cases) + 1,
                    'source': f"E盘:{source_name}",
                    'content': para[:2000],
                    'bazi': bazi,
                    'quality_score': 0.85,
                    'collected_at': datetime.now().isoformat(),
                    'status': 'collected'
                }
                cases.append(case)
                
                # 添加到已提取列表
                self.all_extracted.append(bazi)
                
                # 达到目标停止
                if len(cases) >= self.target_count:
                    break
            
            print(f"    📄 {file_path.name}: 提取{len(cases)}例")
            
        except Exception as e:
            print(f"    ⚠️ 读取失败: {file_path.name} - {e}")
        
        return cases
    
    def _collect_from_source(self, source_dir: Path, source_name: str) -> int:
        """从指定目录采集"""
        if not source_dir.exists():
            print(f"  ⚠️ {source_name}目录不存在")
            return 0
        
        print(f"\n📂 扫描: {source_name}")
        print(f"   路径: {source_dir}")
        
        total_count = 0
        files_processed = 0
        
        # 扫描所有markdown文件
        for md_file in source_dir.rglob("*.md"):
            if len(self.new_cases) >= self.target_count:
                break
            
            # 跳过已处理的文件
            if md_file.name in [f.name for f in source_dir.rglob("*.md")]:
                files_processed += 1
                cases = self._extract_cases_from_file(md_file, source_name)
                self.new_cases.extend(cases)
                total_count += len(cases)
        
        print(f"  ✅ {source_name}: 处理{files_processed}个文件，新增{total_count}例")
        return total_count
    
    def run_collection(self) -> Dict:
        """执行采集"""
        print("\n" + "="*70)
        print(f"🕷️  命理案例补充采集器 v1.0")
        print(f"⏰ 执行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"🎯 目标: {self.target_count} 例")
        print(f"📊 当前总数: {len(self.library_cases)} 例")
        print(f"📈 已去重: {len(self.existing_bazis)} 个唯一八字")
        print("="*70)
        
        total_new = 0
        
        # 定义采集源
        sources = [
            (Path("E:/课程/福运堂知识库/02_八字命理/历代命例库"), "历代命例库"),
            (Path("E:/课程/福运堂知识库/02_八字命理/BlindSchool"), "盲派学校"),
            (Path("E:/课程/福运堂知识库/02_八字命理"), "八字命理综合"),
            (Path("E:/课程/福运堂知识库/04_实战案例"), "实战案例"),
            (Path("E:/课程/命理知识库"), "命理知识库"),
        ]
        
        for source_dir, source_name in sources:
            if len(self.new_cases) >= self.target_count:
                break
            
            count = self._collect_from_source(source_dir, source_name)
            total_new += count
            
            print(f"  📈 当前进度: {len(self.new_cases)}/{self.target_count} 例")
        
        # 去重处理
        unique_cases = []
        seen_bazis = set()
        
        for case in self.new_cases:
            bazi = case.get('bazi', '')
            if bazi and bazi not in seen_bazis:
                unique_cases.append(case)
                seen_bazis.add(bazi)
        
        # 更新案例库
        if unique_cases:
            self.library_cases.extend(unique_cases)
            self._save_library(self.library_cases)
            
            print(f"\n{'='*70}")
            print(f"✅ 采集完成！")
            print(f"📊 提取案例: {len(self.new_cases)} 例")
            print(f"📊 去重后: {len(unique_cases)} 例")
            print(f"📈 累计总数: {len(self.library_cases)} 例")
            print(f"🎯 目标达成: {'✅' if len(unique_cases) >= self.target_count else '❌'}")
            print(f"{'='*70}\n")
            
            return {
                'new_cases': len(unique_cases),
                'total_cases': len(self.library_cases),
                'target': self.target_count,
                'achieved': len(unique_cases) >= self.target_count
            }
        else:
            print(f"\n⚠️ 未发现新案例（所有案例已入库）")
            print(f"📊 提取案例: {len(self.new_cases)} 例")
            print(f"📊 去重后: 0 例")
            
            return {
                'new_cases': 0,
                'total_cases': len(self.library_cases),
                'target': self.target_count,
                'achieved': False
            }


def main():
    collector = SupplementMingliCollector()
    result = collector.run_collection()
    
    print("\n📊 最终结果:")
    print(f"  新增案例: {result['new_cases']} 例")
    print(f"  累计总数: {result['total_cases']} 例")
    print(f"  目标达成: {'✅' if result['achieved'] else '❌'}")
    
    if not result['achieved']:
        print(f"\n💡 提示: 当前案例库已包含所有可用案例")
        print(f"   建议：联系命理社群获取更多案例")
    
    return result


if __name__ == "__main__":
    main()
