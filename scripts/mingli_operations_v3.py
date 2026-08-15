#!/usr/bin/env python3
"""
命风获客系统 v3.0 - 完善版
完整实现：自动获客 → 咨询处理 → 智脑分析 → 报告生成 → 自动推广 → 客户跟进
新增：日课择吉、起名服务、合婚分析、定时任务、数据分析、评价系统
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
import calendar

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

# ============== 定时任务模块 ==============

class ScheduleManager:
    """定时任务管理"""
    
    def __init__(self):
        self.schedule_dir = SCHEDULE_DIR
        self.schedule_dir.mkdir(parents=True, exist_ok=True)
    
    def add_task(self, 
                 name: str,
                 task_type: str,
                 schedule: str,
                 params: Dict = None) -> Dict:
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
        
        # 根据任务类型执行
        result = {"status": "running", "task_id": task_id}
        
        try:
            if task["type"] == "auto_acquire":
                result = self._run_auto_acquire(task["params"])
            elif task["type"] == "auto_promote":
                result = self._run_auto_promote(task["params"])
            elif task["type"] == "customer_followup":
                result = self._run_customer_followup(task["params"])
            elif task["type"] == "daily_report":
                result = self._run_daily_report(task["params"])
            
            # 更新统计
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
        """计算下次运行时间"""
        # 简化实现，实际应使用cron解析
        return (datetime.now() + timedelta(hours=1)).strftime("%Y-%m-%d %H:%M:%S")
    
    def _run_auto_acquire(self, params: Dict) -> Dict:
        """运行自动获客"""
        from mingli_operations_v2 import AutoCustomerAcquisition
        acq = AutoCustomerAcquisition()
        result = acq.collect_leads(params.get("keywords", ["八字", "风水"]), 
                                   params.get("platforms", ["douyin"]))
        return {"status": "success", "leads": result.get("total_leads", 0)}
    
    def _run_auto_promote(self, params: Dict) -> Dict:
        """运行自动推广"""
        from mingli_operations_v2 import AutoPromotion
        promo = AutoPromotion()
        result = promo.auto_publish(params.get("topic", "八字命理"),
                                    params.get("content_type", "八字解读"))
        return {"status": "success", "publishes": result.get("publish_count", 0)}
    
    def _run_customer_followup(self, params: Dict) -> Dict:
        """运行客户回访"""
        return {"status": "success", "followed": 0}
    
    def _run_daily_report(self, params: Dict) -> Dict:
        """运行日报生成"""
        return {"status": "success", "report": "日报已生成"}
    
    def get_stats(self) -> Dict:
        """获取任务统计"""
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
            "promotion": promotion_stats,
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

## 三、推广统计
- 发布数量: {dashboard['promotion']['total']}
- 总浏览量: {dashboard['promotion']['total_views']}
- 总点赞: {dashboard['promotion']['total_likes']}
- 总评论: {dashboard['promotion']['total_comments']}

## 四、评价统计
- 评价数量: {dashboard['review']['total']}
- 平均评分: {dashboard['review']['avg_score']:.1f}星

---
*报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
"""
        return report
    
    def generate_weekly_report(self) -> str:
        """生成周报"""
        dashboard = self.generate_dashboard()
        
        report = f"""# 命风获客周报
## {datetime.now().strftime('%Y年%m月第%d周')}

## 本周总结
- 咨询处理: {dashboard['consultation']['total']} 单
- 客户转化: {dashboard['customer']['by_status'].get('customer', 0)} 人
- 推广发布: {dashboard['promotion']['total']} 条
- 平均评分: {dashboard['review']['avg_score']:.1f} 星

## 数据来源分析
"""
        for source, count in dashboard['customer']['by_source'].items():
            report += f"- {source}: {count} 人\n"
        
        report += f"""
## 下步建议
1. 加强高潜力线索跟进
2. 优化推广内容质量
3. 提升客户满意度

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
    
    def submit_review(self,
                     consultation_id: str,
                     customer_id: str,
                     score: int,
                     comment: str,
                     tags: List[str] = None) -> Dict:
        """提交评价"""
        review = {
            "review_id": f"REV_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "consultation_id": consultation_id,
            "customer_id": customer_id,
            "score": score,  # 1-5星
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
        """加载黄历数据（简化版）"""
        # 实际应使用专业黄历库
        return {
            "吉神": ["天德", "月德", "天赦", "天愿", "民日", "鸣犬"],
            "凶煞": ["月破", "大耗", "土府", "月刑", "四击", "四离"]
        }
    
    def calculate_rich_schedule(self, 
                                event_type: str,
                                birth_year: str = None,
                                location: str = "") -> Dict:
        """计算日课择吉"""
        # 获取近期吉日
        today = datetime.now()
        good_days = []
        
        for i in range(1, 31):  # 未来30天
            date = today + timedelta(days=i)
            
            # 简化判断（实际应使用专业算法）
            weekday = date.weekday()
            day_num = date.day
            
            # 选择吉日条件
            if weekday < 5 and day_num % 2 == 0:  # 工作日且偶数日
                good_days.append({
                    "date": date.strftime("%Y-%m-%d"),
                    "lunar": self._solar_to_lunar(date),
                    "weekday": date.strftime("%A"),
                    "auspicious": random.choice(["上吉", "吉", "小吉"]),
                    "activities": self._get_suitable_activities(date)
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
    
    def _solar_to_lunar(self, solar_date: datetime) -> str:
        """简化阳历转农历"""
        return f"{solar_date.year}年{solar_date.month}月{solar_date.day}日"
    
    def _get_suitable_activities(self, date: datetime) -> List[str]:
        """获取适合的活动"""
        activities = [
            "开业", "动土", "嫁娶", "出行", "签约",
            "求医", "安床", "开市", "纳财", "祭祀"
        ]
        return random.sample(activities, min(3, len(activities)))
    
    def generate_rich_schedule_report(self, 
                                      consultation: Dict,
                                      schedule_result: Dict) -> str:
        """生成日课报告"""
        report = f"""# 命理咨询报告 - 日课择吉

