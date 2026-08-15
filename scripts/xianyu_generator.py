#!/usr/bin/env python3
"""
闲鱼八字引流 - 文案自动生成器
自动生成：账号包装、商品标题、描述文案
"""

import json
import random
from datetime import datetime
from typing import List, Dict

# ============== 账号包装模板 ==============

ACCOUNT_TEMPLATES = {
    # 昵称模板
    "nicknames": [
        "文化解读师-XX",
        "传统智慧-XX",
        "人生规划师-XX",
        "心理成长顾问-XX",
        "姓名学研究者-XX",
        "国学文化-XX老师",
        "传统文化分享者",
        "个人成长教练-XX",
    ],
    
    # 简介模板
    "bios": [
        "专注个人成长与传统文化解读 | 帮助1000+人找到人生方向 | 理性看待，仅供参考",
        "传统文化研究者 | 职业规划顾问 | 用古典智慧解读现代人生 | 欢迎交流",
        "国学文化分享者 | 姓名学/环境心理学 | 助力人生决策 | 理性咨询",
        "个人成长教练 | 传统文化爱好者 | 用智慧照亮前行之路 | 私信预约",
        "专注人生方向解读 | 传统文化视角 | 已帮助1000+朋友厘清思路 | 预约咨询",
    ],
    
    # 标签
    "tags": ["国学", "传统文化", "个人成长", "职业规划", "姓名学", "心理咨询"]
}

# ============== 标题生成器 ==============

TITLE_TEMPLATES = [
    # 痛点型
    "职场迷茫？{service}帮你理清方向 | 传统文化视角解读",
    "人生十字路口？{service}助你找到答案 | 理性咨询",
    "感情困惑？{service}帮你分析 | 传统文化智慧",
    "事业发展受阻？{service}给你建议 | 已帮助1000+人",
    "想知道自己适合什么？{service}帮你解读",
    
    # 好奇型
    "你的性格藏着什么秘密？{service}告诉你",
    "名字真的影响命运吗？{service}专业解读",
    "为什么有些人天生顺利？{service}揭秘",
    "你的出生时间藏着什么密码？{service}",
    
    # 价值型
    "{service} | 传统文化智慧 | 一对一答疑",
    "{service} | 已服务1000+客户 | 理性咨询",
    "{service} | 专业团队 | 24小时出报告",
    
    # 场景型
    "求职面试前？{service}帮你提升自信",
    "创业前必看！{service}给你建议",
    "结婚前了解下？{service}分析相处之道",
    "备孕起名？{service}助力好名字",
]

# ============== 描述模板 ==============

DESCRIPTION_TEMPLATES = {
    "basic": """📌 【服务介绍】
{intro}

📌 【服务流程】
1️⃣ 下单后提供出生信息（年/月/日/时）
2️⃣ 24小时内出具详细分析报告
3️⃣ 一对一在线沟通答疑
4️⃣ 不满意可免费重做

📌 【服务内容】
✅ {service1}
✅ {service2}
✅ {service3}

📌 【适合人群】
• 职场迷茫期，想明确方向
• 感情困惑，想理清思路
• 事业转型，需要建议
• 想了解自己的性格优势

📌 【郑重说明】
本服务基于传统文化解读，仅供人生参考，不作为人生决策的唯一依据。请理性看待，相信自己的选择。

💬 有问题欢迎私信，看到必回！""",

    "professional": """【专业解读 · 传统文化视角】

🔍 我能帮你什么？
• 个人性格深度分析
• 事业发展方向建议
• 感情相处模式解读
• 人生关键节点参考

📋 服务详情
━━━━━━━━━━━━━━
✅ 专业团队，10年+经验
✅ 24小时快速出报告
✅ 一对一沟通答疑
✅ 不满意免费重做

🎯 适用场景
━━━━━━━━━━━━━━
• 职场选择困难
• 感情关系困惑
• 创业前咨询
• 子女起名参考

⚠️ 温馨提示
━━━━━━━━━━━━━━
本服务为传统文化解读，仅供参考，不作为人生决策的唯一依据。请理性看待，相信自己的判断。

📩 立即私信预约，开启人生新篇章！""",

    "case_based": """【真实案例 · 客户反馈】

⭐ 最近服务记录
━━━━━━━━━━━━━━
• 王先生（35岁）：职场转型咨询，明确发展方向
• 李女士（28岁）：感情困惑，理清相处模式
• 张先生（42岁）：创业咨询，规避风险

📝 服务内容
━━━━━━━━━━━━━━
1. 个人命盘分析（性格/事业/感情）
2. 当前阶段运势解读
3. 未来3-6个月建议
4. 一对一答疑沟通

💡 为什么选择我？
━━━━━━━━━━━━━━
• 10年+传统文化研究经验
• 已服务1000+客户
• 真实案例，理性解读
• 24小时快速出报告

⚠️ 声明
━━━━━━━━━━━━━━
本服务基于传统文化解读，仅供人生参考，不作为决策唯一依据。

📩 欢迎私信咨询！""",
}

