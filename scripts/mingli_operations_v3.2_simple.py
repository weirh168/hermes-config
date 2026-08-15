#!/usr/bin/env python3
"""
命风获客系统 v3.2 - 简化版命令行接口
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

# 导入模块
sys.path.insert(0, str(Path("C:/Users/P15/AppData/Local/hermes") / "scripts"))

try:
    from weixin_operations import WeixinOperations
    WEIXIN_AVAILABLE = True
except:
    WEIXIN_AVAILABLE = False

try:
    from personalized_promotion import PersonalizedPromotionSystem
    PROMO_AVAILABLE = True
except:
    PROMO_AVAILABLE = False

BASE_DIR = Path("C:/Users/P15/AppData/Local/hermes")
CONSULT_DIR = BASE_DIR / "consultations"
CUSTOMER_DIR = BASE_DIR / "customers"
WEIXIN_DIR = BASE_DIR / "weixin"
INTEREST_DIR = BASE_DIR / "research" / "interests"
REPORT_DIR = BASE_DIR / "research" / "reports" / "consultation"
PROMOTION_DIR = BASE_DIR / "research" / "promotion"
REVIEW_DIR = BASE_DIR / "research" / "reviews"
SCHEDULE_DIR = BASE_DIR / "research" / "schedule"

class MingliOperationsV32:
    def __init__(self):
        self.weixin = WeixinOperations() if WEIXIN_AVAILABLE else None
        self.promotion = PersonalizedPromotionSystem() if PROMO_AVAILABLE else None
        self.stats = {
            "consultations": len(list(CONSULT_DIR.glob("consult_*.json"))),
            "customers": len(list(CUSTOMER_DIR.glob("customer_*.json"))),
            "weixin_contacts": len(list(WEIXIN_DIR.glob("contacts/contact_*.json"))) if WEIXIN_DIR.exists() else 0,
            "interest_analyzed": len(list(INTEREST_DIR.glob("interest_*.json"))) if INTEREST_DIR.exists() else 0,
            "reports": len(list(REPORT_DIR.glob("*.md")))
        }
    
    def get_status(self):
        return {"system": "mingli_v3.2", "stats": self.stats}
    
    def dashboard(self):
        return self.get_status()
    
    def wx_add(self, name, phone="", source="manual", tags=None):
        if self.weixin:
            return self.weixin.add_contact(name, phone, source, tags or [], "")
        return {"status": "error", "message": "微信模块未启用"}
    
    def wx_list(self, tag=None):
        if self.weixin:
            return self.weixin.list_contacts(tag=tag)
        return []
    
    def wx_send(self, contact_ids, type, customized=False):
        if self.weixin:
            return self.weixin.send_promotion(contact_ids, type, customized)
        return {"status": "error"}
    
    def wx_smart(self, type, tag_filter=None):
        if self.weixin:
            return self.weixin.smart_promotion(type, tag_filter)
        return {"status": "error"}
    
    def wx_qr(self, name="命风获客"):
        if self.weixin:
            return self.weixin.generate_qrcode(name)
        return {"status": "error"}
    
    def promo_analyze(self, customer_id):
        if self.promotion:
            return self.promotion.analyze_customer(customer_id)
        return {"status": "error", "message": "个性化推广模块未启用"}
    
    def promo_content(self, customer_id):
        if self.promotion:
            return self.promotion.generate_personalized_content(customer_id)
        return {"status": "error", "message": "个性化推广模块未启用"}
    
    def promo_smart(self, interest=None, min_confidence=0.3):
        if self.promotion:
            return self.promotion.smart_promotion(interest, min_confidence)
        return {"status": "error", "message": "个性化推广模块未启用"}
    
    def promo_batch(self):
        if self.promotion:
            return self.promotion.batch_analyze()
        return {"status": "error", "message": "个性化推广模块未启用"}
    
    def promo_stats(self):
        if self.promotion:
            return self.promotion.get_statistics()
        return {"total_analyzed": 0, "by_interest": {}, "avg_confidence": 0}
    
    def consult(self, name, type, question, birth_date=None, birth_time=None, gender=None, location=None, address=None, direction=None):
        consultation_id = f"CONS_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        consultation = {
            "consultation_id": consultation_id,
            "customer_name": name,
            "consult_type": type,
            "question": question,
            "birth_info": {},
            "address_info": {},
            "status": "completed",
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        if birth_date: consultation["birth_info"]["date"] = birth_date
        if birth_time: consultation["birth_info"]["time"] = birth_time
        if gender: consultation["birth_info"]["gender"] = gender
        if location: consultation["birth_info"]["location"] = location
        if address: consultation["address_info"]["address"] = address
        if direction: consultation["address_info"]["facing_direction"] = direction
        
        filepath = CONSULT_DIR / f"consult_{consultation_id}.json"
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(consultation, f, ensure_ascii=False, indent=2)
        
        return consultation

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="命风获客系统 v3.2")
    parser.add_argument("command", choices=["status", "dashboard", "wx", "promo", "consult", "help"], help="主命令")
    
    # wx子命令
    wx_parser = parser.add_parser("wx", help="微信操作")
    wx_parser.add_argument("action", choices=["add", "list", "send", "smart", "qr"], help="操作类型")
    wx_parser.add_argument("--name", "-n", help="姓名")
    wx_parser.add_argument("--phone", "-p", help="电话")
    wx_parser.add_argument("--source", "-s", default="manual", help="来源")
    wx_parser.add_argument("--tags", "-t", nargs="+", help="标签")
    wx_parser.add_argument("--tag", help="标签筛选")
    wx_parser.add_argument("--contacts", "-c", nargs="+", help="联系人ID")
    wx_parser.add_argument("--type", "-y", help="服务类型")
    wx_parser.add_argument("--customized", action="store_true", help="个性化")
    
    # promo子命令
    promo_parser = parser.add_parser("promo", help="个性化推广")
    promo_parser.add_argument("action", choices=["analyze", "content", "smart", "batch", "stats"], help="操作类型")
    promo_parser.add_argument("--customer-id", "-c", help="客户ID")
    promo_parser.add_argument("--interest", "-i", help="兴趣筛选")
    promo_parser.add_argument("--min-confidence", type=float, default=0.3, help="最低置信度")
    
    # consult参数
    parser.add_argument("--cname", help="客户姓名")
    parser.add_argument("--ctype", help="咨询类型")
    parser.add_argument("--cquestion", help="咨询问题")
    parser.add_argument("--birth-date", help="出生日期")
    parser.add_argument("--birth-time", help="出生时间")
    parser.add_argument("--gender", help="性别")
    parser.add_argument("--location", help="出生地点")
    
    args = parser.parse_args()
    
    ops = MingliOperationsV32()
    
    if args.command == "help" or (args.command == "wx" and not hasattr(args, 'action')) or (args.command == "promo" and not hasattr(args, 'action')):
        parser.print_help()
        return
    
    if args.command == "status":
        print(json.dumps(ops.get_status(), ensure_ascii=False, indent=2))
    
    elif args.command == "dashboard":
        print(f"\n📊 命风获客系统 v3.2 数据看板\n")
        print(f"   咨询总数: {ops.stats['consultations']}")
        print(f"   微信好友: {ops.stats['weixin_contacts']}")
        print(f"   已分析客户: {ops.stats['interest_analyzed']}")
        print(f"   报告数量: {ops.stats['reports']}")
    
    elif args.command == "wx":
        if args.action == "add":
            result = ops.wx_add(args.name, args.phone, args.source, args.tags)
            print(f"\n✅ 好友已添加: {result.get('contact_id')}")
        
        elif args.action == "list":
            contacts = ops.wx_list(args.tag)
            print(f"\n📱 微信好友 (共 {len(contacts)} 人):\n")
            for c in contacts[:10]:
                print(f"  {c['contact_id']}: {c['name']} [{','.join(c.get('tags',[]))}]")
        
        elif args.action == "send":
            result = ops.wx_send(args.contacts, args.type, args.customized)
            print(f"\n✅ 推广发送: 成功{result.get('success', 0)}人")
        
        elif args.action == "smart":
            result = ops.wx_smart(args.type)
            print(f"\n✅ 智能推广: 目标{result.get('total', 0)}人")
        
        elif args.action == "qr":
            result = ops.wx_qr()
            print(f"\n✅ 二维码已生成")
    
    elif args.command == "promo":
        if args.action == "analyze":
            result = ops.promo_analyze(args.customer_id)
            if result.get("status") == "success":
                ir = result.get("interest_result", {})
                print(f"\n🎯 兴趣分析结果:")
                print(f"   客户ID: {result.get('customer_id')}")
                print(f"   主要兴趣: {ir.get('primary_interest')}")
                print(f"   置信度: {ir.get('confidence'):.2f}")
        
        elif args.action == "content":
            result = ops.promo_content(args.customer_id)
            if result.get("status") == "success":
                print(f"\n📱 个性化推广内容:")
                print(f"   客户ID: {result['customer_id']}")
                print(f"   主要兴趣: {result['primary_interest']}")
                print(f"   预期转化率: {result['expected_conversion']:.1%}")
                print(f"\n📝 推广内容:")
                print("-" * 50)
                print(result['promotion_content'])
                print("-" * 50)
        
        elif args.action == "smart":
            result = ops.promo_smart(args.interest, args.min_confidence)
            print(f"\n🎯 智能筛选: 目标{result.get('target_count', 0)}人")
        
        elif args.action == "batch":
            result = ops.promo_batch()
            print(f"\n📊 批量分析: {result.get('total', 0)}人")
        
        elif args.action == "stats":
            stats = ops.promo_stats()
            print(f"\n📊 个性化推广统计:")
            print(f"   已分析: {stats.get('total_analyzed', 0)}人")
            print(f"   平均置信度: {stats.get('avg_confidence', 0):.2f}")
    
    elif args.command == "consult":
        if args.cname and args.ctype and args.cquestion:
            result = ops.consult(args.cname, args.ctype, args.cquestion, args.birth_date, args.birth_time, args.gender, args.location)
            print(f"\n✅ 咨询已记录: {result.get('consultation_id')}")
        else:
            print("❌ 请提供 --cname, --ctype, --cquestion 参数")

if __name__ == "__main__":
    main()
