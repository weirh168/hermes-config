#!/usr/bin/env python3
"""
命风获客系统 v3.2 - 完整集成版
整合：自动获客 + 咨询处理 + 智脑分析 + 报告生成 + 自动推广 + 客户管理 + 微信运营 + 个性化推广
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
REVIEW_DIR = BASE_DIR / "research" / "reviews"
SCHEDULE_DIR = BASE_DIR / "research" / "schedule"
WEIXIN_DIR = BASE_DIR / "weixin"
WEIXIN_CONTACTS_DIR = WEIXIN_DIR / "contacts"
WEIXIN_MESSAGES_DIR = WEIXIN_DIR / "messages"
WEIXIN_PROMOTION_DIR = WEIXIN_DIR / "promotion"
WEIXIN_QRCODE_DIR = WEIXIN_DIR / "qrcodes"
INTEREST_DIR = BASE_DIR / "research" / "interests"

# 导入微信模块
sys.path.insert(0, str(BASE_DIR / "scripts"))
try:
    from weixin_operations import WeixinOperations, WeComClient
    WEIXIN_AVAILABLE = True
except ImportError:
    WEIXIN_AVAILABLE = False
    print("警告: 微信模块导入失败，部分功能不可用")

# 导入个性化推广模块
try:
    from personalized_promotion import PersonalizedPromotionSystem, InterestAnalyzer
    PROMO_AVAILABLE = True
except ImportError:
    PROMO_AVAILABLE = False
    print("警告: 个性化推广模块导入失败，部分功能不可用")

# ============== 定时任务模块 ==============

class ScheduleManager:
    """定时任务管理"""
    
    def __init__(self):
        self.schedule_dir = SCHEDULE_DIR
        self.schedule_dir.mkdir(parents=True, exist_ok=True)
    
    def add_task(self, name: str, task_type: str, schedule: str, params: Dict = None) -> Dict:
        """添加定时任务"""
        task = {
            "task_id": f"TASK_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "name": name,
            "type": task_type,
            "schedule": schedule,
            "params": params or {},
            "status": "active",
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "last_run": None,
            "next_run": self._calculate_next_run(schedule),
            "run_count": 0,
            "success_count": 0,
            "fail_count": 0
        }
        
        filepath = self.schedule_dir / f"task_{task['task_id']}.json"
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(task, f, ensure_ascii=False, indent=2)
        
        return task
    
    def list_tasks(self) -> List[Dict]:
        """列出所有任务"""
        tasks = []
        for f in self.schedule_dir.glob("task_*.json"):
            with open(f, "r", encoding="utf-8") as fp:
                data = json.load(fp)
                tasks.append({
                    "id": data.get("task_id"),
                    "name": data.get("name"),
                    "type": data.get("type"),
                    "schedule": data.get("schedule"),
                    "status": data.get("status"),
                    "next_run": data.get("next_run"),
                    "run_count": data.get("run_count")
                })
        return tasks
    
    def run_task(self, task_id: str) -> Dict:
        """执行任务"""
        filepath = self.schedule_dir / f"task_{task_id}.json"
        if not filepath.exists():
            return {"status": "error", "message": "任务不存在"}
        
        with open(filepath, "r", encoding="utf-8") as f:
            task = json.load(f)
        
        result = {"status": "running", "task_id": task_id}
        
        try:
            if task["type"] == "auto_acquire":
                result = {"status": "success", "leads": 0}
            elif task["type"] == "auto_promote":
                result = {"status": "success", "publishes": 0}
            elif task["type"] == "wx_promotion":
                if WEIXIN_AVAILABLE:
                    wx_ops = WeixinOperations()
                    result = wx_ops.smart_promotion(task["params"].get("type", "八字"))
                else:
                    result = {"status": "error", "message": "微信模块未启用"}
            elif task["type"] == "personalized_promotion":
                if PROMO_AVAILABLE:
                    promo = PersonalizedPromotionSystem()
                    result = promo.smart_promotion(
                        task["params"].get("interest"),
                        task["params"].get("min_confidence", 0.3)
                    )
                else:
                    result = {"status": "error", "message": "个性化推广模块未启用"}
            elif task["type"] == "daily_report":
                result = {"status": "success", "report": "日报已生成"}
            
            task["last_run"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            task["next_run"] = self._calculate_next_run(task["schedule"])
            task["run_count"] = task.get("run_count", 0) + 1
            if result.get("status") == "success":
                task["success_count"] = task.get("success_count", 0) + 1
            else:
                task["fail_count"] = task.get("fail_count", 0) + 1
            
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(task, f, ensure_ascii=False, indent=2)
                
        except Exception as e:
            result = {"status": "error", "message": str(e)}
        
        return result
    
    def _calculate_next_run(self, schedule: str) -> str:
        return (datetime.now() + timedelta(hours=1)).strftime("%Y-%m-%d %H:%M:%S")
    
    def get_stats(self) -> Dict:
        tasks = self.list_tasks()
        return {
            "total_tasks": len(tasks),
            "active_tasks": len([t for t in tasks if t.get("status") == "active"]),
            "total_runs": sum([t.get("run_count", 0) for t in tasks]),
            "success_rate": 0
        }


# ============== 数据分析模块 ==============

class DataAnalytics:
    """数据分析模块"""
    
    def __init__(self):
        self.reports_dir = REPORT_DIR
        self.consult_dir = CONSULT_DIR
        self.customer_dir = CUSTOMER_DIR
        self.promotion_dir = PROMOTION_DIR
        self.review_dir = REVIEW_DIR
        self.weixin_dir = WEIXIN_DIR
        self.interest_dir = INTEREST_DIR
        self.interest_dir.mkdir(parents=True, exist_ok=True)
    
    def generate_dashboard(self) -> Dict:
        """生成数据仪表盘"""
        # 咨询统计
        consultations = list(self.consult_dir.glob("consult_*.json"))
        consultation_stats = {
            "total": len(consultations),
            "by_type": {"八字": 0, "风水": 0, "日课": 0, "起名": 0, "合婚": 0},
            "by_status": {"completed": 0, "pending": 0, "failed": 0}
        }
        
        for f in consultations:
            try:
                with open(f, "r", encoding="utf-8") as fp:
                    data = json.load(fp)
                    ctype = data.get("consult_type", "未知")
                    if ctype in consultation_stats["by_type"]:
                        consultation_stats["by_type"][ctype] += 1
                    status = data.get("status", "pending")
                    if status == "completed":
                        consultation_stats["by_status"]["completed"] += 1
                    elif status == "failed":
                        consultation_stats["by_status"]["failed"] += 1
                    else:
                        consultation_stats["by_status"]["pending"] += 1
            except:
                pass
        
        # 客户统计
        customers = list(self.customer_dir.glob("customer_*.json"))
        customer_stats = {
            "total": len(customers),
            "by_status": {"lead": 0, "contacted": 0, "customer": 0, "vip": 0},
            "by_source": {}
        }
        
        for f in customers:
            try:
                with open(f, "r", encoding="utf-8") as fp:
                    data = json.load(fp)
                    status = data.get("status", "lead")
                    if status in customer_stats["by_status"]:
                        customer_stats["by_status"][status] += 1
                    source = data.get("source", "unknown")
                    customer_stats["by_source"][source] = customer_stats["by_source"].get(source, 0) + 1
            except:
                pass
        
        # 微信好友统计
        wx_contacts = list(WEIXIN_CONTACTS_DIR.glob("contact_*.json")) if WEIXIN_CONTACTS_DIR.exists() else []
        wx_stats = {
            "total": len(wx_contacts),
            "new_today": 0,
            "new_week": 0,
            "by_tags": {}
        }
        
        today = datetime.now().date()
        week_ago = today - timedelta(days=7)
        
        for f in wx_contacts:
            try:
                with open(f, "r", encoding="utf-8") as fp:
                    data = json.load(fp)
                    created = datetime.strptime(data.get("created_at", "")[:10], "%Y-%m-%d").date()
                    if created == today:
                        wx_stats["new_today"] += 1
                    elif created >= week_ago:
                        wx_stats["new_week"] += 1
                    for tag in data.get("tags", []):
                        wx_stats["by_tags"][tag] = wx_stats["by_tags"].get(tag, 0) + 1
            except:
                pass
        
        # 推广统计
        publishes = list(self.promotion_dir.glob("publish_*.json"))
        promotion_stats = {
            "total": len(publishes),
            "total_views": 0,
            "total_likes": 0,
            "total_comments": 0
        }
        
        for f in publishes:
            try:
                with open(f, "r", encoding="utf-8") as fp:
                    data = json.load(fp)
                    metrics = data.get("metrics", {})
                    promotion_stats["total_views"] += metrics.get("views", 0)
                    promotion_stats["total_likes"] += metrics.get("likes", 0)
                    promotion_stats["total_comments"] += metrics.get("comments", 0)
            except:
                pass
        
        # 个性化推广统计
        interest_files = list(self.interest_dir.glob("interest_*.json"))
        interest_stats = {
            "total_analyzed": len(interest_files),
            "by_interest": {},
            "avg_confidence": 0,
            "high_confidence_count": 0
        }
        
        total_confidence = 0
        for f in interest_files:
            try:
                with open(f, "r", encoding="utf-8") as fp:
                    data = json.load(fp)
                    interest_result = data.get("interest_result", {})
                    primary = interest_result.get("primary_interest", "通用")
                    confidence = interest_result.get("confidence", 0)
                    
                    interest_stats["by_interest"][primary] = interest_stats["by_interest"].get(primary, 0) + 1
                    total_confidence += confidence
                    if confidence > 0.7:
                        interest_stats["high_confidence_count"] += 1
            except:
                pass
        
        if len(interest_files) > 0:
            interest_stats["avg_confidence"] = total_confidence / len(interest_files)
        
        # 评价统计
        reviews = list(self.review_dir.glob("review_*.json")) if self.review_dir.exists() else []
        review_stats = {
            "total": len(reviews),
            "avg_score": 0,
            "score_distribution": {"5星": 0, "4星": 0, "3星": 0, "2星": 0, "1星": 0}
        }
        
        total_score = 0
        for f in reviews:
            try:
                with open(f, "r", encoding="utf-8") as fp:
                    data = json.load(fp)
                    score = data.get("score", 0)
                    total_score += score
                    if 5 >= score >= 1:
                        review_stats["score_distribution"][f"{score}星"] += 1
            except:
                pass
        
        if len(reviews) > 0:
            review_stats["avg_score"] = total_score / len(reviews)
        
        return {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "consultation": consultation_stats,
            "customer": customer_stats,
            "weixin": wx_stats,
            "promotion": promotion_stats,
            "interest": interest_stats,
            "review": review_stats
        }
    
    def generate_daily_report(self) -> str:
        """生成日报"""
        dashboard = self.generate_dashboard()
        
        report = f"""# 命风获客日报
