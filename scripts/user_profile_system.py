#!/usr/bin/env python3
"""
用户画像系统
破局有道智慧系统的核心记忆模块
"""

import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any
import hashlib
import base64

# 数据存储路径
DATA_DIR = Path.home() / ".hermes" / "data" / "user_profiles"
DATA_DIR.mkdir(parents=True, exist_ok=True)


class UserProfile:
    """用户档案"""
    
    def __init__(self, user_id: str, name: str = "", birth_date: str = ""):
        self.user_id = user_id
        self.name = name
        self.birth_date = birth_date
        self.profile = {
            "basic_info": {},
            "bazi": {},
            "dayun": [],
            "core_traits": {},
            "preferences": {},
            "decision_pattern": {},
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat()
        }
        self.consultations = []
        self.predictions = []
    
    def load_from_file(self, file_path: str = None):
        """从文件加载档案"""
        if not file_path:
            file_path = str(DATA_DIR / f"{self.user_id}.json")
        
        path = Path(file_path)
        if path.exists():
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self.profile.update(data.get("profile", {}))
                self.consultations = data.get("consultations", [])
                self.predictions = data.get("predictions", [])
                return True
        return False
    
    def save_to_file(self, file_path: str = None):
        """保存档案到文件"""
        if not file_path:
            file_path = str(DATA_DIR / f"{self.user_id}.json")
        
        data = {
            "profile": self.profile,
            "consultations": self.consultations,
            "predictions": self.predictions,
            "last_updated": datetime.now().isoformat()
        }
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        return True
    
    def update_basic_info(self, **kwargs):
        """更新基础信息"""
        self.profile["basic_info"].update(kwargs)
        self.profile["updated_at"] = datetime.now().isoformat()
    
    def set_bazi(self, bazi_data: Dict):
        """设置八字数据"""
        self.profile["bazi"] = bazi_data
        self.profile["updated_at"] = datetime.now().isoformat()
    
    def add_consultation(self, consultation: Dict):
        """添加咨询记录"""
        consultation["consult_id"] = f"C{len(self.consultations)+1:03d}"
        consultation["date"] = datetime.now().isoformat()
        self.consultations.append(consultation)
    
    def add_prediction(self, prediction: Dict):
        """添加预测记录"""
        prediction["prediction_id"] = f"P{len(self.predictions)+1:03d}"
        prediction["date"] = datetime.now().isoformat()
        self.predictions.append(prediction)
    
    def update_feedback(self, prediction_id: str, score: int, feedback: str = ""):
        """更新反馈"""
        for pred in self.predictions:
            if pred.get("prediction_id") == prediction_id:
                pred["feedback_score"] = score
                pred["feedback"] = feedback
                pred["updated_at"] = datetime.now().isoformat()
                return True
        return False
    
    def get_summary(self) -> Dict:
        """获取用户摘要"""
        bazi = self.profile.get("bazi", {})
        return {
            "user_id": self.user_id,
            "name": self.profile.get("basic_info", {}).get("name", "未知"),
            "age": self.profile.get("basic_info", {}).get("age", "未知"),
            "bazi_summary": f"{bazi.get('day_master', '未知')}命",
            "shenwang": bazi.get("shenwang", "未知"),
            "yongshen": bazi.get("yongshen", []),
            "current_dayun": bazi.get("current_dayun", {}),
            "consultation_count": len(self.consultations),
            "prediction_count": len(self.predictions),
            "accuracy_rate": self._calculate_accuracy(),
            "created_at": self.profile.get("created_at"),
            "updated_at": self.profile.get("updated_at")
        }
    
    def _calculate_accuracy(self) -> float:
        """计算预测准确率"""
        if not self.predictions:
            return 0.0
        
        scored = [p for p in self.predictions if "feedback_score" in p]
        if not scored:
            return 0.0
        
        total = sum(p.get("feedback_score", 0) for p in scored)
        return total / (len(scored) * 5)  # 满分5分
    
    def get_recommendations(self) -> List[Dict]:
        """生成个性化推荐"""
        recommendations = []
        bazi = self.profile.get("bazi", {})
        preferences = self.profile.get("preferences", {})
        basic_info = self.profile.get("basic_info", {})
        
        # 基于命理的推荐
        yongshen = bazi.get("yongshen", [])
        if yongshen:
            recommendations.append({
                "type": "命理建议",
                "content": f"您的用神是{', '.join(yongshen)}，建议在相关领域发力",
                "priority": "P0"
            })
        
        # 基于行业的推荐
        industry = basic_info.get("industry", "")
        if industry == "餐饮":
            recommendations.append({
                "type": "行业建议",
                "content": "餐饮行业注意风水布局，重点关注厨房和收银台位置",
                "priority": "P1"
            })
        elif industry == "教育":
            recommendations.append({
                "type": "行业建议",
                "content": "教育行业注重文昌位布局，提升学业运势",
                "priority": "P1"
            })
        
        # 基于偏好的推荐
        focus_areas = preferences.get("focus_areas", [])
        if "事业" in focus_areas:
            recommendations.append({
                "type": "内容推荐",
                "content": "为您推荐事业发展相关文章",
                "priority": "P2"
            })
        
        return sorted(recommendations, key=lambda x: {"P0": 0, "P1": 1, "P2": 2}[x["priority"]])


