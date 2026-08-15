#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
命理案例网络采集器 - 使用免费大模型
目标：每日3000例真实案例
"""

import json
import re
import time
import hashlib
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional
import asyncio
import aiohttp
import urllib.request
import urllib.parse
import ssl

class MingliWebCollector:
    """命理案例网络采集器"""
    
    def __init__(self):
        self.data_dir = Path("C:/Users/P15/AppData/Local/hermes/data/case_collector")
        self.main_library = Path("C:/Users/P15/AppData/Local/hermes/profiles/weixin-bazi/scripts/mingli_private_tutor/data/case_master_unified.json")
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        # 已加载的案例库
        self.library_cases = self._load_library()
        self.existing_bazis = {c.get('bazi') for c in self.library_cases if c.get('bazi')}
        
        # 关键词
        self.keywords = [
            "八字案例", "命理实测", "盲派案例", "八字实战",
            "算命案例", "八字预测", "命理分析", "真实案例",
            "反馈案例", "验证案例", "应验案例", "八字算命",
            "命理测试", "八字分析", "命理解读"
        ]
        
        # 目标
        self.target_count = 100  # 验证用100例
    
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
            'version': '3.0',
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
    
    def _validate_case(self, text: str) -> Dict:
        """验证案例质量"""
        bazi = self._extract_bazi(text)
        
        # 质量评分
        score = 0
        if bazi:
            score += 0.3
        if re.search(r'(19|20)\d{2}年', text):
            score += 0.2
        if any(w in text for w in ['反馈', '结果', '应验', '后来', '验证', '测试']):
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
    
    def _is_duplicate(self, bazi: str) -> bool:
        """检查重复"""
        return bazi in self.existing_bazis
    
    def _add_to_library(self, case: Dict):
        """添加到案例库"""
        bazi = case.get('bazi', '')
        if bazi:
            self.existing_bazis.add(bazi)
    
    def _search_baidu(self, keyword: str, max_pages: int = 3) -> List[str]:
        """搜索百度（免费API）"""
        cases = []
        
        try:
            # 百度搜索URL（使用百度首页）
            search_url = f"https://www.baidu.com/s?wd={urllib.parse.quote(keyword)}&rn=20"
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            req = urllib.request.Request(search_url, headers=headers)
            ssl_context = ssl.create_default_context()
            ssl_context.check_hostname = False
            ssl_context.verify_mode = ssl.CERT_NONE
            
            with urllib.request.urlopen(req, context=ssl_context, timeout=10) as response:
                html = response.read().decode('utf-8', errors='ignore')
                
                # 提取搜索结果
                results = re.findall(r'<div[^>]*class="c-abstract"[^>]*>(.*?)</div>', html, re.DOTALL)
                
                for result in results[:10]:
                    # 清理HTML标签
                    text = re.sub(r'<[^>]+>', '', result)
                    text = text.strip()
                    
                    if len(text) > 100:
                        cases.append(text)
                        
        except Exception as e:
            print(f"  ⚠️ 搜索失败: {e}")
        
        return cases
    
    def _search_zhihu(self, keyword: str, max_pages: int = 2) -> List[str]:
        """搜索知乎"""
        cases = []
        
        try:
            search_url = f"https://www.zhihu.com/search?type=content&q={urllib.parse.quote(keyword)}"
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            req = urllib.request.Request(search_url, headers=headers)
            ssl_context = ssl.create_default_context()
            ssl_context.check_hostname = False
            ssl_context.verify_mode = ssl.CERT_NONE
            
            with urllib.request.urlopen(req, context=ssl_context, timeout=10) as response:
                html = response.read().decode('utf-8', errors='ignore')
                
                # 提取内容
                results = re.findall(r'<div[^>]*class="RichText[^"]*"[^>]*>(.*?)</div>', html, re.DOTALL)
                
                for result in results[:5]:
                    text = re.sub(r'<[^>]+>', '', result)
                    text = text.strip()
                    
                    if len(text) > 100:
                        cases.append(text)
                        
        except Exception as e:
            print(f"  ⚠️ 知乎搜索失败: {e}")
        
        return cases
    
    def _extract_cases_from_text(self, text: str) -> List[Dict]:
        """从文本中提取案例"""
        cases = []
        
        # 按段落分割
        paragraphs = re.split(r'\n\s*\n', text)
        
        for para in paragraphs:
            para = para.strip()
            if len(para) < 200:
                continue
            
            # 检查是否包含八字
            bazi = self._extract_bazi(para)
            if bazi:
                validation = self._validate_case(para)
                
                if validation['is_valid'] and not self._is_duplicate(bazi):
                    case = {
                        'id': len(self.library_cases) + len(cases) + 1,
                        'source': '网络采集',
                        'content': para[:2000],
                        'bazi': bazi,
                        'quality_score': validation['score'],
                        'collected_at': datetime.now().isoformat(),
                        'status': 'collected'
                    }
                    cases.append(case)
                    self._add_to_library(case)
        
        return cases
    
    async def _collect_from_web(self) -> List[Dict]:
        """从网络采集案例"""
        all_cases = []
        
        print("\n🌐 开始网络采集...")
        
        # 搜索多个关键词
        for keyword in self.keywords[:5]:  # 先测试前5个
            print(f"\n  🔍 搜索: {keyword}")
            
            # 搜索百度
            baidu_results = self._search_baidu(keyword)
            print(f"     百度: {len(baidu_results)}条")
            
            # 搜索知乎
            zhihu_results = self._search_zhihu(keyword)
            print(f"     知乎: {len(zhihu_results)}条")
            
            # 提取案例
            for text in baidu_results + zhihu_results:
                cases = self._extract_cases_from_text(text)
                all_cases.extend(cases)
                print(f"     提取: {len(cases)}个案例")
            
            # 检查是否达到目标
            if len(all_cases) >= self.target_count:
                print(f"\n  ✅ 已达到目标 {self.target_count} 例")
                break
            
            # 延迟避免被封
            time.sleep(1)
        
        return all_cases
    
    def _collect_from_existing_sources(self) -> List[Dict]:
        """从现有数据源提取案例"""
        cases = []
        
        # 扫描E盘
        source_dirs = [
            Path("E:/课程/福运堂知识库/02_八字命理"),
            Path("E:/课程/福运堂知识库/04_实战案例"),
            Path("E:/课程/命理知识库"),
        ]
        
        print("\n📂 扫描本地知识库...")
        
        for source_dir in source_dirs:
            if not source_dir.exists():
                continue
            
            print(f"\n  📁 {source_dir.name}")
            
            for md_file in source_dir.rglob("*.md"):
                try:
                    with open(md_file, 'r', encoding='utf-8') as f:
                        content = f.read()
                    
                    # 提取案例
                    extracted = self._extract_cases_from_file(content, md_file.name)
                    cases.extend(extracted)
                    
                    if extracted:
                        print(f"    📄 {md_file.name}: 提取{len(extracted)}个案例")
                
                except Exception as e:
                    print(f"    ⚠️ 读取失败: {md_file.name} - {e}")
        
        return cases
    
    def _extract_cases_from_file(self, content: str, source: str) -> List[Dict]:
        """从文件提取案例"""
        cases = []
        
        # 按段落分割
        paragraphs = re.split(r'\n\s*\n', content)
        
        for para in paragraphs:
            para = para.strip()
            if len(para) < 200:
                continue
            
            bazi = self._extract_bazi(para)
            if bazi and not self._is_duplicate(bazi):
                validation = self._validate_case(para)
                
                if validation['is_valid']:
                    case = {
                        'id': len(self.library_cases) + 1,
                        'source': f"E盘:{source}",
                        'content': para[:2000],
                        'bazi': bazi,
                        'quality_score': validation['score'],
                        'collected_at': datetime.now().isoformat(),
                        'status': 'collected'
                    }
                    cases.append(case)
                    self._add_to_library(case)
        
        return cases
    
    async def run_collection(self) -> Dict:
        """执行采集任务"""
        print("\n" + "="*70)
        print(f"🕷️  命理案例网络采集器 v1.0")
        print(f"⏰ 执行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"🎯 目标: {self.target_count} 例")
        print("="*70)
        
        # 先收集已有案例
        existing_cases = self._collect_from_existing_sources()
        print(f"\n📊 本地提取: {len(existing_cases)} 例")
        
        # 网络采集
        web_cases = await self._collect_from_web()
        print(f"🌐 网络采集: {len(web_cases)} 例")
        
        # 合并所有案例
        all_new_cases = existing_cases + web_cases
        
        if all_new_cases:
            # 更新案例库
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
    collector = MingliWebCollector()
    
    # 执行采集
    result = await collector.run_collection()
    
    # 显示结果
    print("\n📊 采集结果:")
    print(f"  新增案例: {result['new_cases']} 例")
    print(f"  累计总数: {result['total_cases']} 例")
    print(f"  目标达成: {'✅' if result['achieved'] else '❌'}")
    
    return result


if __name__ == "__main__":
    asyncio.run(main())