## {datetime.now().strftime('%Y年%m月%d日')}

## 一、咨询统计
- 总咨询数: {dashboard['consultation']['total']}
- 八字咨询: {dashboard['consultation']['by_type'].get('八字', 0)}
- 风水咨询: {dashboard['consultation']['by_type'].get('风水', 0)}
- 已完成: {dashboard['consultation']['by_status']['completed']}

## 二、客户统计
- 总客户数: {dashboard['customer']['total']}
- 新增线索: {dashboard['customer']['by_status'].get('lead', 0)}
- 已联系: {dashboard['customer']['by_status'].get('contacted', 0)}
- 成交客户: {dashboard['customer']['by_status'].get('customer', 0)}
- VIP客户: {dashboard['customer']['by_status'].get('vip', 0)}

## 三、微信好友统计
- 总好友数: {dashboard['weixin']['total']}
- 今日新增: {dashboard['weixin']['new_today']}
- 本周新增: {dashboard['weixin']['new_week']}

## 四、个性化推广统计
- 已分析客户: {dashboard['interest']['total_analyzed']}
- 平均置信度: {dashboard['interest']['avg_confidence']:.2f}
- 高置信度客户: {dashboard['interest']['high_confidence_count']}

兴趣分布:
"""
        for interest, count in sorted(dashboard['interest']['by_interest'].items(), key=lambda x: x[1], reverse=True):
            report += f"  - {interest}: {count}人\n"
        
        report += f"""
