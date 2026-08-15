#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
命理案例批量采集器 - 目标500例
"""

import json
import re
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional

class BatchMingliCollector:
    """批量命理案例采集器"""
    
    def __init__(self):
        self.data_dir = Path("C:/Users/P15/AppData/Local/hermes/data/case_collector")
        self.main_library = Path("C:/Users/P15/AppData/Local/hermes/profiles/weixin-bazi/scripts/mingli_private_tutor/data/case_master_unified.json")
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        # 加载现有案例库
        self.library_cases = self._load_library()
        self.existing_bazis = {c.get('bazi') for c in self.library_cases if c.get('bazi')}
        
        # 目标
        self.target_count = 500
        self.new_cases = []
    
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
            'version': '3.2',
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
            self.new_cases.append(case)
    
    def _extract_cases_from_content(self, content: str, source: str) -> int:
        """从内容提取案例"""
        count = 0
        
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
            
            # 构建案例
            case = {
                'id': len(self.library_cases) + count + 1,
                'source': f"E盘:{source}",
                'content': para[:2000],
                'bazi': bazi,
                'quality_score': 0.8,
                'collected_at': datetime.now().isoformat(),
                'status': 'collected'
            }
            self._add_to_library(case)
            count += 1
            
            # 达到目标停止
            if len(self.new_cases) >= self.target_count:
                break
        
        return count
    
    def _collect_from_source(self, source_dir: Path, source_name: str, patterns: List[str] = None) -> int:
        """从指定目录采集"""
        if not source_dir.exists():
            print(f"  ⚠️ {source_name}目录不存在")
            return 0
        
        print(f"\n📂 扫描: {source_name}")
        print(f"   路径: {source_dir}")
        
        total_count = 0
        
        # 扫描文件
        if patterns:
            files = []
            for pattern in patterns:
                files.extend(source_dir.rglob(f"*{pattern}*.md"))
        else:
            files = list(source_dir.rglob("*.md"))
        
        # 去重文件列表
        files = list(set(files))
        
        for md_file in files:
            if len(self.new_cases) >= self.target_count:
                break
            
            try:
                with open(md_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                count = self._extract_cases_from_content(content, md_file.name)
                total_count += count
                
                if count > 0:
                    print(f"    📄 {md_file.name}: +{count}例")
                
            except Exception as e:
                print(f"    ⚠️ 读取失败: {md_file.name} - {e}")
        
        print(f"  ✅ {source_name}: 新增{total_count}例")
        return total_count
    
    def run_collection(self) -> Dict:
        """执行批量采集"""
        print("\n" + "="*70)
        print(f"🕷️  命理案例批量采集器 v2.0")
        print(f"⏰ 执行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"🎯 目标: {self.target_count} 例")
        print(f"📊 当前总数: {len(self.library_cases)} 例")
        print("="*70)
        
        total_new = 0
        
        # 定义采集源和模式
        sources = [
            # 历史命例库（最大来源）
            (Path("E:/课程/福运堂知识库/02_八字命理/历代命例库"), "历代命例库", None),
            
            # 盲派学校（大量案例）
            (Path("E:/课程/福运堂知识库/02_八字命理/BlindSchool"), "盲派学校", None),
            
            # 京南系列
            (Path("E:/课程/福运堂知识库/02_八字命理/BlindSchool"), "京南系列", ["京南", "369"]),
            
            # 素水命理
            (Path("E:/课程/福运堂知识库/02_八字命理"), "素水命理", ["素水"]),
            
            # 其他命理资料
            (Path("E:/课程/福运堂知识库/02_八字命理"), "八字命理综合", None),
            
            # 实战案例
            (Path("E:/课程/福运堂知识库/04_实战案例"), "实战案例", None),
            
            # 命理知识库
            (Path("E:/课程/命理知识库"), "命理知识库", None),
            
            # 姓名学案例
            (Path("E:/课程/福运堂知识库/05_姓名学"), "姓名学案例", None),
        ]
        
        for source_dir, source_name, patterns in sources:
            if len(self.new_cases) >= self.target_count:
                break
            
            count = self._collect_from_source(source_dir, source_name, patterns)
            total_new += count
            
            print(f"  📈 当前进度: {len(self.new_cases)}/{self.target_count} 例")
        
        # 更新案例库
        if self.new_cases:
            self.library_cases.extend(self.new_cases)
            self._save_library(self.library_cases)
            
            print(f"\n{'='*70}")
            print(f"✅ 采集完成！")
            print(f"📊 新增案例: {len(self.new_cases)} 例")
            print(f"📈 累计总数: {len(self.library_cases)} 例")
            print(f"🎯 目标达成: {'✅' if len(self.new_cases) >= self.target_count else '❌'}")
            print(f"{'='*70}\n")
            
            return {
                'new_cases': len(self.new_cases),
                'total_cases': len(self.library_cases),
                'target': self.target_count,
                'achieved': len(self.new_cases) >= self.target_count
            }
        else:
            print("\n⚠️ 未发现新案例")
            return {
                'new_cases': 0,
                'total_cases': len(self.library_cases),
                'target': self.target_count,
                'achieved': False
            }


def main():
    collector = BatchMingliCollector()
    result = collector.run_collection()
    
    print("\n📊 最终结果:")
    print(f"  新增案例: {result['new_cases']} 例")
    print(f"  累计总数: {result['total_cases']} 例")
    print(f"  目标达成: {'✅' if result['achieved'] else '❌'}")
    
    return result


if __name__ == "__main__":
    main()