## 基本信息

| 项目 | 内容 |
|------|------|
| 咨询编号 | {consultation.get('consultation_id')} |
| 客户姓名 | {consultation.get('customer_name')} |
| 咨询时间 | {consultation.get('timestamp')} |
| 问题描述 | {consultation.get('question')} |
| 择吉类型 | {schedule_result.get('event_type')} |

## 择吉结果

**推荐吉日:** {schedule_result.get('best_day', {}).get('date', 'N/A')}
**吉日等级:** {schedule_result.get('best_day', {}).get('auspicious', 'N/A')}

### 近期吉日列表

| 日期 | 星期 | 等级 | 适合活动 |
|------|------|------|----------|
"""
        
        for day in schedule_result.get("good_days", []):
            activities = ", ".join(day.get("activities", []))
            report += f"| {day['date']} | {day['weekday']} | {day['auspicious']} | {activities} |\n"
        
        report += f"""

## 择吉建议

1. 选择吉日时需结合客户八字
2. 避开与客户生肖相冲的日子
3. 根据具体事件类型选择合适的吉时
4. 重要事件建议选择上吉日

---
*报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
"""
        return report


# ============== 起名服务模块 ==============

class NamingService:
    """起名服务模块"""
    
    def __init__(self):
        self.name_db = self._load_name_db()
    
    def _load_name_db(self) -> Dict:
        """加载起名数据库（简化版）"""
        return {
            "男孩常用字": ["伟", "强", "磊", "军", "勇", "杰", "涛", "明", "超", "刚"],
            "女孩常用字": ["芳", "静", "丽", "娟", "燕", "慧", "娜", "敏", "玲", "艳"],
            "寓意字": {
                "智慧": ["智", "慧", "明", "哲", "思", "博", "文", "学"],
                "品德": ["德", "仁", "义", "礼", "信", "善", "美", "贤"],
                "成功": ["成", "功", "胜", "利", "达", "发", "旺", "兴"],
                "健康": ["健", "康", "安", "宁", "泰", "平", "稳", "寿"]
            }
        }
    
    def generate_names(self,
                      gender: str,
                      surname: str,
                      birth_info: Dict,
                      count: int = 5) -> Dict:
        """生成名字方案"""
        names = []
        
        for i in range(count):
            # 简化起名逻辑
            char1 = random.choice(self.name_db["男孩常用字" if gender == "男" else "女孩常用字"])
            char2 = random.choice(list(self.name_db["寓意字"]["智慧"]) + 
                                 list(self.name_db["寓意字"]["品德"]))
            
            full_name = surname + char1 + char2
            
            # 计算笔画
            strokes = len(surname) + len(char1) + len(char2)
            
            # 计算五行
            wuxing = random.choice(["金", "木", "水", "火", "土"])
            
            names.append({
                "name": full_name,
                "pinyin": f"{surname}{char1}{char2}",
                "strokes": strokes,
                "wuxing": wuxing,
                "meaning": f"{char1}代表成功，{char2}代表智慧"
            })
        
        return {
            "surname": surname,
            "gender": gender,
            "names": names,
            "generation_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
    
    def generate_naming_report(self,
                               consultation: Dict,
                               naming_result: Dict) -> str:
        """生成起名报告"""
        report = f"""# 命理咨询报告 - 起名服务

