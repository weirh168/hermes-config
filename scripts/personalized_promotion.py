#!/usr/bin/env python3
"""
个性化推广系统 - 基于客户兴趣的精准营销
"""

import json
import random
import os
import sys
import subprocess
import tempfile
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

# 配置
BASE_DIR = Path("C:/Users/P15/AppData/Local/hermes")
CUSTOMER_DIR = BASE_DIR / "customers"
WEIXIN_DIR = BASE_DIR / "weixin"
INTEREST_DIR = BASE_DIR / "research" / "interests"

class InterestAnalyzer:
    """兴趣分析引擎"""
    
    def __init__(self):
        self.interest_keywords = {
            "八字运势": ["事业", "财运", "感情", "婚姻", "健康", "运势", "流年", "大运", "命格", "五行"],
            "风水布局": ["办公室", "家居", "布局", "方位", "财运", "文昌", "风水", "环境", "宅运", "罗盘"],
            "起名服务": ["宝宝", "起名", "取名", "姓名", "五行", "寓意", "名字", "新生儿"],
            "合婚分析": ["婚姻", "感情", "恋爱", "结婚", "配对", "合婚", "对象", "另一半"],
            "日课择吉": ["开业", "搬家", "嫁娶", "出行", "吉日", "黄历", "择日", "时辰"],
            "事业财运": ["工作", "升职", "创业", "投资", "赚钱", "财运", "事业", "职场"],
            "健康运势": ["健康", "疾病", "养生", "调理", "身体", "疾病"],
            "子女教育": ["孩子", "教育", "学业", "升学", "读书", "考试"]
        }
        
        self.promotion_templates = {
            "八字运势": [
                "🔮【事业运势分析】您的2024年事业运如何？\n\n专业八字解读，把握人生机遇\n✨ 事业方向分析\n✨ 财运走势预测\n✨ 机遇时机把握\n\n私信我，免费解读您的事业运势 →",
                "📊【八字命理】事业财运婚姻健康\n\n十年大运分析，精准预测\n✅ 流年运势解读\n✅ 关键时机把握\n✅ 趋吉避凶建议\n\n立即咨询，了解您的命运轨迹 →"
            ],
            "风水布局": [
                "🏠【办公室风水】提升事业运势\n\n专业风水布局，改善工作环境\n✅ 财位布局分析\n✅ 办公桌摆放建议\n✅ 化煞趋吉方案\n\n免费咨询，私信我 →",
                "🌟【家居风水】好风水带来好运气\n\n环境风水影响命运\n🔸 客厅财位布局\n🔸 卧室安床建议\n🔸 厨房卫生间调理\n\n专业风水师在线解答 →"
            ],
            "起名服务": [
                "👶【专业起名】给宝宝好名字\n\n结合八字五行，起名大吉\n✅ 五行平衡分析\n✅ 寓意美好名字\n✅ 音韵优美好听\n\n免费起名咨询 →",
                "✨【姓名学】好名好运\n\n专业姓名学分析\n🔸 八字喜用神分析\n🔸 寓意内涵解析\n🔸 五行互补建议\n\n给宝宝一个吉祥好名 →"
            ],
            "合婚分析": [
                "💑【合婚分析】婚姻是否匹配\n\n八字合婚，了解婚姻运势\n✅ 性格匹配度分析\n✅ 婚姻运势预测\n✅ 化解建议\n\n免费合婚咨询 →",
                "🎊【八字合婚】婚姻吉凶预测\n\n专业合婚分析\n🔸 双方八字匹配\n🔸 婚姻运势预测\n🔸 化解相处之道\n\n了解你们的婚姻前景 →"
            ],
            "日课择吉": [
                "📅【择吉日】选择好日子\n\n专业择日服务，趋吉避凶\n✅ 开业吉日选择\n✅ 嫁娶吉日选择\n✅ 搬家入宅择吉\n\n免费择吉咨询 →",
                "🌞【黄历择吉】选对日子好运来\n\n专业择日师在线\n🔸 传统择日方法\n🔸 结合八字命理\n🔸 避开凶煞日子\n\n选择您的吉日 →"
            ],
            "事业财运": [
                "💼【事业财运】如何提升职场运势？\n\n专业命理分析，把握机遇\n🔸 事业方向分析\n🔸 财运提升建议\n🔸 职场人际关系\n\n私信我，免费分析 →",
                "📈【财运分析】您的财运何时到来？\n\n专业八字解读，把握财富机遇\n✅ 正财偏财分析\n✅ 投资理财建议\n✅ 最佳时机把握\n\n立即咨询 →"
            ],
            "健康运势": [
                "🏥【健康运势】如何提升身体素质？\n\n中医养生结合命理分析\n🔸 体质分析\n🔸 养生建议\n🔸 疾病预防\n\n免费咨询 →",
                "💪【健康命理】您的健康运势如何？\n\n专业健康分析，趋吉避凶\n✅ 体质特点分析\n✅ 养生调理建议\n✅ 最佳治疗时机\n\n私信了解更多 →"
            ],
            "子女教育": [
                "👶【子女教育】如何培养孩子好运势？\n\n结合命理，科学教育\n🔸 性格特点分析\n🔸 学业发展方向\n🔸 起名建议\n\n免费咨询 →",
                "📚【学业运势】孩子学习是否顺利？\n\n专业命理分析，助力学业\n✅ 学习天赋分析\n✅ 发展方向建议\n✅ 考试运势预测\n\n私信我了解更多 →"
            ],
            "通用": [
                "🔮【命理咨询】您的运势如何？\n\n专业八字命理，精准预测\n✅ 事业财运分析\n✅ 婚姻感情预测\n✅ 健康运势解读\n\n限时免费初诊，私信了解更多 →"
            ]
        }
    
    def analyze_interests(self, customer_data: Dict) -> Dict:
        """分析客户兴趣"""
        interest_scores = {}
        
        # 1. 从咨询记录分析
        consultations = customer_data.get("consultations", [])
        for consult in consultations:
            question = consult.get("question", "")
            for category, keywords in self.interest_keywords.items():
                for kw in keywords:
                    if kw in question:
                        interest_scores[category] = interest_scores.get(category, 0) + 10
        
        # 2. 从聊天内容分析
        chat_contents = customer_data.get("chat_contents", [])
        for content in chat_contents:
            text = content.get("text", "")
            for category, keywords in self.interest_keywords.items():
                for kw in keywords:
                    if kw in text:
                        interest_scores[category] = interest_scores.get(category, 0) + 5
        
        # 3. 从互动行为分析
        interactions = customer_data.get("interactions", [])
        for inter in interactions:
            if inter.get("type") == "reply":
                for category, keywords in self.interest_keywords.items():
                    for kw in keywords:
                        if kw in inter.get("content", ""):
                            interest_scores[category] = interest_scores.get(category, 0) + 3
        
        # 4. 从客户属性推断
        profile = customer_data.get("profile", {})
        age = profile.get("age", 0)
        occupation = profile.get("occupation", "")
        
        if age and age < 35:
            interest_scores["起名服务"] = interest_scores.get("起名服务", 0) + 15
        if age and age > 30:
            interest_scores["合婚分析"] = interest_scores.get("合婚分析", 0) + 10
        if occupation and "创业" in occupation:
            interest_scores["日课择吉"] = interest_scores.get("日课择吉", 0) + 10
        if occupation and ("销售" in occupation or "金融" in occupation or "投资" in occupation):
            interest_scores["事业财运"] = interest_scores.get("事业财运", 0) + 10
        
        # 5. 从历史咨询类型推断
        consult_types = customer_data.get("consult_types", [])
        for ct in consult_types:
            if "八字" in ct:
                interest_scores["八字运势"] = interest_scores.get("八字运势", 0) + 20
            elif "风水" in ct:
                interest_scores["风水布局"] = interest_scores.get("风水布局", 0) + 20
            elif "起名" in ct:
                interest_scores["起名服务"] = interest_scores.get("起名服务", 0) + 20
            elif "合婚" in ct:
                interest_scores["合婚分析"] = interest_scores.get("合婚分析", 0) + 20
            elif "日课" in ct:
                interest_scores["日课择吉"] = interest_scores.get("日课择吉", 0) + 20
        
        # 排序取TOP
        sorted_interests = sorted(interest_scores.items(), key=lambda x: x[1], reverse=True)
        
        # 计算置信度
        total_score = sum([s for _, s in sorted_interests])
        if total_score == 0:
            confidence = 0.2
            primary_interest = "通用"
        else:
            confidence = min(sorted_interests[0][1] / total_score * 1.5, 1.0)
            primary_interest = sorted_interests[0][0] if sorted_interests else "通用"
        
        return {
            "primary_interest": primary_interest,
            "interest_scores": dict(sorted_interests[:5]),
            "confidence": confidence,
            "top_interests": [i[0] for i in sorted_interests[:3]]
        }
    
    def get_promotion_template(self, interest: str) -> str:
        """获取推广模板"""
        templates = self.promotion_templates.get(interest, self.promotion_templates["通用"])
        return random.choice(templates)