# ============== 曝光提升策略 ==============

EXPOSURE_TIPS = [
    ("发布时间", "晚上8-10点，周末上午10-12点"),
    ("擦亮频率", "每天2次，早晚各一次"),
    ("价格策略", "首单9.9元引流，正价49-99元"),
    ("多账号", "准备3-5个账号轮转发布"),
    ("关联推荐", "与其他商品互链增加曝光"),
    ("评论互动", "营造热销氛围，回复及时"),
    ("图片质量", "精美封面图，增加点击率"),
    ("标签优化", "添加3-5个热门标签"),
]


class XianyuGenerator:
    def __init__(self):
        self.timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    def generate_account(self) -> Dict:
        """生成账号包装方案"""
        nickname = random.choice(ACCOUNT_TEMPLATES["nicknames"]).replace("XX", "老师")
        bio = random.choice(ACCOUNT_TEMPLATES["bios"])
        
        return {
            "昵称": nickname,
            "简介": bio,
            "标签": ACCOUNT_TEMPLATES["tags"],
            "头像建议": "专业形象照或国风风格头像"
        }
    
    def generate_title(self, service: str = "八字解读") -> str:
        """生成商品标题"""
        template = random.choice(TITLE_TEMPLATES)
        return template.format(service=service)
    
    def generate_description(self, template_type: str = "basic") -> str:
        """生成商品描述"""
        templates = {
            "basic": DESCRIPTION_TEMPLATES["basic"],
            "professional": DESCRIPTION_TEMPLATES["professional"],
            "case_based": DESCRIPTION_TEMPLATES["case_based"],
        }
        
        template = templates.get(template_type, DESCRIPTION_TEMPLATES["basic"])
        
        services = [
            "个人性格分析",
            "事业发展建议",
            "感情关系解读",
            "人生方向指引",
            "姓名学分析"
        ]
        
        return template.format(
            intro="基于传统文化的深度分析，帮你理清人生方向",
            service=services[0],
            service1=services[0],
            service2=services[1],
            service3=services[2]
        )
    
    def generate_full_package(self, service_type: str = "八字") -> Dict:
        """生成完整包装方案"""
        return {
            "账号包装": self.generate_account(),
            "商品标题": self.generate_title(service_type),
            "商品描述": self.generate_description("basic"),
            "曝光建议": EXPOSURE_TIPS,
            "发布时间": "晚8-10点或周末上午",
            "价格建议": {"引流款": "9.9-19.9元", "主力款": "49-99元", "高端款": "199-599元"}
        }


def main():
    import sys
    
    if len(sys.argv) < 2:
        print("用法: python3 xianyu_generator.py [account|title|desc|full]")
        print("  account - 生成账号包装")
        print("  title   - 生成商品标题")
        print("  desc    - 生成商品描述")
        print("  full    - 生成完整方案")
        sys.exit(1)
    
    cmd = sys.argv[1]
    gen = XianyuGenerator()
    
    if cmd == "account":
        result = gen.generate_account()
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif cmd == "title":
        service = sys.argv[2] if len(sys.argv) > 2 else "八字解读"
        print(gen.generate_title(service))
    elif cmd == "desc":
        template = sys.argv[2] if len(sys.argv) > 2 else "basic"
        print(gen.generate_description(template))
    elif cmd == "full":
        result = gen.generate_full_package()
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"未知命令: {cmd}")


if __name__ == "__main__":
    main()