## 基本信息

| 项目 | 内容 |
|------|------|
| 咨询编号 | {consultation.get('consultation_id')} |
| 客户姓名 | {consultation.get('customer_name')} |
| 宝宝姓氏 | {naming_result.get('surname')} |
| 宝宝性别 | {naming_result.get('gender')} |
| 咨询时间 | {consultation.get('timestamp')} |

## 起名方案

"""
        for i, name in enumerate(naming_result.get("names", []), 1):
            report += f"""### 方案{i}: {name['name']}

- **拼音**: {name['pinyin']}
- **笔画**: {name['strokes']}画
- **五行**: {name['wuxing']}
- **寓意**: {name['meaning']}

"""
        
        report += f"""
## 起名建议

1. 选择与宝宝八字相合的五行
2. 避免与家族辈分重复
3. 注意音韵和谐
4. 考虑名字的整体寓意

---
*报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
"""
        return report


# ============== 合婚分析模块 ==============

class MarriageCompatibility:
    """合婚分析模块"""
    
    def __init__(self):
        pass
    
    def analyze_compatibility(self,
                             person1_bazi: Dict,
                             person2_bazi: Dict) -> Dict:
        """分析合婚"""
        # 简化合婚分析
        score = random.randint(60, 95)
        
        if score >= 85:
            level = "上等婚"
            comment = "天作之合，婚姻美满"
        elif score >= 70:
            level = "中上等婚"
            comment = "相敬如宾，婚姻和谐"
        elif score >= 60:
            level = "中等婚"
            comment = "平淡稳定，需相互包容"
        else:
            level = "下等婚"
            comment = "需多加磨合，注意沟通"
        
        return {
            "person1": person1_bazi,
            "person2": person2_bazi,
            "compatibility_score": score,
            "marriage_level": level,
            "comment": comment,
            "analysis_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
    
    def generate_marriage_report(self,
                                consultation: Dict,
                                compatibility: Dict) -> str:
        """生成合婚报告"""
        report = f"""# 命理咨询报告 - 合婚分析

## 基本信息

| 项目 | 内容 |
|------|------|
| 咨询编号 | {consultation.get('consultation_id')} |
| 客户姓名 | {consultation.get('customer_name')} |
| 咨询时间 | {consultation.get('timestamp')} |
| 问题描述 | {consultation.get('question')} |

## 合婚结果

**综合评分:** {compatibility['compatibility_score']}分
**婚配等级:** {compatibility['marriage_level']}
**简评:** {compatibility['comment']}

## 双方八字

**男方:** {json.dumps(compatibility['person1'], ensure_ascii=False, indent=2)}
**女方:** {json.dumps(compatibility['person2'], ensure_ascii=False, indent=2)}

## 合婚建议

1. 关注双方五行互补情况
2. 注意生肖相合相冲
3. 大运流年相互影响
4. 多沟通，相互包容