class PersonalizedPromotionSystem:
    """个性化推广系统"""
    
    def __init__(self):
        self.analyzer = InterestAnalyzer()
        self.customer_dir = CUSTOMER_DIR
        self.weixin_dir = WEIXIN_DIR
        self.interest_dir = INTEREST_DIR
        self.interest_dir.mkdir(parents=True, exist_ok=True)
    
    def analyze_customer(self, customer_id: str) -> Dict:
        """分析单个客户"""
        # 读取客户数据
        customer_file = self.customer_dir / f"customer_{customer_id}.json"
        if not customer_file.exists():
            return {"status": "error", "message": "客户不存在"}
        
        with open(customer_file, "r", encoding="utf-8") as f:
            customer_data = json.load(f)
        
        # 分析兴趣
        interest_result = self.analyzer.analyze_interests(customer_data)
        
        # 保存分析结果
        result_file = self.interest_dir / f"interest_{customer_id}.json"
        analysis_data = {
            "customer_id": customer_id,
            "analysis_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "interest_result": interest_result
        }
        with open(result_file, "w", encoding="utf-8") as f:
            json.dump(analysis_data, f, ensure_ascii=False, indent=2)
        
        return {
            "status": "success",
            "customer_id": customer_id,
            "interest_result": interest_result
        }
    
    def generate_personalized_content(self, customer_id: str) -> Dict:
        """生成个性化推广内容"""
        # 读取分析结果
        interest_file = self.interest_dir / f"interest_{customer_id}.json"
        if not interest_file.exists():
            # 先分析
            self.analyze_customer(customer_id)
        
        with open(interest_file, "r", encoding="utf-8") as f:
            analysis_data = json.load(f)
        
        interest_result = analysis_data.get("interest_result", {})
        primary_interest = interest_result.get("primary_interest", "通用")
        confidence = interest_result.get("confidence", 0.5)
        
        # 获取推广内容
        content = self.analyzer.get_promotion_template(primary_interest)
        
        # 个性化定制
        customer_file = self.customer_dir / f"customer_{customer_id}.json"
        if customer_file.exists():
            with open(customer_file, "r", encoding="utf-8") as f:
                customer_data = json.load(f)
                name = customer_data.get("name", "")
                if name:
                    content = content.replace("→", f"，{name}您好！私信我了解更多 →")
        
        # 计算最佳发送时间
        send_time = self._calculate_best_send_time(customer_id)
        
        # 预测转化率
        expected_conversion = self._predict_conversion(primary_interest, confidence)
        
        return {
            "customer_id": customer_id,
            "primary_interest": primary_interest,
            "confidence": confidence,
            "promotion_content": content,
            "best_send_time": send_time,
            "expected_conversion": expected_conversion,
            "top_interests": interest_result.get("top_interests", [])
        }
    
    def batch_analyze(self, customer_ids: List[str] = None) -> Dict:
        """批量分析客户"""
        if not customer_ids:
            # 获取所有客户
            customer_files = list(self.customer_dir.glob("customer_*.json"))
            customer_ids = [f.stem.replace("customer_", "") for f in customer_files]
        
        results = []
        for cid in customer_ids:
            result = self.analyze_customer(cid)
            results.append(result)
        
        return {
            "status": "success",
            "total": len(results),
            "results": results
        }
    
    def batch_generate_content(self, customer_ids: List[str] = None) -> List[Dict]:
        """批量生成个性化内容"""
        if not customer_ids:
            customer_files = list(self.customer_dir.glob("customer_*.json"))
            customer_ids = [f.stem.replace("customer_", "") for f in customer_files]
        
        contents = []
        for cid in customer_ids:
            try:
                content = self.generate_personalized_content(cid)
                contents.append(content)
            except Exception as e:
                contents.append({
                    "customer_id": cid,
                    "status": "error",
                    "message": str(e)
                })
        
        return contents
    
    def smart_promotion(self, interest_filter: str = None, min_confidence: float = 0.3) -> Dict:
        """智能推广 - 根据兴趣筛选"""
        # 获取所有分析结果
        interest_files = list(self.interest_dir.glob("interest_*.json"))
        
        target_customers = []
        for f in interest_files:
            with open(f, "r", encoding="utf-8") as fp:
                data = json.load(fp)
                interest_result = data.get("interest_result", {})
                
                # 筛选
                primary = interest_result.get("primary_interest", "")
                confidence = interest_result.get("confidence", 0)
                
                if interest_filter:
                    if interest_filter not in primary and interest_filter not in interest_result.get("top_interests", []):
                        continue
                if confidence < min_confidence:
                    continue
                
                target_customers.append({
                    "customer_id": data.get("customer_id"),
                    "primary_interest": primary,
                    "confidence": confidence
                })
        
        # 生成推广内容
        promotion_contents = []
        for customer in target_customers:
            content = self.generate_personalized_content(customer["customer_id"])
            promotion_contents.append(content)
        
        return {
            "status": "success",
            "target_count": len(promotion_contents),
            "customers": promotion_contents
        }
    
    def _calculate_best_send_time(self, customer_id: str) -> str:
        """计算最佳发送时间"""
        customer_file = self.customer_dir / f"customer_{customer_id}.json"
        if customer_file.exists():
            with open(customer_file, "r", encoding="utf-8") as f:
                customer_data = json.load(f)
                profile = customer_data.get("profile", {})
                age = profile.get("age", 30)
                occupation = profile.get("occupation", "")
        else:
            age = 30
            occupation = ""
        
        if age < 25:
            return "20:00-22:00"
        elif age < 40:
            return "12:00-13:00, 20:00-21:00"
        else:
            return "09:00-10:00, 19:00-20:00"
        
        if occupation and ("创业" in occupation or "自由职业" in occupation):
            return "10:00-11:00, 15:00-16:00"
        
        return "20:00-21:00"
    
    def _predict_conversion(self, interest: str, confidence: float) -> float:
        """预测转化率"""
        base_rate = {
            "八字运势": 0.15,
            "风水布局": 0.12,
            "起名服务": 0.18,
            "合婚分析": 0.14,
            "日课择吉": 0.10,
            "事业财运": 0.16,
            "健康运势": 0.11,
            "子女教育": 0.13,
            "通用": 0.08
        }.get(interest, 0.12)
        
        return min(base_rate * (0.5 + confidence), 0.5)
    
    def get_statistics(self) -> Dict:
        """获取分析统计"""
        interest_files = list(self.interest_dir.glob("interest_*.json"))
        
        stats = {
            "total_analyzed": len(interest_files),
            "by_interest": {},
            "avg_confidence": 0,
            "high_confidence_count": 0
        }
        
        total_confidence = 0
        for f in interest_files:
            with open(f, "r", encoding="utf-8") as fp:
                data = json.load(fp)
                interest_result = data.get("interest_result", {})
                primary = interest_result.get("primary_interest", "通用")
                confidence = interest_result.get("confidence", 0)
                
                stats["by_interest"][primary] = stats["by_interest"].get(primary, 0) + 1
                total_confidence += confidence
                if confidence > 0.7:
                    stats["high_confidence_count"] += 1
        
        if len(interest_files) > 0:
            stats["avg_confidence"] = total_confidence / len(interest_files)
        
        return stats


