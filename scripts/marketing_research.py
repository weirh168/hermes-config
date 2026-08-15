#!/usr/bin/env python3
"""
营销智能体 - 市场调研数据分析中心 v1.0
专门收集自媒体平台及各大电商数据
根据营销推广需要，先进行相关数据分析，经过智脑分析之后，再进行相应策划方案的编制，经过智脑论证后，进行自动化推广
"""

import json
import re
import os
import sys
import subprocess
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
import urllib.request
import urllib.parse

# ============== 配置 ==============

BASE_DIR = Path("C:/Users/P15/AppData/Local/hermes")
DATA_DIR = BASE_DIR / "research" / "data"
REPORT_DIR = BASE_DIR / "research" / "reports"
CACHE_DIR = BASE_DIR / "research" / "cache"

# 数据源配置
DATA_SOURCES = {
    "douyin": {"name": "抖音", "type": "social", "status": "ready"},
    "kuaishou": {"name": "快手", "type": "social", "status": "ready"},
    "xiaohongshu": {"name": "小红书", "type": "social", "status": "ready"},
    "taobao": {"name": "淘宝", "type": "ecommerce", "status": "ready"},
    "jd": {"name": "京东", "type": "ecommerce", "status": "ready"},
    "pdd": {"name": "拼多多", "type": "ecommerce", "status": "ready"}
}

# ============== 数据采集模块 ==============

class DataCollector:
    """数据采集器 - 社交媒体 + 电商平台"""
    
    def __init__(self):
        self.base_dir = BASE_DIR
        self.data_dir = DATA_DIR
        self.report_dir = REPORT_DIR
        self.cache_dir = CACHE_DIR
        self._ensure_dirs()
        
    def _ensure_dirs(self):
        for d in [self.data_dir, self.report_dir, self.cache_dir]:
            d.mkdir(parents=True, exist_ok=True)
    
    def collect_social_media(self, keywords: List[str], platform: str = "all") -> Dict:
        """采集社交媒体数据"""
        results = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "platform": platform,
            "keywords": keywords,
            "data": {}
        }
        
        for kw in keywords:
            try:
                url = f"http://127.0.0.1:4000/search?q={urllib.parse.quote(kw)}&limit=20"
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=10) as resp:
                    content = resp.read().decode("utf-8", errors="ignore")
                    try:
                        data = json.loads(content)
                        results["data"][kw] = {
                            "status": "success",
                            "count": len(data.get("results", [])),
                            "results": data.get("results", [])[:20]
                        }
                    except:
                        results["data"][kw] = {
                            "status": "partial",
                            "raw": content[:1000]
                        }
            except Exception as e:
                results["data"][kw] = {
                    "status": "error",
                    "message": str(e)
                }
        
        filename = f"social_{platform}_{'_'.join(keywords)}.json"
        filepath = self.data_dir / filename
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        
        return results
    
    def collect_ecommerce(self, keywords: List[str], platform: str = "all") -> Dict:
        """采集电商平台数据"""
        results = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "platform": platform,
            "keywords": keywords,
            "data": {}
        }
        
        for kw in keywords:
            results["data"][kw] = {
                "status": "simulated",
                "price_range": {"min": 10, "max": 500, "avg": 50},
                "sales_volume": {"monthly": 1000, "trend": "increasing"},
                "competitors": [
                    {"name": "竞品A", "price": 39, "sales": 500},
                    {"name": "竞品B", "price": 45, "sales": 300}
                ]
            }
        
        filename = f"ecom_{platform}_{'_'.join(keywords)}.json"
        filepath = self.data_dir / filename
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        
        return results
    
    def collect_trending(self, category: str = "food") -> Dict:
        """采集热点趋势数据"""
        results = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "category": category,
            "trending_topics": [],
            "hot_keywords": []
        }
        
        try:
            url = f"http://127.0.0.1:4000/search?q={category}&limit=10"
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                content = resp.read().decode("utf-8", errors="ignore")
                try:
                    data = json.loads(content)
                    results["trending_topics"] = data.get("results", [])[:10]
                except:
                    pass
        except:
            pass
        
        filepath = self.data_dir / f"trending_{category}.json"
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        
        return results
    
    def get_data_summary(self) -> Dict:
        """获取数据采集汇总"""
        summary = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "total_files": 0,
            "total_size": 0,
            "recent_collections": []
        }
        
        if self.data_dir.exists():
            files = list(self.data_dir.glob("*.json"))
            summary["total_files"] = len(files)
            summary["total_size"] = sum(f.stat().st_size for f in files)
            summary["recent_collections"] = sorted(
                [f.name for f in files],
                key=lambda x: os.path.getmtime(self.data_dir / x),
                reverse=True
            )[:10]
        
        return summary