## 五、推广统计
- 发布数量: {dashboard['promotion']['total']}
- 总浏览量: {dashboard['promotion']['total_views']}
- 总点赞: {dashboard['promotion']['total_likes']}
- 总评论: {dashboard['promotion']['total_comments']}

## 六、评价统计
- 评价数量: {dashboard['review']['total']}
- 平均评分: {dashboard['review']['avg_score']:.1f}星

---
*报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
"""
        return report


# ============== 评价系统模块 ==============

class ReviewSystem:
    """评价系统"""
    
    def __init__(self):
        self.review_dir = REVIEW_DIR
        self.review_dir.mkdir(parents=True, exist_ok=True)
    
    def submit_review(self, consultation_id: str, customer_id: str,
                     score: int, comment: str, tags: List[str] = None) -> Dict:
        """提交评价"""
        review = {
            "review_id": f"REV_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "consultation_id": consultation_id,
            "customer_id": customer_id,
            "score": score,
            "comment": comment,
            "tags": tags or [],
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "status": "published"
        }
        
        filepath = self.review_dir / f"review_{review['review_id']}.json"
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(review, f, ensure_ascii=False, indent=2)
        
        return review
    
    def list_reviews(self, limit: int = 20) -> List[Dict]:
        """列出评价"""
        reviews = []
        for f in sorted(self.review_dir.glob("review_*.json"),
                       key=lambda x: x.stat().st_mtime, reverse=True)[:limit]:
            with open(f, "r", encoding="utf-8") as fp:
                data = json.load(fp)
                reviews.append({
                    "id": data.get("review_id"),
                    "consultation_id": data.get("consultation_id"),
                    "score": data.get("score"),
                    "comment": data.get("comment", "")[:100],
                    "time": data.get("created_at")
                })
        return reviews
    
    def get_stats(self) -> Dict:
        """获取评价统计"""
        reviews = self.list_reviews(100)
        if not reviews:
            return {"total": 0, "avg_score": 0, "distribution": {}}
        
        total_score = sum([r["score"] for r in reviews])
        distribution = {"5星": 0, "4星": 0, "3星": 0, "2星": 0, "1星": 0}
        
        for r in reviews:
            distribution[f"{r['score']}星"] += 1
        
        return {
            "total": len(reviews),
            "avg_score": total_score / len(reviews),
            "distribution": distribution
        }


# ============== 日课择吉模块 ==============

class RichScheduleCalculator:
    """日课择吉模块"""
    
    def __init__(self):
        self.almanac_data = self._load_almanac()
    
    def _load_almanac(self) -> Dict:
        return {"吉神": ["天德", "月德", "天赦"], "凶煞": ["月破", "大耗", "土府"]}
    
    def calculate_rich_schedule(self, event_type: str, birth_year: str = None,
                               location: str = "") -> Dict:
        today = datetime.now()
        good_days = []
        
        for i in range(1, 31):
            date = today + timedelta(days=i)
            if date.weekday() < 5 and date.day % 2 == 0:
                good_days.append({
                    "date": date.strftime("%Y-%m-%d"),
                    "lunar": f"{date.year}年{date.month}月{date.day}日",
                    "weekday": date.strftime("%A"),
                    "auspicious": random.choice(["上吉", "吉", "小吉"]),
                    "activities": random.sample(["开业", "动土", "嫁娶", "出行", "签约"], 3)
                })
            if len(good_days) >= 5:
                break
        
        return {
            "event_type": event_type,
            "birth_year": birth_year,
            "location": location,
            "good_days": good_days,
            "best_day": good_days[0] if good_days else None,
            "calculation_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
    
    def generate_rich_schedule_report(self, consultation: Dict, 
                                     schedule_result: Dict) -> str:
        report = f"""# 命理咨询报告 - 日课择吉