def main():
    """命令行接口"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="个性化推广系统",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument("action",
                       choices=["analyze", "content", "batch", "smart", "stats", "help"],
                       help="执行动作")
    parser.add_argument("--customer-id", "-c", help="客户ID")
    parser.add_argument("--interest-filter", "-i", help="兴趣筛选")
    parser.add_argument("--min-confidence", type=float, default=0.3, help="最低置信度")
    
    args = parser.parse_args()
    
    if args.action == "help":
        parser.print_help()
        sys.exit(0)
    
    system = PersonalizedPromotionSystem()
    
    if args.action == "analyze":
        if not args.customer_id:
            print("❌ 错误: 请提供客户ID")
            sys.exit(1)
        
        result = system.analyze_customer(args.customer_id)
        if result["status"] == "success":
            interest_result = result["interest_result"]
            print(f"\n🎯 客户兴趣分析结果:")
            print(f"   主要兴趣: {interest_result.get('primary_interest')}")
            print(f"   置信度: {interest_result.get('confidence'):.2f}")
            print(f"   TOP兴趣: {', '.join(interest_result.get('top_interests', []))}")
            print(f"\n   兴趣分布:")
            for interest, score in list(interest_result.get('interest_scores', {}).items())[:5]:
                print(f"     - {interest}: {score}分")
    
    elif args.action == "content":
        if not args.customer_id:
            print("❌ 错误: 请提供客户ID")
            sys.exit(1)
        
        result = system.generate_personalized_content(args.customer_id)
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
    
    elif args.action == "batch":
        result = system.batch_analyze()
        print(f"\n📊 批量分析完成:")
        print(f"   分析客户数: {result['total']}")
        for r in result['results'][:5]:
            if r['status'] == 'success':
                ir = r['interest_result']
                print(f"   - {r['customer_id']}: {ir.get('primary_interest')} (置信度: {ir.get('confidence'):.2f})")
    
    elif args.action == "smart":
        result = system.smart_promotion(args.interest_filter, args.min_confidence)
        print(f"\n🎯 智能推广筛选完成:")
        print(f"   目标客户数: {result['target_count']}")
        for customer in result['customers'][:5]:
            print(f"\n   【{customer['customer_id']}】")
            print(f"   主要兴趣: {customer['primary_interest']}")
            print(f"   预期转化率: {customer['expected_conversion']:.1%}")
    
    elif args.action == "stats":
        stats = system.get_statistics()
        print(f"\n📊 个性化分析统计:")
        print(f"   已分析客户: {stats['total_analyzed']}")
        print(f"   平均置信度: {stats['avg_confidence']:.2f}")
        print(f"   高置信度客户: {stats['high_confidence_count']}")
        print(f"\n   兴趣分布:")
        for interest, count in sorted(stats['by_interest'].items(), key=lambda x: x[1], reverse=True):
            print(f"     - {interest}: {count}人")


if __name__ == "__main__":
    main()