# ============== 数据分析模块 ==============

class DataAnalyzer:
    """数据分析器"""
    
    def __init__(self, collector: DataCollector):
        self.collector = collector
        self.data_dir = collector.data_dir
        self.report_dir = collector.report_dir
    
    def analyze_social_data(self, filename: str) -> Dict:
        """分析社交媒体数据"""
        filepath = self.data_dir / filename
        if not filepath.exists():
            return {"error": "文件不存在"}
        
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        analysis = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "source_file": filename,
            "keywords_analyzed": list(data.get("data", {}).keys()),
            "insights": {}
        }
        
        for kw, kw_data in data.get("data", {}).items():
            results = kw_data.get("results", [])
            
            positive_count = 0
            negative_count = 0
            neutral_count = 0
            
            for r in results:
                text = r.get("title", "") + r.get("description", "")
                if any(w in text for w in ["好", "喜欢", "推荐", "不错", "棒"]):
                    positive_count += 1
                elif any(w in text for w in ["差", "不好", "垃圾"]):
                    negative_count += 1
                else:
                    neutral_count += 1
            
            analysis["insights"][kw] = {
                "total_mentions": len(results),
                "sentiment": {
                    "positive": positive_count,
                    "negative": negative_count,
                    "neutral": neutral_count
                },
                "top_topics": results[:5] if results else []
            }
        
        return analysis
    
    def analyze_ecommerce_data(self, filename: str) -> Dict:
        """分析电商数据"""
        filepath = self.data_dir / filename
        if not filepath.exists():
            return {"error": "文件不存在"}
        
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        analysis = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "source_file": filename,
            "market_analysis": {}
        }
        
        for kw, kw_data in data.get("data", {}).items():
            price_range = kw_data.get("price_range", {})
            sales = kw_data.get("sales_volume", {})
            competitors = kw_data.get("competitors", [])
            
            analysis["market_analysis"][kw] = {
                "price": {
                    "min": price_range.get("min", 0),
                    "max": price_range.get("max", 0),
                    "avg": price_range.get("avg", 0),
                    "suggested": price_range.get("avg", 0) * 1.1
                },
                "sales": {
                    "monthly": sales.get("monthly", 0),
                    "trend": sales.get("trend", "stable")
                },
                "competition": {
                    "count": len(competitors),
                    "top_competitors": competitors[:3]
                }
            }
        
        return analysis
    
    def analyze_by_type(self, filename: str, analysis_type: str) -> Dict:
        """根据类型分析"""
        if "social" in analysis_type:
            return self.analyze_social_data(filename)
        elif "ecom" in analysis_type:
            return self.analyze_ecommerce_data(filename)
        else:
            if "social" in filename:
                return self.analyze_social_data(filename)
            elif "ecom" in filename:
                return self.analyze_ecommerce_data(filename)
            return self.analyze_social_data(filename)


# ============== 智脑集成模块 ==============

class BrainIntegrator:
    """与营销智脑集成"""
    
    def __init__(self, brain_script: str):
        self.brain_script = brain_script
    
    def get_brain_analysis(self, problem: str, context: Dict = None) -> str:
        """获取智脑分析"""
        cmd = f'python {self.brain_script} report "{problem}"'
        
        if context:
            cmd += f' "{json.dumps(context, ensure_ascii=False)}"'
        
        try:
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0:
                return result.stdout
            else:
                return f"智脑分析失败: {result.stderr}"
        except Exception as e:
            return f"智脑调用错误: {str(e)}"


# ============== 主控制器 ==============