class SessionMemory:
    """会话记忆"""
    
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.messages = []
        self.context = {}
    
    def add_message(self, role: str, content: str):
        """添加消息"""
        self.messages.append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat()
        })
    
    def set_user_profile(self, user_profile: UserProfile):
        """设置用户档案"""
        self.context["user_profile"] = user_profile
    
    def set_current_topic(self, topic: str):
        """设置当前话题"""
        self.context["current_topic"] = topic
    
    def get_context(self) -> Dict:
        """获取上下文"""
        return {
            "session_id": self.session_id,
            "recent_messages": self.messages[-5:],  # 最近5条
            "user_profile": self.context.get("user_profile"),
            "current_topic": self.context.get("current_topic")
        }
    
    def clear(self):
        """清空会话"""
        self.messages = []
        self.context = {}


class UserMemoryManager:
    """用户记忆管理器"""
    
    def __init__(self):
        self.users = {}
        self.sessions = {}
    
    def get_or_create_user(self, user_id: str, name: str = "", birth_date: str = "") -> UserProfile:
        """获取或创建用户"""
        if user_id not in self.users:
            user = UserProfile(user_id, name, birth_date)
            user.load_from_file()
            self.users[user_id] = user
        return self.users[user_id]
    
    def get_or_create_session(self, session_id: str, user_id: str = "") -> SessionMemory:
        """获取或创建会话"""
        if session_id not in self.sessions:
            session = SessionMemory(session_id)
            if user_id and user_id in self.users:
                session.set_user_profile(self.users[user_id])
            self.sessions[session_id] = session
        return self.sessions[session_id]
    
    def save_all(self):
        """保存所有用户"""
        for user_id, user in self.users.items():
            user.save_to_file()
    
    def list_users(self) -> List[Dict]:
        """列出所有用户"""
        users = []
        for user_id, user in self.users.items():
            users.append(user.get_summary())
        return users


def main():
    """命令行入口"""
    import argparse
    
    parser = argparse.ArgumentParser(description="用户画像系统")
    parser.add_argument("command", choices=["create", "view", "update", "recommend", "summary"])
    parser.add_argument("--user-id", "-u", required=True, help="用户ID")
    parser.add_argument("--name", "-n", help="姓名")
    parser.add_argument("--birth-date", "-b", help="出生日期")
    parser.add_argument("--field", "-f", help="更新字段")
    parser.add_argument("--value", "-v", help="更新值")
    parser.add_argument("--output", "-o", help="输出文件")
    parser.add_argument("--json", action="store_true", help="JSON格式输出")
    
    args = parser.parse_args()
    
    manager = UserMemoryManager()
    user = manager.get_or_create_user(args.user_id, args.name, args.birth_date)
    
    if args.command == "create":
        if args.name:
            user.update_basic_info(name=args.name)
        if args.birth_date:
            user.update_basic_info(birth_date=args.birth_date)
        user.save_to_file()
        print(f"✓ 用户档案已创建: {args.user_id}")
    
    elif args.command == "view":
        data = user.get_summary()
        if args.json:
            print(json.dumps(data, ensure_ascii=False, indent=2))
        else:
            print(f"\n# 【用户档案】")
            print(f"{'='*50}")
            print(f"用户ID: {data['user_id']}")
            print(f"姓名: {data['name']}")
            print(f"年龄: {data['age']}")
            print(f"八字: {data['bazi_summary']}")
            print(f"身旺: {data['shenwang']}")
            print(f"用神: {', '.join(data['yongshen']) if data['yongshen'] else '未分析'}")
            print(f"咨询次数: {data['consultation_count']}")
            print(f"预测次数: {data['prediction_count']}")
            print(f"准确率: {data['accuracy_rate']:.0%}")
            print(f"创建时间: {data['created_at'][:10]}")
            print(f"更新时间: {data['updated_at'][:10]}")
            print()
    
    elif args.command == "update":
        if args.field and args.value:
            user.update_basic_info(**{args.field: args.value})
            user.save_to_file()
            print(f"✓ 已更新: {args.field} = {args.value}")
        else:
            print("❌ 请提供字段名 (--field) 和值 (--value)")
    
    elif args.command == "recommend":
        recommendations = user.get_recommendations()
        if args.json:
            print(json.dumps(recommendations, ensure_ascii=False, indent=2))
        else:
            print(f"\n# 【个性化推荐】")
            print(f"{'='*50}")
            for rec in recommendations:
                priority = rec['priority']
                print(f"[{priority}] {rec['type']}: {rec['content']}")
            print()
    
    elif args.command == "summary":
        summary = user.get_summary()
        if args.json:
            print(json.dumps(summary, ensure_ascii=False, indent=2))
        else:
            print(f"\n# 【用户摘要】")
            print(f"{'='*50}")
            print(f"日主: {summary['bazi_summary']}")
            print(f"身旺: {summary['shenwang']}")
            print(f"用神: {', '.join(summary['yongshen']) if summary['yongshen'] else '未分析'}")
            print(f"咨询次数: {summary['consultation_count']}")
            print(f"准确率: {summary['accuracy_rate']:.0%}")
            print()


if __name__ == "__main__":
    main()