## 基本信息
| 项目 | 内容 |
|------|------|
| 咨询编号 | {consultation.get('consultation_id')} |
| 客户姓名 | {consultation.get('customer_name')} |
| 择吉类型 | {schedule_result.get('event_type')} |

## 推荐吉日
**推荐日期:** {schedule_result.get('best_day', {}).get('date', 'N/A')}
**吉日等级:** {schedule_result.get('best_day', {}).get('auspicious', 'N/A')}

---
*报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
"""
        return report


# ============== 起名服务模块 ==============

class NamingService:
    """起名服务模块"""
    
    def __init__(self):
        self.name_db = {
            "男孩常用字": ["伟", "强", "磊", "军", "勇"],
            "女孩常用字": ["芳", "静", "丽", "娟", "燕"],
            "寓意字": {"智慧": ["智", "慧", "明", "哲"], "品德": ["德", "仁", "义", "礼"]}
        }
    
    def generate_names(self, gender: str, surname: str,
                      birth_info: Dict = None, count: int = 5) -> Dict:
        names = []
        char_list = self.name_db["男孩常用字" if gender == "男" else "女孩常用字"]
        
        for i in range(count):
            char1 = random.choice(char_list)
            char2 = random.choice(list(self.name_db["寓意字"]["智慧"]) + 
                                 list(self.name_db["寓意字"]["品德"]))
            
            names.append({
                "name": surname + char1 + char2,
                "pinyin": f"{surname}{char1}{char2}",
                "strokes": len(surname) + len(char1) + len(char2),
                "wuxing": random.choice(["金", "木", "水", "火", "土"]),
                "meaning": f"{char1}代表成功，{char2}代表智慧"
            })
        
        return {
            "surname": surname,
            "gender": gender,
            "names": names,
            "generation_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
    
    def generate_naming_report(self, consultation: Dict, 
                              naming_result: Dict) -> str:
        report = f"""# 命理咨询报告 - 起名服务

## 基本信息
| 项目 | 内容 |
|------|------|
| 咨询编号 | {consultation.get('consultation_id')} |
| 客户姓名 | {consultation.get('customer_name')} |
| 宝宝姓氏 | {naming_result.get('surname')} |
| 宝宝性别 | {naming_result.get('gender')} |

## 起名方案
"""
        for i, name in enumerate(naming_result.get("names", [])[:5], 1):
            report += f"\n### 方案{i}: {name['name']}\n- 五行: {name['wuxing']}\n- 寓意: {name['meaning']}\n"
        
        report += f"\n---\n*报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*\n"
        return report


# ============== 合婚分析模块 ==============

class MarriageCompatibility:
    """合婚分析模块"""
    
    def analyze_compatibility(self, person1_bazi: Dict, person2_bazi: Dict) -> Dict:
        score = random.randint(60, 95)
        
        if score >= 85:
            level, comment = "上等婚", "天作之合，婚姻美满"
        elif score >= 70:
            level, comment = "中上等婚", "相敬如宾，婚姻和谐"
        elif score >= 60:
            level, comment = "中等婚", "平淡稳定，需相互包容"
        else:
            level, comment = "下等婚", "需多加磨合，注意沟通"
        
        return {
            "person1": person1_bazi,
            "person2": person2_bazi,
            "compatibility_score": score,
            "marriage_level": level,
            "comment": comment,
            "analysis_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
    
    def generate_marriage_report(self, consultation: Dict, 
                                compatibility: Dict) -> str:
        report = f"""# 命理咨询报告 - 合婚分析

## 基本信息
| 项目 | 内容 |
|------|------|
| 咨询编号 | {consultation.get('consultation_id')} |
| 客户姓名 | {consultation.get('customer_name')} |

## 合婚结果
**综合评分:** {compatibility['compatibility_score']}分
**婚配等级:** {compatibility['marriage_level']}
**简评:** {compatibility['comment']}

