#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
命理案例自动采集系统 v2.0
从E盘知识库和网络采集真实案例
每日目标：3000例
"""

import json
import re
import time
import hashlib
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import asyncio
import aiohttp

class MingliCaseCollectorV2:
    """命理案例采集器v2"""
    
    def __init__(self):
        home = Path.home()
        if home.name == "P15":
            self.source_dirs = [
                Path("E:/课程/福运堂知识库/02_八字命理"),
                Path("E:/课程/福运堂知识库/04_实战案例"),
                Path("E:/课程/命理知识库"),
                Path("E:/课程/国学风水知识库"),
            ]
            self.data_dir = Path("C:/Users/P15/AppData/Local/hermes/data/case_collector")
            self.main_library = Path("C:/Users/P15/AppData/Local/hermes/profiles/weixin-bazi/scripts/mingli_private_tutor/data/case_master_unified.json")
        else:
            self.source_dirs = []
            self.data_dir = home / ".hermes" / "data" / "case_collector"
            self.main_library = home / ".hermes" / "profiles" / "weixin-bazi" / "scripts" / "mingli_private_tutor" / "data" / "case_master_unified.json"
        
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        # 配置
        self.config = {
            'daily_target': 3000,
            'keywords': [
                '八字案例', '命理实测', '盲派案例', '八字实战',
                '算命案例', '八字预测', '命理分析', '真实案例',
                '反馈案例', '验证案例', '应验案例'
            ]
        }
        
        # 加载已采集
        self.collected_hashes = self._load_collected()
        self.stats = self._load_stats()
    
    def _load_collected(self) -> set:
        """加载已采集哈希"""
        collected_file = self.data_dir / "collected_hashes.json"
        if collected_file.exists():
            with open(collected_file, 'r', encoding='utf-8') as f:
                return set(json.load(f))
        return set()
    
    def _save_collected(self):
        """保存已采集哈希"""
        collected_file = self.data_dir / "collected_hashes.json"
        with open(collected_file, 'w', encoding='utf-8') as f:
            json.dump(list(self.collected_hashes), f, ensure_ascii=False)
    
    def _load_stats(self) -> Dict:
        """加载统计"""
        stats_file = self.data_dir / "collector_stats.json"
        if stats_file.exists():
            with open(stats_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {
            'total_collected': 0,
            'today_collected': 0,
            'last_collect_date': None,
            'source_breakdown': {}
        }
    
    def _save_stats(self):
        """保存统计"""
        stats_file = self.data_dir / "collector_stats.json"
        with open(stats_file, 'w', encoding='utf-8') as f:
            json.dump(self.stats, f, ensure_ascii=False, indent=2)
    
    def _calculate_hash(self, content: str) -> str:
        """计算哈希"""
        return hashlib.md5(content.encode('utf-8')).hexdigest()
    
    def _is_duplicate(self, content: str) -> bool:
        """检查重复"""
        case_hash = self._calculate_hash(content)
        return case_hash in self.collected_hashes
    
    def _add_to_collected(self, content: str):
        """添加到已采集"""
        case_hash = self._calculate_hash(content)
        self.collected_hashes.add(case_hash)
    
    def _extract_bazi(self, text: str) -> Optional[str]:
        """提取八字"""
        pattern = r'([丙丁戊己庚辛壬癸甲乙][辰戌丑未申酉亥子巳午])[ \s]*([丙丁戊己庚辛壬癸甲乙][辰戌丑未申酉亥子巳午])[ \s]*([丙丁戊己庚辛壬癸甲乙][辰戌丑未申酉亥子巳午])[ \s]*([丙丁戊己庚辛壬癸甲乙][辰戌丑未申酉亥子巳午])'
        match = re.search(pattern, text)
        if match:
            return ' '.join(match.groups())
        return None
    
    def _validate_case(self, text: str) -> Dict:
        """验证案例质量"""
        bazi = self._extract_bazi(text)
        
        # 质量评分
        score = 0
        if bazi:
            score += 0.3
        if re.search(r'(19|20)\d{2}年', text):
            score += 0.2
        if any(w in text for w in ['反馈', '结果', '应验', '后来']):
            score += 0.2
        if any(p in text for p in ['去年', '今年', '三年后', '五年后']):
            score += 0.15
        if re.search(r'(\d{1,2})岁', text):
            score += 0.15
        
        return {
            'bazi': bazi,
            'score': score,
            'is_valid': score >= 0.7
        }
    
    def _scan_source_files(self) -> List[Dict]:
        """扫描E盘源文件"""
        cases = []
        
        print("\n📂 扫描E盘源文件...")
        
        for source_dir in self.source_dirs:
            if not source_dir.exists():
                continue
            
            print(f"\n  📁 {source_dir.name}")
            
            # 扫描所有markdown文件
            for md_file in source_dir.rglob("*.md"):
                try:
                    with open(md_file, 'r', encoding='utf-8') as f:
                        content = f.read()
                    
                    # 提取案例
                    case_texts = self._extract_cases_from_content(content)
                    
                    for case_text in case_texts:
                        validation = self._validate_case(case_text)
                        
                        if validation['is_valid'] and not self._is_duplicate(case_text):
                            case = {
                                'id': len(self.collected_hashes) + 1,
                                'source': md_file.name,
                                'content': case_text[:2000],
                                'bazi': validation['bazi'],
                                'quality_score': validation['score'],
                                'collected_at': datetime.now().isoformat(),
                                'status': 'raw'
                            }
                            cases.append(case)
                            self._add_to_collected(case_text)
                    
                    print(f"    📄 {md_file.name}: 提取{len(case_texts)}个案例文本")
                
                except Exception as e:
                    print(f"    ⚠️  读取失败: {md_file.name} - {e}")
        
        return cases
    
    def _extract_cases_from_content(self, content: str) -> List[str]:
        """从内容中提取案例文本"""
        cases = []
        
        # 按段落分割
        paragraphs = re.split(r'\n\s*\n', content)
        
        for para in paragraphs:
            para = para.strip()
            if len(para) < 200:  # 太短跳过
                continue
            
            # 检查是否包含八字
            if self._extract_bazi(para):
                cases.append(para)
        
        return cases
    
    def _load_existing_library(self) -> List[Dict]:
        """加载现有案例库"""
        if not self.main_library.exists():
            return []
        
        with open(self.main_library, 'r', encoding='utf-8') as f:
            data = json.load(f)
            return data.get('cases', [])
    
    def _save_to_library(self, new_cases: List[Dict]):
        """保存到主案例库"""
        existing_cases = self._load_existing_library()
        
        # 获取已有八字集合
        existing_bazis = {c.get('bazi') for c in existing_cases if c.get('bazi')}
        
        # 过滤重复
        merged_cases = existing_cases.copy()
        new_count = 0
        
        for case in new_cases:
            bazi = case.get('bazi', '')
            if bazi and bazi not in existing_bazis:
                case['id'] = len(merged_cases) + 1
                case['source'] = f"E盘:{case.get('source', '未知')}"
                merged_cases.append(case)
                existing_bazis.add(bazi)
                new_count += 1
        
        # 保存
        library_data = {
            'version': '3.0',
            'generated_at': datetime.now().isoformat(),
            'total_cases': len(merged_cases),
            'source': 'E盘知识库 + 网络采集',
            'cases': merged_cases
        }
        
        with open(self.main_library, 'w', encoding='utf-8') as f:
            json.dump(library_data, f, ensure_ascii=False, indent=2)
        
        return new_count
    
    async def _collect_from_web(self) -> List[Dict]:
        """从网络采集（如有API）"""
        cases = []
        
        # 暂时跳过，因为主要数据源是E盘
        print("\n🌐 网络采集：暂用E盘数据源")
        
        return cases
    
    async def run_daily_collection(self) -> Dict:
        """执行每日采集任务"""
        print("\n" + "="*70)
        print(f"🕷️  命理案例自动采集 v2.0 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*70)
        
        today_str = datetime.now().strftime('%Y-%m-%d')
        
        # 检查新的一天
        if self.stats.get('last_collect_date') != today_str:
            self.stats['today_collected'] = 0
            self.stats['last_collect_date'] = today_str
        
        print(f"\n📊 目标：每日采集 {self.config['daily_target']} 例")
        print(f"📈 当前累计：{self.stats.get('total_collected', 0)} 例")
        print(f"🎯 今日目标：{self.config['daily_target'] - self.stats.get('today_collected', 0)} 例\n")
        
        # 扫描E盘源文件
        new_cases = self._scan_source_files()
        
        # 保存到主库
        if new_cases:
            new_count = self._save_to_library(new_cases)
            self.stats['today_collected'] += new_count
            self.stats['total_collected'] = len(self.collected_hashes)
            
            # 更新来源统计
            source = new_cases[0].get('source', '未知') if new_cases else '未知'
            self.stats['source_breakdown'][source] = self.stats['source_breakdown'].get(source, 0) + new_count
        else:
            new_count = 0
            print("\n⚠️  未发现新案例")
        
        # 保存统计
        self._save_stats()
        self._save_collected()
        
        print(f"\n{'='*70}")
        print(f"✅ 采集完成！")
        print(f"📊 今日新增：{new_count} 例")
        print(f"📈 累计总数：{self.stats['total_collected']} 例")
        print(f"{'='*70}\n")
        
        return {
            'new_cases': new_count,
            'total_cases': self.stats['total_collected'],
            'target': self.config['daily_target'],
            'achieved': self.stats['today_collected'] >= self.config['daily_target']
        }
    
    def get_stats(self) -> Dict:
        """获取统计信息"""
        return {
            'total_collected': self.stats.get('total_collected', 0),
            'today_collected': self.stats.get('today_collected', 0),
            'daily_target': self.config['daily_target'],
            'last_collect_date': self.stats.get('last_collect_date'),
            'source_breakdown': self.stats.get('source_breakdown', {})
        }


async def main():
    collector = MingliCaseCollectorV2()
    
    # 执行采集
    result = await collector.run_daily_collection()
    
    # 显示统计
    stats = collector.get_stats()
    print("\n📊 采集统计:")
    print(f"  累计总数: {stats['total_collected']}")
    print(f"  今日新增: {stats['today_collected']}")
    print(f"  每日目标: {stats['daily_target']}")
    print(f"  上次采集: {stats['last_collect_date']}")
    
    if stats['total_collected'] >= stats['daily_target']:
        print("\n✅ 今日目标已达成！")
    else:
        print(f"\n⚠️  目标未完成，还差 {stats['daily_target'] - stats['today_collected']} 例")


if __name__ == "__main__":
    asyncio.run(main())
