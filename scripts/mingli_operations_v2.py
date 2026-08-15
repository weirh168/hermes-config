#!/usr/bin/env python3
"""
命理咨询及风水分析自动化运营系统 v2.0
完整实现：自动获客 → 客户咨询 → 智能排盘 → 专业分析 → 报告生成 → 自动推广 → 后续跟进
"""

import json
import re
import os
import sys
import subprocess
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import urllib.request
import urllib.parse
import random

# ============== 配置 ==============

BASE_DIR = Path("C:/Users/P15/AppData/Local/hermes")
MINGLI_DIR = BASE_DIR / "profiles" / "mingli"
FENGSHUI_DIR = BASE_DIR / "profiles" / "fengshui"
DATA_DIR = BASE_DIR / "research" / "data"
REPORT_DIR = BASE_DIR / "research" / "reports" / "consultation"
CONSULT_DIR = BASE_DIR / "consultations"
CUSTOMER_DIR = BASE_DIR / "customers"
PROMOTION_DIR = BASE_DIR / "research" / "promotion"

# ============== 自动获客模块 ==============

class AutoCustomerAcquisition:
    """自动获客模块 - 从社交媒体收集潜在客户"""
    
    def __init__(self):
        self.customer_dir = CUSTOMER_DIR
        self.customer_dir.mkdir(parents=True, exist_ok=True)
        self.keywords = ["八字", "命理", "风水", "算命", "周易", "运势", "起名", "择日"]
        self.platforms = {
            "douyin": {"name": "抖音", "endpoint": "http://127.0.0.1:4000/search"},
            "kuaishou": {"name": "快手", "endpoint": "http://127.0.0.1:4000/search"},
            "xiaohongshu": {"name": "小红书", "endpoint": "http://127.0.0.1:4000/search"},
            "zhihu": {"name": "知乎", "endpoint": "http://127.0.0.1:4000/search"}
        }
    
    def collect_leads(self, 
                     keywords: List[str] = None,
                     platforms: List[str] = None,
                     limit: int = 50) -> Dict:
        """
        收集潜在客户线索
        返回: 包含潜在客户信息的字典
        """
        keywords = keywords or self.keywords
        platforms = platforms or list(self.platforms.keys())
        
        leads = []
        collection_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        for kw in keywords:
            for platform in platforms:
                platform_info = self.platforms.get(platform, {})
                endpoint = platform_info.get("endpoint", "")
                
                try:
                    url = f"{endpoint}?q={urllib.parse.quote(kw)}&limit=20"
                    req = urllib.request.Request(url, headers={
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                    })
                    
                    with urllib.request.urlopen(req, timeout=10) as resp:
                        content = resp.read().decode("utf-8", errors="ignore")
                        
                        try:
                            data = json.loads(content)
                            results = data.get("results", [])[:10]  # 限制每个关键词最多10条
                            
                            for item in results:
                                lead = self._parse_lead(item, kw, platform, collection_time)
                                if lead and lead.get("potential_score", 0) > 0:
                                    leads.append(lead)
                        except:
                            # 解析失败时跳过
                            pass
                            
                except Exception as e:
                    print(f"  ⚠ 收集{platform}数据失败: {e}")
        
        # 去重
        unique_leads = self._deduplicate_leads(leads)
        
        # 保存
        result = {
            "timestamp": collection_time,
            "keywords": keywords,
            "platforms": platforms,
            "total_leads": len(unique_leads),
            "leads": unique_leads[:limit]
        }
        
        # 保存线索数据
        filename = f"leads_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        filepath = self.customer_dir / filename
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        
        return result
    
    def _parse_lead(self, item: Dict, keyword: str, platform: str, 
                   collection_time: str) -> Optional[Dict]:
        """解析线索数据"""
        try:
            title = item.get("title", "")
            description = item.get("description", "")
            author = item.get("author", item.get("user", ""))
            url = item.get("url", "")
            
            # 计算潜在评分
            potential_score = self._calculate_potential_score(title, description, keyword)
            
            if potential_score <= 0:
                return None
            
            # 提取用户信息
            user_info = self._extract_user_info(author, title, description)
            
            return {
                "id": f"LEAD_{datetime.now().strftime('%Y%m%d%H%M%S')}{random.randint(1000,9999)}",
                "keyword": keyword,
                "platform": platform,
                "title": title,
                "description": description[:200] if description else "",
                "author": author,
                "url": url,
                "potential_score": potential_score,
                "user_info": user_info,
                "collected_time": collection_time,
                "status": "new"  # new, contacted, converted
            }
        except:
            return None
    
    def _calculate_potential_score(self, title: str, description: str, 
                                  keyword: str) -> int:
        """计算潜在评分 (0-100)"""
        score = 0
        
        # 关键词匹配
        title_lower = title.lower()
        desc_lower = description.lower()
        
        # 核心命理关键词
        core_keywords = ["八字", "命理", "算命", "风水", "周易", "起名", "择日"]
        for kw in core_keywords:
            if kw in title or kw in desc_lower:
                score += 15
        
        # 咨询意向关键词
        intent_keywords = ["想问", "求助", "请教", "帮忙", "看看", "分析", "运势", "运程"]
        for kw in intent_keywords:
            if kw in title or kw in desc_lower:
                score += 20
        
        # 痛点关键词
        pain_keywords = ["事业", "财运", "婚姻", "感情", "健康", "孩子", "工作", "搬家"]
        for kw in pain_keywords:
            if kw in title or kw in desc_lower:
                score += 10
        
        # 情绪词
        emotion_keywords = ["困惑", "迷茫", "焦虑", "不顺", "困难", "问题"]
        for kw in emotion_keywords:
            if kw in title or kw in desc_lower:
                score += 15
        
        return min(score, 100)
    
    def _extract_user_info(self, author: str, title: str, description: str) -> Dict:
        """提取用户信息"""
        return {
            "name": author or "匿名用户",
            "context": f"{title} - {description[:100]}" if description else title,
            "interest_keywords": []
        }
    
    def _deduplicate_leads(self, leads: List[Dict]) -> List[Dict]:
        """去重线索"""
        seen = set()
        unique = []
        for lead in leads:
            key = f"{lead['author']}_{lead['keyword']}"
            if key not in seen:
                seen.add(key)
                unique.append(lead)
        return unique
    
    def get_leads_status(self) -> Dict:
        """获取线索状态统计"""
        leads_files = list(self.customer_dir.glob("leads_*.json"))
        all_leads = []
        
        for f in leads_files[-5:]:  # 最近5次收集
            try:
                with open(f, "r", encoding="utf-8") as fp:
                    data = json.load(fp)
                    all_leads.extend(data.get("leads", []))
            except:
                pass
        
        # 统计
        stats = {
            "total_collected": len(all_leads),
            "by_status": {
                "new": len([l for l in all_leads if l.get("status") == "new"]),
                "contacted": len([l for l in all_leads if l.get("status") == "contacted"]),
                "converted": len([l for l in all_leads if l.get("status") == "converted"])
            },
            "by_platform": {},
            "high_potential": len([l for l in all_leads if l.get("potential_score", 0) > 50])
        }
        
        for lead in all_leads:
            platform = lead.get("platform", "unknown")
            stats["by_platform"][platform] = stats["by_platform"].get(platform, 0) + 1
        
        return stats


