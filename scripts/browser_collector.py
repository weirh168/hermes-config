#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
命理案例浏览器采集器 - 使用Playwright
支持：百度、知乎、Bing搜索
"""

import json
import re
import time
import asyncio
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional
from playwright.sync_api import sync_playwright, Page, Response

class MingliBrowserCollector:
    """命理案例浏览器采集器"""
    
    def __init__(self):
        self.data_dir = Path("C:/Users/P15/AppData/Local/hermes/data/case_collector")
        self.main_library = Path("C:/Users/P15/AppData/Local/hermes/profiles/weixin-bazi/scripts/mingli_private_tutor/data/case_master_unified.json")
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        # 加载现有案例
        self.library_cases = self._load_library()
        self.existing_bazis = {c.get('bazi') for c in self.library_cases if c.get('bazi')}
        
        # 采集目标
        self.target_count = 100
        self.new_cases = []
        
        # 浏览器配置
        self.headless = True  # 无头模式
        self.timeout = 30000
    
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
            'version': '3.4',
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
    
    def _add_case(self, case: Dict):
        """添加案例"""
        bazi = case.get('bazi', '')
        if bazi and not self._is_duplicate(bazi):
            self.existing_bazis.add(bazi)
            self.new_cases.append(case)
    
    def search_bing(self, query: str, max_results: int = 10) -> List[Dict]:
        """从Bing搜索采集"""
        cases = []
        
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=self.headless)
            context = browser.new_context(
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            )
            page = context.new_page()
            
            try:
                print(f"  🌐 搜索Bing: {query}")
                page.goto(f"https://www.bing.com/search?q={query}", timeout=self.timeout)
                time.sleep(2)
                
                # 提取搜索结果
                links = page.query_selector_all('h2 a')
                for i, link in enumerate(links[:max_results]):
                    try:
                        href = link.get_attribute('href')
                        title = link.inner_text()
                        
                        if href and 'bing.com' not in href:
                            print(f"    🔗 {i+1}. {title[:50]}")
                            
                            # 访问链接获取内容
                            case = self._scrape_article(page, href, query)
                            if case:
                                cases.append(case)
                                self._add_case(case)
                        
                        if len(cases) >= self.target_count:
                            break
                        
                    except Exception as e:
                        print(f"    ⚠️ 提取失败: {e}")
            
            except Exception as e:
                print(f"  ⚠️ Bing搜索失败: {e}")
            
            finally:
                browser.close()
        
        return cases
    
    def _scrape_article(self, original_page: Page, url: str, query: str) -> Optional[Dict]:
        """采集文章内容"""
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=self.headless)
            context = browser.new_context(
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            )
            page = context.new_page()
            
            try:
                print(f"    📄 访问: {url[:60]}...")
                page.goto(url, timeout=self.timeout)
                time.sleep(3)
                
                # 提取文本内容
                content = page.inner_text('body')[:5000]
                
                if not content or len(content) < 200:
                    return None
                
                # 提取八字
                bazi = self._extract_bazi(content)
                if not bazi:
                    return None
                
                # 检查重复
                if self._is_duplicate(bazi):
                    return None
                
                # 构建案例
                case = {
                    'id': len(self.library_cases) + len(self.new_cases) + 1,
                    'source': f'网络:{url}',
                    'content': content,
                    'bazi': bazi,
                    'quality_score': 0.7,
                    'collected_at': datetime.now().isoformat(),
                    'status': 'collected'
                }
                
                return case
            
            except Exception as e:
                print(f"    ⚠️ 采集失败: {e}")
                return None
            
            finally:
                browser.close()
    
    def run_collection(self) -> Dict:
        """执行采集"""
        print("\n" + "="*70)
        print(f"🕷️  命理案例浏览器采集器 v1.0")
        print(f"⏰ 执行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"🎯 目标: {self.target_count} 例")
        print(f"📊 当前总数: {len(self.library_cases)} 例")
        print("="*70)
        
        # 搜索关键词
        keywords = [
            "八字案例 真实反馈",
            "命理实战案例 效果",
            "盲派命理 案例分享",
            "八字预测 应验案例",
            "命理咨询 客户反馈",
            "八字分析 测试结果",
            "传统命理 实战记录",
            "子平命理 案例验证"
        ]
        
        total_new = 0
        
        for keyword in keywords:
            if len(self.new_cases) >= self.target_count:
                break
            
            print(f"\n🔍 搜索关键词: {keyword}")
            cases = self.search_bing(keyword, max_results=5)
            total_new += len(cases)
            
            print(f"  📈 当前进度: {len(self.new_cases)}/{self.target_count} 例")
            time.sleep(1)
        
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
            print(f"\n⚠️ 未采集到新案例（可能网络受限或无匹配内容）")
            return {
                'new_cases': 0,
                'total_cases': len(self.library_cases),
                'target': self.target_count,
                'achieved': False
            }


def main():
    collector = MingliBrowserCollector()
    result = collector.run_collection()
    
    print("\n📊 最终结果:")
    print(f"  新增案例: {result['new_cases']} 例")
    print(f"  累计总数: {result['total_cases']} 例")
    print(f"  目标达成: {'✅' if result['achieved'] else '❌'}")
    
    return result


if __name__ == "__main__":
    main()