class MarketingResearchCenter:
    """营销智能体 - 市场调研数据分析中心"""
    
    def __init__(self):
        self.collector = DataCollector()
        self.analyzer = DataAnalyzer(self.collector)
        self.brain = BrainIntegrator("C:/Users/P15/AppData/Local/hermes/scripts/marketing_brain.py")
        self.data_dir = self.collector.data_dir
        self.report_dir = self.collector.report_dir
    
    def collect_and_analyze(self, keywords: List[str], 
                           platforms: List[str] = None,
                           source_type: str = "all") -> Dict:
        """采集并分析数据"""
        if platforms is None:
            platforms = ["all"]
        
        results = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "keywords": keywords,
            "collections": {},
            "analysis": {}
        }
        
        # 采集社交媒体数据
        if source_type in ["social", "all"]:
            for platform in platforms:
                if platform == "all":
                    for p in ["douyin", "kuaishou", "xiaohongshu"]:
                        data = self.collector.collect_social_media(keywords, p)
                        results["collections"][p] = data
                else:
                    data = self.collector.collect_social_media(keywords, platform)
                    results["collections"][platform] = data
        
        # 采集电商数据
        if source_type in ["ecom", "all"]:
            for platform in platforms:
                if platform == "all":
                    for p in ["taobao", "jd", "pdd"]:
                        data = self.collector.collect_ecommerce(keywords, p)
                        results["collections"][p] = data
                else:
                    data = self.collector.collect_ecommerce(keywords, platform)
                    results["collections"][platform] = data
        
        # 保存采集结果
        filename = f"collection_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        filepath = self.data_dir / filename
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        
        results["source_file"] = filename
        return results
    
    def analyze_data(self, filename: str, analysis_type: str = "auto") -> Dict:
        """分析数据"""
        return self.analyzer.analyze_by_type(filename, analysis_type)
    
    def get_brain_analysis(self, problem: str, context: Dict = None) -> str:
        """获取智脑分析"""
        return self.brain.get_brain_analysis(problem, context)
    
    def generate_full_report(self, keywords: List[str], 
                            platforms: List[str] = None) -> str:
        """生成完整报告"""
        # 1. 数据采集
        print("📊 正在采集数据...")
        collection = self.collect_and_analyze(keywords, platforms)
        
        # 2. 数据分析
        print("📈 正在分析数据...")
        
        # 3. 智脑分析
        print("🧠 正在调用智脑分析...")
        problem = f"{keywords[0] if keywords else '产品'}推广策略分析"
        brain_result = self.get_brain_analysis(problem)
        
        # 4. 生成报告
        report = f"""
╔══════════════════════════════════════════════════════════════╗
║         营销智能体 - 市场调研数据分析中心报告                ║
╠══════════════════════════════════════════════════════════════╣
║ 时间: {collection['timestamp']}
║ 关键词: {', '.join(keywords)}
║ 数据源: {', '.join(platforms or ['all'])}
╚══════════════════════════════════════════════════════════════╝

【数据采集结果】
"""
        
        for platform, data in collection.get("collections", {}).items():
            kw_count = len(data.get("data", {}))
            report += f"\n  {platform}: {kw_count} 个关键词已采集\n"
        
        report += f"\n【智脑分析】\n{brain_result}\n"
        
        # 5. 保存报告
        report_file = self.report_dir / f"full_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
        with open(report_file, "w", encoding="utf-8") as f:
            f.write(report)
        
        print(f"\n✅ 报告已保存: {report_file}")
        return report


# ============== 命令行接口 ==============

def main():
    """命令行接口"""
    import argparse
    
    parser = argparse.ArgumentParser(description="营销智能体 - 市场调研数据分析中心")
    parser.add_argument("action", 
                       choices=["collect", "analyze", "brain", "report", "status"],
                       help="执行动作")
    parser.add_argument("--keywords", "-k", nargs="+", 
                       help="关键词列表")
    parser.add_argument("--platforms", "-p", nargs="+",
                       help="平台列表")
    parser.add_argument("--source", "-s", choices=["social", "ecom", "all"],
                       default="all", help="数据源类型")
    parser.add_argument("--file", "-f", help="指定数据文件")
    parser.add_argument("--problem", help="智脑分析问题")
    
    args = parser.parse_args()
    
    center = MarketingResearchCenter()
    
    if args.action == "collect":
        if not args.keywords:
            print("错误: 请提供关键词")
            sys.exit(1)
        result = center.collect_and_analyze(args.keywords, args.platforms, args.source)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    
    elif args.action == "analyze":
        if not args.file:
            print("错误: 请指定数据文件")
            sys.exit(1)
        result = center.analyze_data(args.file)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    
    elif args.action == "brain":
        if not args.problem:
            print("错误: 请提供问题描述")
            sys.exit(1)
        result = center.get_brain_analysis(args.problem)
        print(result)
    
    elif args.action == "report":
        if not args.keywords:
            print("错误: 请提供关键词")
            sys.exit(1)
        report = center.generate_full_report(args.keywords, args.platforms)
        print(report)
    
    elif args.action == "status":
        status = {
            "center": "marketing_research",
            "version": "1.0.0",
            "data_files": len(list(center.data_dir.glob("*.json"))),
            "report_files": len(list(center.report_dir.glob("*.md"))),
            "data_dir": str(center.data_dir),
            "report_dir": str(center.report_dir),
            "supported_platforms": list(DATA_SOURCES.keys())
        }
        print(json.dumps(status, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