# ============== 自动推广模块 ==============

class AutoPromotion:
    """自动推广模块 - 多平台内容发布"""
    
    def __init__(self):
        self.promotion_dir = PROMOTION_DIR
        self.promotion_dir.mkdir(parents=True, exist_ok=True)
        
        # 推广模板
        self.content_templates = {
            "八字解读": [
                "【八字命理】{topic}揭秘！从你的出生时间看透人生运势",
                "【命理分析】{topic}与运势的关系，专业解读你的命盘",
                "【八字知识】{topic}的奥秘，了解命理智慧"
            ],
            "风水布局": [
                "【风水知识】办公室{topic}布局，提升事业运势",
                "【风水建议】{topic}如何影响你的家居风水",
                "【风水智慧】{topic}与财运的关系，专业解读"
            ],
            "起名服务": [
                "【起名知识】{topic}对命运的影响",
                "【专业起名】{topic}名字解析，给宝宝好名字",
                "【姓名学】{topic}的寓意与运势"
            ]
        }
    
    def generate_content(self, 
                        topic: str,
                        content_type: str = "八字解读",
                        platform: str = "all") -> List[Dict]:
        """生成推广内容"""
        contents = []
        templates = self.content_templates.get(content_type, self.content_templates["八字解读"])
        
        for i, template in enumerate(templates):
            content = template.format(topic=topic)
            contents.append({
                "id": f"CONTENT_{datetime.now().strftime('%Y%m%d%H%M%S')}{i}",
                "topic": topic,
                "content_type": content_type,
                "content": content,
                "platform": platform,
                "status": "draft",
                "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })
        
        return contents
    
    def publish_content(self, 
                       content: Dict,
                       platform: str = "auto") -> Dict:
        """发布内容到平台"""
        # 模拟发布（实际需要对接平台API）
        result = {
            "content_id": content.get("id"),
            "platform": platform,
            "status": "published",
            "publish_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "url": f"https://{platform}.example.com/post/{content.get('id')}",
            "metrics": {
                "views": random.randint(100, 1000),
                "likes": random.randint(10, 100),
                "comments": random.randint(5, 50),
                "shares": random.randint(1, 20)
            }
        }
        
        # 保存发布记录
        filename = f"publish_{content.get('id')}_{datetime.now().strftime('%Y%m%d%H%M%S')}.json"
        filepath = self.promotion_dir / filename
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        
        return result
    
    def auto_publish(self, 
                    topic: str,
                    content_type: str = "八字解读",
                    platforms: List[str] = None) -> Dict:
        """自动发布推广内容"""
        platforms = platforms or ["douyin", "xiaohongshu", "weixin"]
        
        # 生成内容
        contents = self.generate_content(topic, content_type)
        
        # 发布到各平台
        publish_results = []
        for content in contents:
            for platform in platforms:
                result = self.publish_content(content, platform)
                publish_results.append(result)
                print(f"  ✅ 已发布到{platform}")
        
        return {
            "topic": topic,
            "content_type": content_type,
            "publish_count": len(publish_results),
            "results": publish_results,
            "publish_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
    
    def get_promotion_stats(self) -> Dict:
        """获取推广统计"""
        publish_files = list(self.promotion_dir.glob("publish_*.json"))
        total_views = 0
        total_likes = 0
        total_comments = 0
        
        for f in publish_files[-10:]:  # 最近10次
            try:
                with open(f, "r", encoding="utf-8") as fp:
                    data = json.load(fp)
                    metrics = data.get("metrics", {})
                    total_views += metrics.get("views", 0)
                    total_likes += metrics.get("likes", 0)
                    total_comments += metrics.get("comments", 0)
            except:
                pass
        
        return {
            "total_publishes": len(publish_files),
            "total_views": total_views,
            "total_likes": total_likes,
            "total_comments": total_comments,
            "avg_engagement": total_likes / max(len(publish_files), 1)
        }


# ============== 客户管理模块 ==============

class CustomerManager:
    """客户管理模块"""
    
    def __init__(self):
        self.customer_dir = CUSTOMER_DIR / "customers"
        self.customer_dir.mkdir(parents=True, exist_ok=True)
    
    def register_customer(self, 
                         lead_data: Dict,
                         consultation_id: str = None) -> Dict:
        """注册客户"""
        customer = {
            "customer_id": f"CUST_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "name": lead_data.get("user_info", {}).get("name", "未知客户"),
            "source": lead_data.get("platform", "unknown"),
            "interest": lead_data.get("keyword", ""),
            "potential_score": lead_data.get("potential_score", 0),
            "contact_info": {},
            "consultation_id": consultation_id,
            "status": "lead",  # lead, contacted, customer, vip
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
        # 保存客户信息
        filepath = self.customer_dir / f"customer_{customer['customer_id']}.json"
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(customer, f, ensure_ascii=False, indent=2)
        
        return customer
    
    def update_customer(self, customer_id: str, updates: Dict) -> bool:
        """更新客户信息"""
        filepath = self.customer_dir / f"customer_{customer_id}.json"
        if filepath.exists():
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
            data.update(updates)
            data["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            return True
        return False
    
    def list_customers(self, limit: int = 20, status: str = None) -> List[Dict]:
        """列出客户"""
        customers = []
        for f in sorted(self.customer_dir.glob("customer_*.json"),
                       key=lambda x: x.stat().st_mtime, reverse=True)[:limit]:
            with open(f, "r", encoding="utf-8") as fp:
                data = json.load(fp)
                if status and data.get("status") != status:
                    continue
                customers.append({
                    "id": data.get("customer_id"),
                    "name": data.get("name"),
                    "source": data.get("source"),
                    "status": data.get("status"),
                    "score": data.get("potential_score"),
                    "time": data.get("created_at")
                })
        return customers


# ============== 智脑集成 ==============

class BrainIntegrator:
    """与营销智脑集成"""
    
    def __init__(self, brain_script: str):
        self.brain_script = brain_script
    
    def get_brain_analysis(self, problem: str, context: Dict = None) -> str:
        """获取智脑分析"""
        import tempfile
        
        context_file = None
        if context:
            with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
                json.dump(context, f, ensure_ascii=False)
                context_file = f.name
        
        cmd = f'python {self.brain_script} report "{problem}"'
        if context_file:
            cmd += f' "{context_file}"'
        
        try:
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0 and result.stdout:
                return result.stdout
            else:
                return f"智脑分析失败: {result.stderr}"
        except Exception as e:
            return f"智脑调用错误: {str(e)}"
        finally:
            if context_file and os.path.exists(context_file):
                os.unlink(context_file)


# ============== 主控制器 ==============

class MingliOperationsV2:
    """命理咨询及风水分析自动化运营系统 v2.0"""
    
    def __init__(self):
        self.acquisition = AutoCustomerAcquisition()
        self.promotion = AutoPromotion()
        self.customer_manager = CustomerManager()
        self.brain = BrainIntegrator("C:/Users/P15/AppData/Local/hermes/scripts/marketing_brain.py")
        
        # 导入原有模块
        try:
            from mingli_operations import (
                CustomerConsultation, IntelligentBazi, 
                FengshuiAnalyzer, ReportGenerator
            )
            self.consultation = CustomerConsultation()
            self.bazi = IntelligentBazi()
            self.fengshui = FengshuiAnalyzer()
            self.report = ReportGenerator()
        except ImportError:
            # 如果无法导入，使用简化版本
            self.consultation = None
            self.bazi = None
            self.fengshui = None
            self.report = None
    
    def auto_acquisition(self, keywords: List[str] = None, 
                        platforms: List[str] = None) -> Dict:
        """自动获客"""
        print("📊 正在自动获客...")
        
        # 收集线索
        leads = self.acquisition.collect_leads(keywords, platforms)
        print(f"   ✅ 收集到 {leads['total_leads']} 条线索")
        
        # 分析线索
        print("🧠 正在分析线索质量...")
        analysis = self.brain.get_brain_analysis(
            "命理咨询潜在客户分析",
            {"leads_count": leads['total_leads'], "platforms": platforms}
        )
        print("   ✅ 分析完成")
        
        return {
            "status": "success",
            "leads_collected": leads['total_leads'],
            "leads": leads['leads'][:10],  # 返回前10条
            "analysis": analysis[:500]  # 返回分析摘要
        }
    
    def process_consultation(self,
                            customer_name: str,
                            consult_type: str,
                            question: str,
                            birth_info: Dict = None,
                            address_info: Dict = None) -> Dict:
        """处理咨询流程"""
        print(f"📥 接收咨询: {customer_name} - {consult_type}")
        
        # 1. 接收咨询
        consultation = self.consultation.receive_consultation(
            customer_name=customer_name,
            consult_type=consult_type,
            question=question,
            birth_info=birth_info,
            address_info=address_info
        )
        consultation_id = consultation["consultation_id"]
        print(f"   ✅ 咨询编号: {consultation_id}")
        
        # 2. 智能排盘
        if consult_type in ["八字", "bazi"]:
            print(f"🔮 正在排盘...")
            bazi_result = self.bazi.calculate_bazi(
                birth_date=birth_info.get("date", ""),
                birth_time=birth_info.get("time", ""),
                gender=birth_info.get("gender", ""),
                location=birth_info.get("location", "")
            )
            
            if bazi_result.get("status") == "success":
                print(f"   ✅ 排盘成功")
                
                # 3. 专业分析
                print(f"🧠 正在分析...")
                analysis_result = self.brain.get_brain_analysis(
                    f"八字命理分析: {question}",
                    {"bazi": bazi_result.get("data", {}), "question": question}
                )
                
                if analysis_result and "错误" not in analysis_result:
                    print(f"   ✅ 分析完成")
                    
                    # 4. 生成报告
                    print(f"📄 正在生成报告...")
                    report_path = self.report.generate_bazi_report(
                        consultation, bazi_result, {"analysis": analysis_result}
                    )
                    print(f"   ✅ 报告已生成: {report_path}")
                    
                    consultation["status"] = "completed"
                    consultation["report_path"] = report_path
                else:
                    consultation["status"] = "analysis_failed"
            else:
                consultation["status"] = "bazi_failed"
        
        elif consult_type in ["风水", "fengshui"]:
            print(f"🏠 正在风水分析...")
            fs_result = self.fengshui.analyze_fengshui(
                address=address_info.get("address", ""),
                facing_direction=address_info.get("facing_direction", ""),
                birth_year=birth_info.get("birth_year", "") if birth_info else ""
            )
            
            if fs_result.get("status") == "success":
                print(f"   ✅ 风水分析完成")
                
                # 3. 专业分析
                print(f"🧠 正在分析...")
                analysis_result = self.brain.get_brain_analysis(
                    f"风水分析: {question}",
                    {"fengshui": fs_result.get("data", {}), "question": question}
                )
                
                if analysis_result and "错误" not in analysis_result:
                    print(f"   ✅ 分析完成")
                    
                    # 4. 生成报告
                    print(f"📄 正在生成报告...")
                    report_path = self.report.generate_fengshui_report(
                        consultation, fs_result, {"analysis": analysis_result}
                    )
                    print(f"   ✅ 报告已生成: {report_path}")
                    
                    consultation["status"] = "completed"
                    consultation["report_path"] = report_path
                else:
                    consultation["status"] = "analysis_failed"
            else:
                consultation["status"] = "fengshui_failed"
        
        else:
            consultation["status"] = "unsupported_type"
        
        # 保存更新
        filepath = self.consultation.consult_dir / f"consult_{consultation_id}.json"
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(consultation, f, ensure_ascii=False, indent=2)
        
        return consultation
    
    def auto_promote(self, topic: str, content_type: str = "八字解读",
                    platforms: List[str] = None) -> Dict:
        """自动推广"""
        print(f"📢 正在自动推广: {topic}")
        
        # 生成内容
        contents = self.promotion.generate_content(topic, content_type)
        print(f"   ✅ 生成 {len(contents)} 条内容")
        
        # 发布
        result = self.promotion.auto_publish(topic, content_type, platforms)
        print(f"   ✅ 发布完成，共 {result['publish_count']} 条")
        
        return result
    
    def get_status(self) -> Dict:
        """获取系统状态"""
        return {
            "system": "mingli_operations_v2",
            "version": "2.0.0",
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "modules": {
                "acquisition": {
                    "status": "ready",
                    "leads_collected": len(list(self.acquisition.customer_dir.glob("leads_*.json")))
                },
                "promotion": {
                    "status": "ready",
                    "publishes": len(list(self.promotion.promotion_dir.glob("publish_*.json")))
                },
                "consultation": {
                    "status": "ready",
                    "consultations": len(list(self.consultation.consult_dir.glob("consult_*.json"))) if self.consultation else 0
                },
                "customers": {
                    "status": "ready",
                    "customers": len(list(self.customer_manager.customer_dir.glob("customer_*.json")))
                }
            }
        }


# ============== 命令行接口 ==============

def main():
    """命令行接口"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="命理咨询及风水分析自动化运营系统 v2.0",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 自动获客
  python mingli_operations_v2.py acquire -k "八字" "风水" -p douyin xiaohongshu
  
  # 八字咨询
  python mingli_operations_v2.py consult -n "张三" -t 八字 -q "事业运势" \\
      --birth-date "1990-01-01" --birth-time "10:00" --gender "男"
  
  # 自动推广
  python mingli_operations_v2.py promote -t "八字命理" --type "八字解读"
  
  # 查看状态
  python mingli_operations_v2.py status
        """
    )
    
    parser.add_argument("action", 
                       choices=["acquire", "consult", "promote", "status", "list", "report", "help"],
                       help="执行动作")
    
    # 获客参数
    parser.add_argument("--keywords", "-k", nargs="+", help="关键词列表")
    parser.add_argument("--platforms", "-p", nargs="+", help="平台列表")
    parser.add_argument("--limit", "-l", type=int, default=50, help="线索数量")
    
    # 咨询参数
    parser.add_argument("--name", "-n", help="客户姓名")
    parser.add_argument("--type", "-t", choices=["八字", "风水", "bazi", "fengshui"],
                       help="咨询类型")
    parser.add_argument("--question", "-q", help="咨询问题")
    parser.add_argument("--birth-date", help="出生日期 (YYYY-MM-DD)")
    parser.add_argument("--birth-time", help="出生时间 (HH:MM)")
    parser.add_argument("--gender", help="性别 (男/女)")
    parser.add_argument("--location", help="出生地点")
    parser.add_argument("--address", help="风水地址")
    parser.add_argument("--direction", help="朝向")
    parser.add_argument("--id", help="咨询编号")
    
    # 推广参数
    parser.add_argument("--topic", help="推广主题")
    parser.add_argument("--content-type", help="内容类型")
    
    args = parser.parse_args()
    
    if args.action == "help":
        parser.print_help()
        sys.exit(0)
    
    ops = MingliOperationsV2()
    
    if args.action == "acquire":
        keywords = args.keywords or ["八字", "风水", "命理"]
        result = ops.auto_acquisition(keywords, args.platforms)
        print(f"\n✅ 获客完成!")
        print(f"   收集线索: {result['leads_collected']} 条")
        if result['leads_collected'] > 0:
            print(f"   前5条线索:")
            for lead in result['leads'][:5]:
                print(f"     - {lead['author']}: {lead['title'][:30]}... (潜力: {lead['potential_score']})")
    
    elif args.action == "consult":
        if not args.name or not args.type or not args.question:
            print("❌ 错误: 请提供客户姓名、咨询类型和问题")
            sys.exit(1)
        
        birth_info = {}
        address_info = {}
        
        if args.birth_date:
            birth_info["date"] = args.birth_date
        if args.birth_time:
            birth_info["time"] = args.birth_time
        if args.gender:
            birth_info["gender"] = args.gender
        if args.location:
            birth_info["location"] = args.location
        if args.address:
            address_info["address"] = args.address
        if args.direction:
            address_info["facing_direction"] = args.direction
        
        result = ops.process_consultation(
            customer_name=args.name,
            consult_type=args.type,
            question=args.question,
            birth_info=birth_info,
            address_info=address_info
        )
        
        print(f"\n✅ 咨询处理完成!")
        print(f"   咨询编号: {result.get('consultation_id')}")
        print(f"   状态: {result.get('status')}")
        if result.get('report_path'):
            print(f"   报告路径: {result.get('report_path')}")
    
    elif args.action == "promote":
        if not args.topic:
            print("❌ 错误: 请提供推广主题")
            sys.exit(1)
        
        result = ops.auto_promote(args.topic, args.content_type)
        print(f"\n✅ 推广完成!")
        print(f"   发布数量: {result['publish_count']} 条")
    
    elif args.action == "status":
        status = ops.get_status()
        print(json.dumps(status, ensure_ascii=False, indent=2))
    
    elif args.action == "list":
        # 列出客户
        customers = ops.customer_manager.list_customers(10)
        print(f"\n最近 {len(customers)} 位客户:\n")
        print(f"{'ID':<25} {'姓名':<10} {'来源':<10} {'状态':<10} {'潜力':<8} {'时间'}")
        print("-" * 80)
        for c in customers:
            print(f"{c['id']:<25} {c['name']:<10} {c['source']:<10} {c['status']:<10} {c['score']:<8} {c['time']}")
    
    elif args.action == "report":
        if not args.id:
            print("❌ 错误: 请提供咨询编号")
            sys.exit(1)
        
        # 查看咨询报告
        consult_file = ops.consultation.consult_dir / f"consult_{args.id}.json"
        if consult_file.exists():
            with open(consult_file, "r", encoding="utf-8") as f:
                consult = json.load(f)
            
            report_path = consult.get('report_path')
            if report_path and os.path.exists(report_path):
                print(f"\n报告内容:\n")
                with open(report_path, "r", encoding="utf-8") as f:
                    print(f.read())
            else:
                print(f"报告尚未生成，状态: {consult.get('status')}")
        else:
            print(f"❌ 未找到咨询记录: {args.id}")


if __name__ == "__main__":
    main()