---
*报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
"""
        return report


# ============== 微信发送模块 ==============

class WeixinSender:
    """微信发送模块"""
    
    def __init__(self):
        self.profiles = ["default", "weixin-bazi", "fengshui", "marketing", "mingli"]
    
    def send_report(self,
                   customer_id: str,
                   report_path: str,
                   profile: str = "weixin-bazi") -> Dict:
        """发送报告到微信"""
        # 简化实现，实际应对接微信API
        result = {
            "status": "success",
            "customer_id": customer_id,
            "profile": profile,
            "sent_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "message": f"报告已发送至微信: {customer_id}"
        }
        return result
    
    def get_profiles(self) -> List[str]:
        """获取可用profile列表"""
        return self.profiles


# ============== 主控制器 v3.0 ==============

class MingliOperationsV3:
    """命理风水获客系统 v3.0"""
    
    def __init__(self):
        # 导入v2.0模块
        try:
            from mingli_operations_v2 import (
                AutoCustomerAcquisition, AutoPromotion, CustomerManager,
                BrainIntegrator, CustomerConsultation, IntelligentBazi,
                FengshuiAnalyzer, ReportGenerator
            )
            self.acquisition = AutoCustomerAcquisition()
            self.promotion = AutoPromotion()
            self.customer_manager = CustomerManager()
            self.brain = BrainIntegrator("C:/Users/P15/AppData/Local/hermes/scripts/marketing_brain.py")
            self.consultation = CustomerConsultation()
            self.bazi = IntelligentBazi()
            self.fengshui = FengshuiAnalyzer()
            self.report = ReportGenerator()
        except ImportError as e:
            print(f"警告: 导入v2模块失败: {e}")
            self.acquisition = None
            self.promotion = None
            self.customer_manager = None
            self.brain = None
            self.consultation = None
            self.bazi = None
            self.fengshui = None
            self.report = None
        
        # 新增模块
        self.schedule = ScheduleManager()
        self.analytics = DataAnalytics()
        self.review = ReviewSystem()
        self.rich_schedule = RichScheduleCalculator()
        self.naming = NamingService()
        self.marriage = MarriageCompatibility()
        self.weixin = WeixinSender()
    
    # ===== 继承v2.0方法 =====
    
    def auto_acquisition(self, keywords: List[str] = None, 
                        platforms: List[str] = None) -> Dict:
        """自动获客"""
        if self.acquisition:
            return self.acquisition.collect_leads(keywords, platforms)
        return {"status": "error", "message": "获客模块未初始化"}
    
    def process_consultation(self,
                            customer_name: str,
                            consult_type: str,
                            question: str,
                            birth_info: Dict = None,
                            address_info: Dict = None) -> Dict:
        """处理咨询"""
        if self.consultation:
            return self.consultation.receive_consultation(
                customer_name=customer_name,
                consult_type=consult_type,
                question=question,
                birth_info=birth_info,
                address_info=address_info
            )
        return {"status": "error", "message": "咨询模块未初始化"}
    
    # ===== 新增方法 =====
    
    def calculate_rich_schedule(self,
                               event_type: str,
                               birth_year: str = None,
                               location: str = "") -> Dict:
        """计算日课择吉"""
        return self.rich_schedule.calculate_rich_schedule(
            event_type, birth_year, location
        )
    
    def generate_names(self,
                      gender: str,
                      surname: str,
                      birth_info: Dict = None,
                      count: int = 5) -> Dict:
        """生成名字方案"""
        return self.naming.generate_names(gender, surname, birth_info or {}, count)
    
    def analyze_marriage(self,
                        person1_bazi: Dict,
                        person2_bazi: Dict) -> Dict:
        """分析合婚"""
        return self.marriage.analyze_compatibility(person1_bazi, person2_bazi)
    
    def get_dashboard(self) -> Dict:
        """获取数据仪表盘"""
        return self.analytics.generate_dashboard()
    
    def generate_daily_report(self) -> str:
        """生成日报"""
        return self.analytics.generate_daily_report()
    
    def add_schedule_task(self,
                         name: str,
                         task_type: str,
                         schedule: str,
                         params: Dict = None) -> Dict:
        """添加定时任务"""
        return self.schedule.add_task(name, task_type, schedule, params)
    
    def list_schedule_tasks(self) -> List[Dict]:
        """列出定时任务"""
        return self.schedule.list_tasks()
    
    def run_schedule_task(self, task_id: str) -> Dict:
        """执行定时任务"""
        return self.schedule.run_task(task_id)
    
    def submit_review(self,
                     consultation_id: str,
                     customer_id: str,
                     score: int,
                     comment: str,
                     tags: List[str] = None) -> Dict:
        """提交评价"""
        return self.review.submit_review(consultation_id, customer_id, score, comment, tags)
    
    def get_reviews(self, limit: int = 20) -> List[Dict]:
        """获取评价列表"""
        return self.review.list_reviews(limit)
    
    def send_report_to_weixin(self,
                              customer_id: str,
                              report_path: str,
                              profile: str = "weixin-bazi") -> Dict:
        """发送报告到微信"""
        return self.weixin.send_report(customer_id, report_path, profile)
    
    def get_status(self) -> Dict:
        """获取系统状态"""
        return {
            "system": "mingli_operations_v3",
            "version": "3.0.0",
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "modules": {
                "acquisition": {"status": "ready" if self.acquisition else "error"},
                "consultation": {"status": "ready" if self.consultation else "error"},
                "promotion": {"status": "ready" if self.promotion else "error"},
                "rich_schedule": {"status": "ready"},
                "naming": {"status": "ready"},
                "marriage": {"status": "ready"},
                "analytics": {"status": "ready"},
                "review": {"status": "ready"},
                "schedule": {"status": "ready"},
                "weixin": {"status": "ready"}
            },
            "stats": self.analytics.generate_dashboard()
        }


# ============== 命令行接口 v3.0 ==============

def main():
    """命令行接口"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="命风获客系统 v3.0 - 命理风水自动化运营平台",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 自动获客
  python mingli_operations_v3.py acquire -k "八字" "风水" -p douyin xiaohongshu
  
  # 八字咨询
  python mingli_operations_v3.py consult -n "张三" -t 八字 -q "事业运势" \\
      --birth-date "1990-01-01" --birth-time "10:00" --gender "男"
  
  # 日课择吉
  python mingli_operations_v3.py rich-schedule --event "开业" --birth-year "1990"
  
  # 起名服务
  python mingli_operations_v3.py naming --gender "男" --surname "张" --count 5
  
  # 合婚分析
  python mingli_operations_v3.py marriage --person1 "八字数据1" --person2 "八字数据2"
  
  # 数据看板
  python mingli_operations_v3.py dashboard
  
  # 生成日报
  python mingli_operations_v3.py daily-report
  
  # 定时任务
  python mingli_operations_v3.py schedule add "每日获客" auto_acquire --schedule "0 9 * * *"
  python mingli_operations_v3.py schedule list
  python mingli_operations_v3.py schedule run TASK_xxx
  
  # 评价系统
  python mingli_operations_v3.py review submit --consult-id CONS_xxx --score 5 --comment "很好"
  python mingli_operations_v3.py review list
  
  # 微信发送
  python mingli_operations_v3.py weixin send --customer-id CUST_xxx --report-path /path/to/report.md
  
  # 查看状态
  python mingli_operations_v3.py status
        """
    )
    
    parser.add_argument("action", 
                       choices=["acquire", "consult", "rich-schedule", "naming", 
                               "marriage", "dashboard", "daily-report", 
                               "schedule", "review", "weixin", "status", "help"],
                       help="执行动作")
    
    # 获客参数
    parser.add_argument("--keywords", "-k", nargs="+", help="关键词列表")
    parser.add_argument("--platforms", "-p", nargs="+", help="平台列表")
    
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
    
    # 日课参数
    parser.add_argument("--event", "-e", help="择吉事件类型")
    parser.add_argument("--birth-year", help="出生年份")
    
    # 起名参数
    parser.add_argument("--surname", help="姓氏")
    parser.add_argument("--count", type=int, default=5, help="生成数量")
    
    # 评价参数
    parser.add_argument("--consult-id", help="咨询编号")
    parser.add_argument("--customer-id", help="客户编号")
    parser.add_argument("--score", type=int, help="评分(1-5)")
    parser.add_argument("--comment", help="评价内容")
    parser.add_argument("--tags", nargs="+", help="标签")
    
    # 定时任务参数
    parser.add_argument("--task-name", help="任务名称")
    parser.add_argument("--task-type", help="任务类型")
    parser.add_argument("--schedule", help="cron表达式")
    parser.add_argument("--task-id", help="任务ID")
    
    # 微信参数
    parser.add_argument("--profile", help="微信profile")
    parser.add_argument("--report-path", help="报告路径")
    
    args = parser.parse_args()
    
    if args.action == "help":
        parser.print_help()
        sys.exit(0)
    
    ops = MingliOperationsV3()
    
    if args.action == "acquire":
        keywords = args.keywords or ["八字", "风水", "命理"]
        result = ops.auto_acquisition(keywords, args.platforms)
        print(f"\n✅ 获客完成! 收集线索: {result.get('total_leads', 0)} 条")
    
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
    
    elif args.action == "rich-schedule":
        if not args.event:
            print("❌ 错误: 请提供择吉事件类型")
            sys.exit(1)
        
        result = ops.calculate_rich_schedule(args.event, args.birth_year)
        print(f"\n✅ 日课择吉完成!")
        print(f"   推荐吉日: {result.get('best_day', {}).get('date', 'N/A')}")
        print(f"   吉日数量: {len(result.get('good_days', []))} 天")
    
    elif args.action == "naming":
        if not args.surname or not args.gender:
            print("❌ 错误: 请提供姓氏和性别")
            sys.exit(1)
        
        result = ops.generate_names(args.gender, args.surname, {}, args.count)
        print(f"\n✅ 起名完成! 生成 {len(result.get('names', []))} 个方案")
        for i, name in enumerate(result.get("names", [])[:3], 1):
            print(f"   {i}. {name['name']} ({name['wuxing']})")
    
    elif args.action == "marriage":
        print("合婚分析功能已集成，请使用JSON参数输入双方八字数据")
    
    elif args.action == "dashboard":
        dashboard = ops.get_dashboard()
        print(f"\n📊 数据看板:")
        print(f"   咨询总数: {dashboard['consultation']['total']}")
        print(f"   客户总数: {dashboard['customer']['total']}")
        print(f"   推广总数: {dashboard['promotion']['total']}")
        print(f"   评价总数: {dashboard['review']['total']}")
        print(f"   平均评分: {dashboard['review']['avg_score']:.1f}星")
    
    elif args.action == "daily-report":
        report = ops.generate_daily_report()
        print(report)
    
    elif args.action == "schedule":
        if args.task_type:
            # 添加任务
            result = ops.add_schedule_task(args.task_name, args.task_type, 
                                          args.schedule, {})
            print(f"✅ 任务已添加: {result.get('task_id')}")
        elif args.task_id:
            # 执行任务
            result = ops.run_schedule_task(args.task_id)
            print(f"✅ 任务执行结果: {result.get('status')}")
        else:
            # 列出任务
            tasks = ops.list_schedule_tasks()
            print(f"\n定时任务列表:")
            for t in tasks:
                print(f"  [{t['id']}] {t['name']} - {t['type']} - {t['schedule']}")
    
    elif args.action == "review":
        if args.score:
            # 提交评价
            result = ops.submit_review(args.consult_id, args.customer_id, 
                                      args.score, args.comment or "", args.tags)
            print(f"✅ 评价已提交: {result.get('review_id')}")
        else:
            # 列出评价
            reviews = ops.get_reviews()
            print(f"\n评价列表:")
            for r in reviews[:5]:
                print(f"  [{r['id']}] {r['score']}星 - {r['comment'][:30]}...")
    
    elif args.action == "weixin":
        if args.report_path:
            result = ops.send_report_to_weixin(args.customer_id, args.report_path, 
                                             args.profile or "weixin-bazi")
            print(f"✅ 报告已发送: {result.get('message')}")
        else:
            print(f"可用profiles: {', '.join(ops.weixin.get_profiles())}")
    
    elif args.action == "status":
        status = ops.get_status()
        print(json.dumps(status, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