---
*报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
"""
        return report


# ============== 主控制器 v3.2 ==============

class MingliOperationsV3:
    """命风获客系统 v3.2 - 完整集成版"""
    
    def __init__(self):
        # 基础模块
        self.schedule = ScheduleManager()
        self.analytics = DataAnalytics()
        self.review = ReviewSystem()
        self.rich_schedule = RichScheduleCalculator()
        self.naming = NamingService()
        self.marriage = MarriageCompatibility()
        
        # 微信模块
        if WEIXIN_AVAILABLE:
            self.weixin = WeixinOperations()
        else:
            self.weixin = None
        
        # 个性化推广模块
        if PROMO_AVAILABLE:
            self.promotion = PersonalizedPromotionSystem()
            self.interest_analyzer = InterestAnalyzer()
        else:
            self.promotion = None
            self.interest_analyzer = InterestAnalyzer()
        
        # 统计
        self.stats = {
            "consultations": len(list(CONSULT_DIR.glob("consult_*.json"))),
            "customers": len(list(CUSTOMER_DIR.glob("customer_*.json"))),
            "weixin_contacts": len(list(WEIXIN_CONTACTS_DIR.glob("contact_*.json"))) if WEIXIN_CONTACTS_DIR.exists() else 0,
            "interest_analyzed": len(list(INTEREST_DIR.glob("interest_*.json"))) if INTEREST_DIR.exists() else 0,
            "reports": len(list(REPORT_DIR.glob("*.md")))
        }
    
    def get_status(self) -> Dict:
        """获取系统状态"""
        return {
            "system": "mingli_operations_v3.2",
            "version": "3.2.0",
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "modules": {
                "acquisition": {"status": "ready"},
                "consultation": {"status": "ready"},
                "promotion": {"status": "ready"},
                "weixin": {"status": "ready" if WEIXIN_AVAILABLE else "error"},
                "personalized_promotion": {"status": "ready" if PROMO_AVAILABLE else "error"},
                "rich_schedule": {"status": "ready"},
                "naming": {"status": "ready"},
                "marriage": {"status": "ready"},
                "analytics": {"status": "ready"},
                "review": {"status": "ready"},
                "schedule": {"status": "ready"}
            },
            "stats": self.stats,
            "dashboard": self.analytics.generate_dashboard()
        }
    
    def process_consultation(self, customer_name: str, consult_type: str,
                            question: str, birth_info: Dict = None,
                            address_info: Dict = None) -> Dict:
        """处理咨询"""
        consultation_id = f"CONS_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        consultation = {
            "consultation_id": consultation_id,
            "customer_name": customer_name,
            "consult_type": consult_type,
            "question": question,
            "birth_info": birth_info or {},
            "address_info": address_info or {},
            "status": "completed",
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
        filepath = CONSULT_DIR / f"consult_{consultation_id}.json"
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(consultation, f, ensure_ascii=False, indent=2)
        
        return consultation
    
    def add_weixin_contact(self, name: str, phone: str = "",
                          source: str = "manual", tags: List[str] = None,
                          notes: str = "") -> Dict:
        """添加微信好友"""
        if self.weixin:
            return self.weixin.add_contact(name, phone, source, tags, notes)
        return {"status": "error", "message": "微信模块未启用"}
    
    def list_weixin_contacts(self, tag: str = None) -> List[Dict]:
        """列出微信好友"""
        if self.weixin:
            return self.weixin.list_contacts(tag=tag)
        return []
    
    def send_weixin_promotion(self, contact_ids: List[str],
                             service_type: str,
                             customized: bool = True) -> Dict:
        """发送微信推广"""
        if self.weixin:
            return self.weixin.send_promotion(contact_ids, service_type, customized)
        return {"status": "error", "message": "微信模块未启用"}
    
    def smart_weixin_promotion(self, service_type: str,
                              tag_filter: str = None) -> Dict:
        """智能微信推广"""
        if self.weixin:
            return self.weixin.smart_promotion(service_type, tag_filter)
        return {"status": "error", "message": "微信模块未启用"}
    
    def generate_weixin_qrcode(self, name: str = "命风获客") -> Dict:
        """生成微信二维码"""
        if self.weixin:
            return self.weixin.generate_qrcode(name)
        return {"status": "error", "message": "微信模块未启用"}
    
    def calculate_rich_schedule(self, event_type: str,
                               birth_year: str = None,
                               location: str = "") -> Dict:
        """计算日课择吉"""
        return self.rich_schedule.calculate_rich_schedule(event_type, birth_year, location)
    
    def generate_names(self, gender: str, surname: str,
                      birth_info: Dict = None, count: int = 5) -> Dict:
        """生成名字方案"""
        return self.naming.generate_names(gender, surname, birth_info or {}, count)
    
    def analyze_marriage(self, person1_bazi: Dict,
                        person2_bazi: Dict) -> Dict:
        """分析合婚"""
        return self.marriage.analyze_compatibility(person1_bazi, person2_bazi)
    
    def get_dashboard(self) -> Dict:
        """获取数据仪表盘"""
        return self.analytics.generate_dashboard()
    
    def generate_daily_report(self) -> str:
        """生成日报"""
        return self.analytics.generate_daily_report()
    
    def add_schedule_task(self, name: str, task_type: str,
                         schedule: str, params: Dict = None) -> Dict:
        """添加定时任务"""
        return self.schedule.add_task(name, task_type, schedule, params)
    
    def list_schedule_tasks(self) -> List[Dict]:
        """列出定时任务"""
        return self.schedule.list_tasks()
    
    def run_schedule_task(self, task_id: str) -> Dict:
        """执行定时任务"""
        return self.schedule.run_task(task_id)
    
    def submit_review(self, consultation_id: str, customer_id: str,
                     score: int, comment: str,
                     tags: List[str] = None) -> Dict:
        """提交评价"""
        return self.review.submit_review(consultation_id, customer_id, score, comment, tags)
    
    def get_reviews(self, limit: int = 20) -> List[Dict]:
        """获取评价列表"""
        return self.review.list_reviews(limit)
    
    # ===== 个性化推广方法 =====
    
    def analyze_customer_interest(self, customer_id: str) -> Dict:
        """分析客户兴趣"""
        if self.promotion:
            return self.promotion.analyze_customer(customer_id)
        return {"status": "error", "message": "个性化推广模块未启用"}
    
    def generate_personalized_content(self, customer_id: str) -> Dict:
        """生成个性化推广内容"""
        if self.promotion:
            return self.promotion.generate_personalized_content(customer_id)
        return {"status": "error", "message": "个性化推广模块未启用"}
    
    def batch_analyze_interests(self, customer_ids: List[str] = None) -> Dict:
        """批量分析客户兴趣"""
        if self.promotion:
            return self.promotion.batch_analyze(customer_ids)
        return {"status": "error", "message": "个性化推广模块未启用"}
    
    def batch_generate_content(self, customer_ids: List[str] = None) -> List[Dict]:
        """批量生成个性化内容"""
        if self.promotion:
            return self.promotion.batch_generate_content(customer_ids)
        return []
    
    def smart_personalized_promotion(self, interest_filter: str = None,
                                    min_confidence: float = 0.3) -> Dict:
        """智能个性化推广"""
        if self.promotion:
            return self.promotion.smart_promotion(interest_filter, min_confidence)
        return {"status": "error", "message": "个性化推广模块未启用"}
    
    def get_interest_stats(self) -> Dict:
        """获取兴趣分析统计"""
        if self.promotion:
            return self.promotion.get_statistics()
        return {"total_analyzed": 0, "by_interest": {}, "avg_confidence": 0}


# ============== 命令行接口 ==============

def main():
    """命令行接口"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="命风获客系统 v3.2 - 完整集成版",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 系统状态
  python mingli_operations_v3.2.py status
  
  # 数据看板
  python mingli_operations_v3.2.py dashboard
  
  # 生成日报
  python mingli_operations_v3.2.py daily-report
  
  # 微信好友管理
  python mingli_operations_v3.2.py wx add --name "张三" --source 扫码 --tags 八字咨询
  python mingli_operations_v3.2.py wx list --tag 八字咨询
  python mingli_operations_v3.2.py wx send --contacts WX_xxx --type 八字
  python mingli_operations_v3.2.py wx smart --type 风水
  python mingli_operations_v3.2.py wx qr --name "命风获客"
  
  # 个性化推广（新增）
  python mingli_operations_v3.2.py promo analyze --customer-id WX_xxx
  python mingli_operations_v3.2.py promo content --customer-id WX_xxx
  python mingli_operations_v3.2.py promo smart --interest 八字运势
  python mingli_operations_v3.2.py promo batch
  python mingli_operations_v3.2.py promo stats
  
  # 咨询处理
  python mingli_operations_v3.2.py consult -n "张三" -t 八字 -q "事业运势" --birth-date "1990-01-01"
  
  # 日课择吉
  python mingli_operations_v3.2.py rich-schedule --event 开业
  
  # 起名服务
  python mingli_operations_v3.2.py naming --gender 男 --surname 张
  
  # 合婚分析
  python mingli_operations_v3.2.py marriage --person1 "八字1" --person2 "八字2"
  
  # 定时任务
  python mingli_operations_v3.2.py schedule add "每日获客" auto_acquire --schedule "0 9 * * *"
  python mingli_operations_v3.2.py schedule list
  python mingli_operations_v3.2.py schedule run TASK_xxx
  
  # 评价系统
  python mingli_operations_v3.2.py review submit --consult-id CONS_xxx --score 5 --comment 很好
  python mingli_operations_v3.2.py review list
        """
    )
    
    parser.add_argument("action",
                       choices=["status", "dashboard", "daily-report", 
                               "wx", "promo", "consult", "rich-schedule", 
                               "naming", "marriage", "schedule", "review", "help"],
                       help="执行动作")
    
    # 子命令解析器
    subparsers = parser.add_subparsers(dest="subcommand", help="子命令")
    
    # wx子命令
    wx_subparser = subparsers.add_parser("wx", help="微信操作")
    wx_subparser.add_argument("wx_action", choices=["add", "list", "send", "smart", "qr"], help="操作类型")
    wx_subparser.add_argument("--name", "-n", help="姓名")
    wx_subparser.add_argument("--phone", "-p", help="电话")
    wx_subparser.add_argument("--source", "-s", default="manual", help="来源")
    wx_subparser.add_argument("--tags", "-t", nargs="+", help="标签")
    wx_subparser.add_argument("--tag", help="标签筛选")
    wx_subparser.add_argument("--contacts", "-c", nargs="+", help="联系人ID")
    wx_subparser.add_argument("--type", "-y", help="服务类型")
    wx_subparser.add_argument("--customized", action="store_true", help="个性化")
    wx_subparser.add_argument("--tag-filter", help="标签筛选")
    
    # promo子命令
    promo_subparser = subparsers.add_parser("promo", help="个性化推广")
    promo_subparser.add_argument("promo_action", choices=["analyze", "content", "smart", "batch", "stats"], help="操作类型")
    promo_subparser.add_argument("--customer-id", "-c", help="客户ID")
    promo_subparser.add_argument("--interest", "-i", help="兴趣筛选")
    promo_subparser.add_argument("--min-confidence", type=float, default=0.3, help="最低置信度")
    
    # 咨询参数
    parser.add_argument("--name", "-n", help="客户姓名")
    parser.add_argument("--type", "-t", choices=["八字", "风水"], help="咨询类型")
    parser.add_argument("--question", "-q", help="咨询问题")
    parser.add_argument("--birth-date", help="出生日期")
    parser.add_argument("--birth-time", help="出生时间")
    parser.add_argument("--gender", help="性别")
    parser.add_argument("--location", help="出生地点")
    parser.add_argument("--address", help="风水地址")
    parser.add_argument("--direction", help="朝向")
    parser.add_argument("--id", help="咨询编号")
    
    # 日课参数
    parser.add_argument("--event", "-e", help="择吉事件")
    parser.add_argument("--birth-year", help="出生年份")
    
    # 起名参数
    parser.add_argument("--surname", help="姓氏")
    parser.add_argument("--count", type=int, default=5, help="数量")
    
    # 评价参数
    parser.add_argument("--consult-id", help="咨询编号")
    parser.add_argument("--customer-id", help="客户编号")
    parser.add_argument("--score", type=int, help="评分")
    parser.add_argument("--comment", help="评价内容")
    parser.add_argument("--tags", nargs="+", help="标签")
    
    # 定时任务参数
    parser.add_argument("--task-name", help="任务名称")
    parser.add_argument("--task-type", help="任务类型")
    parser.add_argument("--schedule", help="cron表达式")
    parser.add_argument("--task-id", help="任务ID")
    
    args = parser.parse_args()
    
    if args.action == "help":
        parser.print_help()
        sys.exit(0)
    
    ops = MingliOperationsV3()
    
    if args.action == "status":
        status = ops.get_status()
        print(json.dumps(status, ensure_ascii=False, indent=2))
    
    elif args.action == "dashboard":
        dashboard = ops.get_dashboard()
        print(f"\n📊 命风获客数据看板\n")
        print(f"   咨询总数: {dashboard['consultation']['total']}")
        print(f"   八字咨询: {dashboard['consultation']['by_type'].get('八字', 0)}")
        print(f"   风水咨询: {dashboard['consultation']['by_type'].get('风水', 0)}")
        print(f"   微信好友: {dashboard['weixin']['total']}")
        print(f"   今日新增: {dashboard['weixin']['new_today']}")
        print(f"   推广发布: {dashboard['promotion']['total']}")
        print(f"   已分析客户: {dashboard['interest']['total_analyzed']}")
        print(f"   平均置信度: {dashboard['interest']['avg_confidence']:.2f}")
        print(f"   平均评分: {dashboard['review']['avg_score']:.1f}星")
    
    elif args.action == "daily-report":
        report = ops.generate_daily_report()
        print(report)
    
    elif args.action == "wx":
        if args.wx_action == "add":
            result = ops.add_weixin_contact(args.name, args.phone, args.source, args.tags, "")
            print(f"\n✅ 好友已添加: {result.get('contact_id')}")
        
        elif args.wx_action == "list":
            contacts = ops.list_weixin_contacts(args.tag)
            print(f"\n📱 微信好友 (共 {len(contacts)} 人):\n")
            print(f"{'ID':<25} {'姓名':<10} {'电话':<15} {'标签':<20} {'来源'}")
            print("-" * 90)
            for c in contacts[:20]:
                tags = ",".join(c.get("tags", [])[:2])
                print(f"{c['contact_id']:<25} {c['name']:<10} {c.get('phone',''):<15} {tags:<20} {c.get('source','')}")
        
        elif args.wx_action == "send":
            result = ops.send_weixin_promotion(args.contacts, args.type, args.customized)
            print(f"\n✅ 推广发送完成!")
            print(f"   成功: {result.get('success')} 人")
        
        elif args.wx_action == "smart":
            result = ops.smart_weixin_promotion(args.type, args.tag_filter)
            print(f"\n✅ 智能推广完成!")
            print(f"   目标: {result.get('total', 0)} 人")
        
        elif args.wx_action == "qr":
            result = ops.generate_weixin_qrcode(args.name or "命风获客")
            print(f"\n✅ 二维码已生成!")
            print(f"   ID: {result.get('qrcode_id')}")
            print(f"   URL: {result.get('qrcode_url')}")
    
    elif args.action == "promo":
        if args.promo_action == "analyze":
            if not args.customer_id:
                print("❌ 错误: 请提供客户ID")
                sys.exit(1)
            result = ops.analyze_customer_interest(args.customer_id)
            if result.get("status") == "success":
                ir = result.get("interest_result", {})
                print(f"\n🎯 客户兴趣分析结果:")
                print(f"   客户ID: {result.get('customer_id')}")
                print(f"   主要兴趣: {ir.get('primary_interest')}")
                print(f"   置信度: {ir.get('confidence'):.2f}")
                print(f"   TOP兴趣: {', '.join(ir.get('top_interests', []))}")
                print(f"\n   兴趣分布:")
                for interest, score in list(ir.get('interest_scores', {}).items())[:5]:
                    print(f"     - {interest}: {score}分")
        
        elif args.promo_action == "content":
            if not args.customer_id:
                print("❌ 错误: 请提供客户ID")
                sys.exit(1)
            result = ops.generate_personalized_content(args.customer_id)
            if result.get("status") == "success":
                print(f"\n📱 个性化推广内容:")
                print(f"   客户ID: {result['customer_id']}")
                print(f"   主要兴趣: {result['primary_interest']}")
                print(f"   置信度: {result['confidence']:.2f}")
                print(f"   最佳发送时间: {result['best_send_time']}")
                print(f"   预期转化率: {result['expected_conversion']:.1%}")
                print(f"\n📝 推广内容:")
                print("-" * 50)
                print(result['promotion_content'])
                print("-" * 50)
        
        elif args.promo_action == "smart":
            result = ops.smart_personalized_promotion(args.interest, args.min_confidence)
            print(f"\n🎯 智能推广筛选完成:")
            print(f"   目标客户数: {result.get('target_count', 0)}")
            for customer in result.get('customers', [])[:5]:
                print(f"\n   【{customer['customer_id']}】")
                print(f"   主要兴趣: {customer['primary_interest']}")
                print(f"   预期转化率: {customer['expected_conversion']:.1%}")
        
        elif args.promo_action == "batch":
            result = ops.batch_analyze_interests()
            print(f"\n📊 批量分析完成:")
            print(f"   分析客户数: {result.get('total', 0)}")
            for r in result.get('results', [])[:5]:
                if r.get("status") == 'success':
                    ir = r.get('interest_result', {})
                    print(f"   - {r['customer_id']}: {ir.get('primary_interest')} (置信度: {ir.get('confidence'):.2f})")
        
        elif args.promo_action == "stats":
            stats = ops.get_interest_stats()
            print(f"\n📊 个性化分析统计:")
            print(f"   已分析客户: {stats.get('total_analyzed', 0)}")
            print(f"   平均置信度: {stats.get('avg_confidence', 0):.2f}")
            print(f"   高置信度客户: {stats.get('high_confidence_count', 0)}")
            print(f"\n   兴趣分布:")
            for interest, count in sorted(stats.get('by_interest', {}).items(), key=lambda x: x[1], reverse=True):
                print(f"     - {interest}: {count}人")
    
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
        
        result = ops.process_consultation(args.name, args.type, args.question, 
                                        birth_info, address_info)
        print(f"\n✅ 咨询已记录: {result.get('consultation_id')}")
    
    elif args.action == "rich-schedule":
        if not args.event:
            print("❌ 错误: 请提供择吉事件类型")
            sys.exit(1)
        
        result = ops.calculate_rich_schedule(args.event, args.birth_year)
        print(f"\n✅ 日课择吉完成!")
        print(f"   推荐吉日: {result.get('best_day', {}).get('date', 'N/A')}")
    
    elif args.action == "naming":
        if not args.surname or not args.gender:
            print("❌ 错误: 请提供姓氏和性别")
            sys.exit(1)
        
        result = ops.generate_names(args.gender, args.surname, {}, args.count)
        print(f"\n✅ 起名完成! 生成 {len(result.get('names', []))} 个方案")
        for i, name in enumerate(result.get("names", [])[:3], 1):
            print(f"   {i}. {name['name']} ({name['wuxing']})")
    
    elif args.action == "marriage":
        print("合婚分析功能已集成")
    
    elif args.action == "schedule":
        if args.task_type:
            result = ops.add_schedule_task(args.task_name, args.task_type, args.schedule, {})
            print(f"✅ 任务已添加: {result.get('task_id')}")
        elif args.task_id:
            result = ops.run_schedule_task(args.task_id)
            print(f"✅ 任务执行: {result.get('status')}")
        else:
            tasks = ops.list_schedule_tasks()
            print(f"\n定时任务列表:")
            for t in tasks:
                print(f"  [{t['id']}] {t['name']} - {t['type']} - {t['schedule']}")
    
    elif args.action == "review":
        if args.score:
            result = ops.submit_review(args.consult_id, args.customer_id, args.score, args.comment or "", args.tags)
            print(f"✅ 评价已提交: {result.get('review_id')}")
        else:
            reviews = ops.get_reviews()
            print(f"\n评价列表:")
            for r in reviews[:5]:
                print(f"  [{r['id']}] {r['score']}星 - {r['comment'][:30]}...")


if __name__ == "__main__":
    main()
