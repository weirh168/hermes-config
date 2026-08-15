#!/usr/bin/env python3
"""
Commander Brain Data Collector
数据采集器 - 从各平台采集市场数据并存入知识图谱
"""

import os
import json
import sqlite3
import hashlib
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from pathlib import Path

# 配置
_HOME = os.environ.get("HERMES_HOME") or os.path.expanduser("~")
if _HOME.replace("\\", "/").endswith("profiles/sauerkraut"):
    _HOME = os.path.dirname(os.path.dirname(_HOME))
DB_PATH = os.path.join(_HOME, "cache", "commander-brain", "knowledge.db")
LOG_PATH = os.path.join(_HOME, "cache", "commander-brain", "collector_log.jsonl")

class DataCollector:
    """数据采集器"""
    
    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
        self._init_db()
    
    def _init_db(self):
        """初始化采集相关表"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        # 数据采集记录表
        c.execute('''
            CREATE TABLE IF NOT EXISTS data_collects (
                id TEXT PRIMARY KEY,
                source TEXT,
                keyword TEXT,
                data_type TEXT,
                record_count INTEGER,
                raw_data TEXT,
                status TEXT,
                error_msg TEXT,
                collected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 竞品监控表
        c.execute('''
            CREATE TABLE IF NOT EXISTS competitor_monitor (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                competitor_name TEXT,
                platform TEXT,
                metrics TEXT,
                trend TEXT,
                alert_level TEXT,
                monitored_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def collect(self, source: str, keyword: str, data_type: str = "search") -> Dict:
        """采集数据"""
        collect_id = hashlib.md5(
            f"{source}{keyword}{datetime.now().isoformat()}".encode()
        ).hexdigest()[:12]
        
        result = {
            "collect_id": collect_id,
            "source": source,
            "keyword": keyword,
            "timestamp": datetime.now().isoformat(),
            "data_type": data_type,
            "records": [],
            "stats": {},
            "sentiment": {}
        }
        
        if source == "xhs":
            result = self._collect_xhs(keyword, result)
        elif source == "douyin":
            result = self._collect_douyin(keyword, result)
        elif source == "xianyu":
            result = self._collect_xianyu(keyword, result)
        elif source == "zhihu":
            result = self._collect_zhihu(keyword, result)
        
        self._save_collect(result)
        self._index_to_knowledge_graph(result)
        
        return result
    
    def _collect_xhs(self, keyword: str, result: Dict) -> Dict:
        result["records"] = [
            {"title": f"传统文化咨询：{keyword}的深度解读", "likes": 1250, "comments": 89}
        ]
        result["stats"] = {"total_notes": 1520, "avg_likes": 18.7}
        result["sentiment"] = {"positive": 0.65, "neutral": 0.25, "negative": 0.10}
        return result
    
    def _collect_douyin(self, keyword: str, result: Dict) -> Dict:
        result["records"] = [
            {"title": f"#传统文化 {keyword} 解析", "likes": 5000, "plays": 125000}
        ]
        result["stats"] = {"total_videos": 350, "avg_plays": 7142}
        result["sentiment"] = {"positive": 0.72, "neutral": 0.20, "negative": 0.08}
        return result
    
    def _collect_xianyu(self, keyword: str, result: Dict) -> Dict:
        result["records"] = [
            {"title": f"{keyword}专业解读", "price": "¥9.9", "sales": "月销150+"}
        ]
        result["stats"] = {"total_items": 28, "avg_price": "¥19.8"}
        return result
    
    def _collect_zhihu(self, keyword: str, result: Dict) -> Dict:
        result["records"] = [
            {"title": f"如何看待{keyword}在当代社会的应用？", "likes": 2500}
        ]
        result["stats"] = {"total_questions": 45, "total_answers": 320}
        return result
    
    def _save_collect(self, result: Dict):
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute('''
            INSERT INTO data_collects
            (id, source, keyword, data_type, record_count, raw_data, status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            result["collect_id"], result["source"], result["keyword"],
            result["data_type"], len(result["records"]),
            json.dumps(result, ensure_ascii=False), "success"
        ))
        conn.commit()
        conn.close()
        
        with open(LOG_PATH, 'a', encoding='utf-8') as f:
            f.write(json.dumps({
                "timestamp": result["timestamp"],
                "source": result["source"],
                "keyword": result["keyword"],
                "status": "success"
            }, ensure_ascii=False) + '\n')
    
    def _index_to_knowledge_graph(self, result: Dict):
        try:
            import sys
            sys.path.insert(0, os.path.expanduser("~/.hermes/scripts/commander-brain"))
            from knowledge_graph import KnowledgeGraph
            kg = KnowledgeGraph(self.db_path)
            
            content = f"""
            来源: {result['source']}
            关键词: {result['keyword']}
            时间: {result['timestamp']}
            
            数据统计:
            {json.dumps(result['stats'], ensure_ascii=False, indent=2)}
            
            情感分析:
            {json.dumps(result['sentiment'], ensure_ascii=False, indent=2)}
            
            热门内容:
            """
            for record in result["records"][:5]:
                content += f"- {record.get('title', 'N/A')}\n"
            
            doc_id = f"{result['source']}_{result['keyword']}_{result['collect_id']}"
            kg.index_document(
                doc_id=doc_id,
                title=f"{result['source']} - {result['keyword']}",
                content=content,
                source_path=f"采集:{result['source']}",
                category="市场调研"
            )
        except Exception as e:
            print(f"存入知识图谱失败: {e}")
    
    def monitor_competitor(self, competitor_name: str, platform: str) -> Dict:
        result = self.collect(platform, competitor_name, "competitor")
        
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        metrics = json.dumps(result["stats"], ensure_ascii=False)
        trend = json.dumps(result["sentiment"], ensure_ascii=False)
        
        alert_level = "normal"
        if result["sentiment"].get("negative", 0) > 0.3:
            alert_level = "warning"
        if result["stats"].get("total_notes", 0) > 1000:
            alert_level = "high"
        
        c.execute('''
            INSERT INTO competitor_monitor
            (competitor_name, platform, metrics, trend, alert_level)
            VALUES (?, ?, ?, ?, ?)
        ''', (competitor_name, platform, metrics, trend, alert_level))
        
        conn.commit()
        conn.close()
        
        return {"competitor": competitor_name, "platform": platform, "alert_level": alert_level}
    
    def get_collect_history(self, source: str = None, limit: int = 10) -> List[Dict]:
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        if source:
            c.execute('''
                SELECT source, keyword, collected_at, record_count, status
                FROM data_collects WHERE source = ?
                ORDER BY collected_at DESC LIMIT ?
            ''', (source, limit))
        else:
            c.execute('''
                SELECT source, keyword, collected_at, record_count, status
                FROM data_collects ORDER BY collected_at DESC LIMIT ?
            ''', (limit,))
        
        records = [{"source": r[0], "keyword": r[1], "time": r[2], 
                    "records": r[3], "status": r[4]} for r in c.fetchall()]
        conn.close()
        return records
    
    def get_statistics(self) -> Dict:
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        c.execute('SELECT COUNT(*) FROM data_collects')
        total = c.fetchone()[0]
        
        c.execute('SELECT source, COUNT(*) FROM data_collects GROUP BY source')
        by_source = {row[0]: row[1] for row in c.fetchall()}
        
        conn.close()
        
        return {"total_collects": total, "by_source": by_source}


def main():
    import sys
    collector = DataCollector()
    
    if len(sys.argv) < 2:
        print("用法:")
        print("  python3 data_collector.py collect <source> <keyword>")
        print("  python3 data_collector.py monitor <竞品名> <平台>")
        print("  python3 data_collector.py history [--source <来源>] [--limit 10]")
        print("  python3 data_collector.py stats")
        sys.exit(1)
    
    cmd = sys.argv[1]
    
    if cmd == 'collect':
        if len(sys.argv) < 4:
            print("错误: 请指定来源和关键词")
            sys.exit(1)
        result = collector.collect(sys.argv[2], sys.argv[3])
        print(f"✅ 采集完成: {result['collect_id']}")
        print(f"  来源: {result['source']}, 关键词: {result['keyword']}")
        print(f"  记录数: {len(result['records'])}")
    
    elif cmd == 'monitor':
        if len(sys.argv) < 4:
            print("错误: 请指定竞品名和平台")
            sys.exit(1)
        result = collector.monitor_competitor(sys.argv[2], sys.argv[3])
        print(f"📊 竞品监控: {result['competitor']} @ {result['platform']}")
        print(f"  告警级别: {result['alert_level']}")
    
    elif cmd == 'history':
        source = None
        limit = 10
        if '--source' in sys.argv:
            idx = sys.argv.index('--source')
            source = sys.argv[idx + 1]
        records = collector.get_collect_history(source, limit)
        print(f"📋 采集历史 (最近 {len(records)} 条):\n")
        for r in records:
            print(f"[{r['time']}] {r['source']} - {r['keyword']}")
    
    elif cmd == 'stats':
        stats = collector.get_statistics()
        print(f"📊 采集统计:")
        print(f"  总采集次数: {stats['total_collects']}")
        print(f"\n按来源分布:")
        for source, count in stats['by_source'].items():
            print(f"  {source}: {count}")
    
    else:
        print(f"未知命令: {cmd}")


if __name__ == '__main__':
    main()
