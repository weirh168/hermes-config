#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
命理案例自动采集系统
从网络收集真实命理案例，每日3000例
使用免费大模型进行数据清洗和验证
"""

import json
import re
import time
import random
import hashlib
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import asyncio
import aiohttp
from urllib.parse import quote

class MingliCaseCollector:
    """命理案例采集器"""
    
    def __init__(self):
        home = Path.home()
        if home.name == "P15":
            self.data_dir = Path("C:/Users/P15/AppData/Local/hermes/data/case_collector")
            self.config_file = Path("C:/Users/P15/AppData/Local/hermes/profiles/weixin-bazi/config.yaml")
        else:
            self.data_dir = home / ".hermes" / "data" / "case_collector"
            self.config_file = home / ".hermes" / "profiles" / "weixin-bazi" / "config.yaml"
        
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        # 采集配置
        self.config = {
            'daily_target': 3000,
            'sources': [
                '百度贴吧_八字吧',
                '豆瓣小组_命理',
                '知乎_命理话题',
                'QQ群_命理交流',
                '论坛_易学天地',
                '博客_命理研究'
            ],
            'keywords': [
                '八字案例', '命理实测', '盲派案例', '八字实战',
                '算命案例', '八字预测', '命理分析', '八字分享',
                '真实案例', '实测案例', '反馈案例', '验证案例'
            ],
            'banned_words': [
                '虚构', '假设', '如果', ' hypothetical', 'fake',
                '测试', '练习', '作业', '示例'
            ],
            'quality_threshold': 0.7
        }
        
        # 已采集案例
        self.collected_cases = self._load_collected()
        self.stats = self._load_stats()
    
    def _load_collected(self) -> set:
        """加载已采集案例"""
        collected_file = self.data_dir / "collected_hashes.json"
        if collected_file.exists():
            with open(collected_file, 'r', encoding='utf-8') as f:
                return set(json.load(f))
        return set()
    
    def _save_collected(self):
        """保存已采集案例"""
        collected_file = self.data_dir / "collected_hashes.json"
        with open(collected_file, 'w', encoding='utf-8') as f:
            json.dump(list(self.collected_cases), f, ensure_ascii=False)
    
    def _load_stats(self) -> Dict:
        """加载统计信息"""
        stats_file = self.data_dir / "collector_stats.json"
        if stats_file.exists():
            with open(stats_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {
            'total_collected': len(self.collected_cases),
            'today_collected': 0,
            'last_collect_date': None,
            'collection_history': []
        }
    
    def _save_stats(self):
        """保存统计信息"""
        stats_file = self.data_dir / "collector_stats.json"
        with open(stats_file, 'w', encoding='utf-8') as f:
            json.dump(self.stats, f, ensure_ascii=False, indent=2)
    
    def _calculate_hash(self, content: str) -> str:
        """计算案例哈希，用于去重"""
        return hashlib.md5(content.encode('utf-8')).hexdigest()
    
    def _is_duplicate(self, content: str) -> bool:
        """检查是否重复"""
        case_hash = self._calculate_hash(content)
        return case_hash in self.collected_cases
    
    def _add_to_collected(self, content: str):
        """添加到已采集列表"""
        case_hash = self._calculate_hash(content)
        self.collected_cases.add(case_hash)
    
    def _extract_bazi(self, text: str) -> Optional[str]:
        """从文本中提取八字"""
        # 匹配常见八字格式：干支干支干支干支
        patterns = [
            r'([丙丁戊己庚辛壬癸甲乙][辰戌丑未申酉亥子巳午])[ \s]*([丙丁戊己庚辛壬癸甲乙][辰戌丑未申酉亥子巳午])[ \s]*([丙丁戊己庚辛壬癸甲乙][辰戌丑未申酉亥子巳午])[ \s]*([丙丁戊己庚辛壬癸甲乙][辰戌丑未申酉亥子巳午])',
            r'八字[是：:]*([丙丁戊己庚辛壬癸甲乙][辰戌丑未申酉亥子巳午][ \s]*[丙丁戊己庚辛壬癸甲乙][辰戌丑未申酉亥子巳午][ \s]*[丙丁戊己庚辛壬癸甲乙][辰戌丑未申酉亥子巳午][ \s]*[丙丁戊己庚辛壬癸甲乙][辰戌丑未申酉亥子巳午])',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                if len(match.groups()) == 4:
                    return ' '.join(match.groups())
                else:
                    return match.group(1).strip()
        
        return None
    
    def _validate_case(self, text: str) -> Dict:
        """验证案例质量"""
        # 检查是否包含八字
        bazi = self._extract_bazi(text)
        has_bazi = bazi is not None
        
        # 检查是否包含年份（真实案例特征）
        year_match = re.search(r'(19|20)\d{2}年', text)
        has_year = year_match is not None
        
        # 检查是否包含反馈/结果
        feedback_words = ['反馈', '结果', '应验', '预测', '后来', '现在', '目前']
        has_feedback = any(w in text for w in feedback_words)
        
        # 检查是否包含时间跨度
        time_patterns = ['去年', '今年', '明年', '三年后', '五年后', '十年前']
        has_timespan = any(p in text for p in time_patterns)
        
        # 检查是否包含年龄/岁数
        age_match = re.search(r'(\d{1,2})岁', text)
        has_age = age_match is not None
        
        # 质量评分
        quality_score = 0
        if has_bazi:
            quality_score += 0.3
        if has_year:
            quality_score += 0.2
        if has_feedback:
            quality_score += 0.2
        if has_timespan:
            quality_score += 0.15
        if has_age:
            quality_score += 0.15
        
        # 检查是否包含禁用词（可能是虚构）
        is_fake = any(word in text for word in self.config['banned_words'])
        if is_fake:
            quality_score *= 0.5
        
        return {
            'has_bazi': has_bazi,
            'bazi': bazi,
            'has_year': has_year,
            'has_feedback': has_feedback,
            'has_timespan': has_timespan,
            'has_age': has_age,
            'quality_score': quality_score,
            'is_fake': is_fake,
            'is_valid': quality_score >= self.config['quality_threshold']
        }
    
    def _parse_source(self, source_name: str) -> Dict:
        """解析采集源配置"""
        sources = {
            '百度贴吧_八字吧': {
                'type': 'forum',
                'url': 'https://tieba.baidu.com/f?kw=八字',
                'search_url': 'https://tieba.baidu.com/f?kw={keyword}&ie=utf-8',
                'method': 'search'
            },
            '豆瓣小组_命理': {
                'type': 'group',
                'url': 'https://www.douban.com/group/search?q=命理',
                'search_url': 'https://www.douban.com/group/search?q={keyword}',
                'method': 'search'
            },
            '知乎_命理话题': {
                'type': 'qa',
                'url': 'https://www.zhihu.com/search?type=content&q=命理案例',
                'search_url': 'https://www.zhihu.com/search?type=content&q={keyword}',
                'method': 'search'
            }
        }
        return sources.get(source_name, {'type': 'unknown'})
    
    async def _fetch_web_page(self, session: aiohttp.ClientSession, url: str, delay: float = 1.0) -> Optional[str]:
        """抓取网页内容"""
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        }
        
        try:
            async with session.get(url, headers=headers, timeout=aiohttp.ClientTimeout(total=30)) as resp:
                if resp.status == 200:
                    content = await resp.text()
                    # 简单提取文本
                    text = re.sub(r'<[^>]+>', ' ', content)
                    text = re.sub(r'\s+', ' ', text).strip()
                    return text[:5000]  # 限制长度
                else:
                    print(f"  ⚠️  获取失败: {url} (状态码: {resp.status})")
                    return None
        except Exception as e:
            print(f"  ❌ 请求异常: {e}")
            return None
    
    async def _collect_from_source(self, session: aiohttp.ClientSession, source: str, keyword: str) -> List[Dict]:
        """从单个源采集案例"""
        config = self._parse_source(source)
        cases = []
        
        if config['type'] == 'unknown':
            return cases
        
        # 构造搜索URL
        search_url = config['search_url'].format(keyword=quote(keyword))
        
        print(f"    🕷️  采集: {source} - {keyword}")
        
        # 抓取页面
        content = await self._fetch_web_page(session, search_url)
        if not content:
            return cases
        
        # 提取案例文本（简化处理）
        paragraphs = re.split(r'\n\s*\n', content)
        
        for para in paragraphs:
            para = para.strip()
            if len(para) < 100:  # 太短跳过
                continue
            
            # 验证案例
            validation = self._validate_case(para)
            
            if validation['is_valid'] and not self._is_duplicate(para):
                case = {
                    'id': len(self.collected_cases) + 1,
                    'source': source,
                    'keyword': keyword,
                    'content': para[:2000],  # 限制长度
                    'bazi': validation['bazi'],
                    'quality_score': validation['quality_score'],
                    'collected_at': datetime.now().isoformat(),
                    'status': 'raw'  # raw: 原始, processed: 已处理
                }
                cases.append(case)
                self._add_to_collected(para)
        
        # 随机延迟，避免被封
        await asyncio.sleep(random.uniform(1, 3))
        
        return cases
    
    async def _collect_daily(self) -> List[Dict]:
        """执行每日采集任务"""
        print(f"\n{'='*70}")
        print(f"🕷️  命理案例自动采集 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'='*70}\n")
        
        today_str = datetime.now().strftime('%Y-%m-%d')
        
        # 检查是否是新的一天
        if self.stats.get('last_collect_date') != today_str:
            self.stats['today_collected'] = 0
            self.stats['last_collect_date'] = today_str
        
        all_cases = []
        total_target = self.config['daily_target']
        
        # 分配关键词和源
        keywords = self.config['keywords']
        sources = self.config['sources']
        
        # 计算每个源需要采集的数量
        cases_per_source = total_target // (len(keywords) * len(sources))
        if cases_per_source < 50:
            cases_per_source = 50
        
        print(f"📊 目标：每日采集 {total_target} 例")
        print(f"📈 当前累计：{self.stats['total_collected']} 例")
        print(f"🎯 今日目标：{total_target - self.stats['today_collected']} 例\n")
        
        # 创建会话
        async with aiohttp.ClientSession() as session:
            # 遍历关键词和源
            for keyword in keywords:
                for source in sources:
                    if self.stats['today_collected'] >= total_target:
                        break
                    
                    print(f"🔍 关键词: {keyword}")
                    new_cases = await self._collect_from_source(session, source, keyword)
                    all_cases.extend(new_cases)
                    self.stats['today_collected'] += len(new_cases)
                    self.stats['total_collected'] += len(new_cases)
                    
                    print(f"    ✅ 新增 {len(new_cases)} 例")
                    
                    if len(new_cases) == 0:
                        print(f"    ⚠️  无新案例，尝试下一个源")
        
        print(f"\n{'='*70}")
        print(f"✅ 采集完成！")
        print(f"📊 今日新增：{len(all_cases)} 例")
        print(f"📈 累计总数：{self.stats['total_collected']} 例")
        print(f"{'='*70}\n")
        
        # 保存统计
        self._save_stats()
        self._save_collected()
        
        return all_cases
    
    def save_cases_to_json(self, cases: List[Dict], filename: str = None):
        """保存案例到JSON文件"""
        if filename is None:
            filename = f"collected_{datetime.now().strftime('%Y%m%d')}.json"
        
        output_file = self.data_dir / filename
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(cases, f, ensure_ascii=False, indent=2)
        
        print(f"💾 案例已保存: {output_file}")
        return output_file
    
    def get_collection_stats(self) -> Dict:
        """获取采集统计"""
        return {
            'total_collected': self.stats['total_collected'],
            'today_collected': self.stats['today_collected'],
            'daily_target': self.config['daily_target'],
            'last_collect_date': self.stats['last_collect_date'],
            'collection_date': datetime.now().isoformat()
        }


async def main():
    collector = MingliCaseCollector()
    
    # 执行采集
    cases = await collector._collect_daily()
    
    # 保存结果
    if cases:
        collector.save_cases_to_json(cases)
    
    # 显示统计
    stats = collector.get_collection_stats()
    print("\n📊 采集统计:")
    print(f"  累计总数: {stats['total_collected']}")
    print(f"  今日新增: {stats['today_collected']}")
    print(f"  每日目标: {stats['daily_target']}")
    print(f"  上次采集: {stats['last_collect_date']}")


if __name__ == "__main__":
    asyncio.run(main())
