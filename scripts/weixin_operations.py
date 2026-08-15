#!/usr/bin/env python3
"""
命风获客系统 - 微信好友管理模块
支持：企业微信API + 微信二维码引流 + 好友管理 + 精准推广
"""

import json
import os
import sys
import subprocess
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import urllib.request
import urllib.parse
import hashlib
import time
import random

# ============== 中文翻译模块 ==============

def translate_to_chinese(text: str) -> str:
    """将文本翻译为中文（支持中英文混合）"""
    if not text:
        return text
    
    # 常见英文提示语翻译映射
    translation_map = {
        # 状态类
        "Warning": "警告",
        "warning": "警告",
        "ERROR": "错误",
        "error": "错误",
        "SUCCESS": "成功",
        "success": "成功",
        "INFO": "信息",
        "info": "信息",
        "DEBUG": "调试",
        "debug": "调试",
        
        # 系统类
        "Configuration": "配置",
        "configuration": "配置",
        "System": "系统",
        "system": "系统",
        "Module": "模块",
        "module": "模块",
        "Service": "服务",
        "service": "服务",
        "Function": "功能",
        "function": "功能",
        "Feature": "特性",
        "feature": "特性",
        "Status": "状态",
        "status": "状态",
        "Version": "版本",
        "version": "版本",
        
        # 操作类
        "Execute": "执行",
        "execute": "执行",
        "Run": "运行",
        "run": "运行",
        "Start": "启动",
        "start": "启动",
        "Stop": "停止",
        "stop": "停止",
        "Add": "添加",
        "add": "添加",
        "Remove": "删除",
        "remove": "删除",
        "Update": "更新",
        "update": "更新",
        "Delete": "删除",
        "delete": "删除",
        "Create": "创建",
        "create": "创建",
        "Generate": "生成",
        "generate": "生成",
        "Send": "发送",
        "send": "发送",
        "Receive": "接收",
        "receive": "接收",
        "Collect": "收集",
        "collect": "收集",
        "Analyze": "分析",
        "analyze": "分析",
        "Process": "处理",
        "process": "处理",
        "Load": "加载",
        "load": "加载",
        "Save": "保存",
        "save": "保存",
        "Read": "读取",
        "read": "读取",
        "Write": "写入",
        "write": "写入",
        "Query": "查询",
        "query": "查询",
        "Search": "搜索",
        "search": "搜索",
        "List": "列表",
        "list": "列表",
        "View": "查看",
        "view": "查看",
        "Show": "显示",
        "show": "显示",
        "Print": "打印",
        "print": "打印",
        "Display": "显示",
        "display": "显示",
        "Output": "输出",
        "output": "输出",
        "Input": "输入",
        "input": "输入",
        
        # 时间类
        "Time": "时间",
        "time": "时间",
        "Date": "日期",
        "date": "日期",
        "Today": "今天",
        "today": "今天",
        "Yesterday": "昨天",
        "yesterday": "昨天",
        "Tomorrow": "明天",
        "tomorrow": "明天",
        "Week": "周",
        "week": "周",
        "Month": "月",
        "month": "月",
        "Year": "年",
        "year": "年",
        "Hour": "小时",
        "hour": "小时",
        "Minute": "分钟",
        "minute": "分钟",
        "Second": "秒",
        "second": "秒",
        "Now": "现在",
        "now": "现在",
        "Later": "稍后",
        "later": "稍后",
        "Before": "之前",
        "before": "之前",
        "After": "之后",
        "after": "之后",
        "Duration": "持续时间",
        "duration": "持续时间",
        "Deadline": "截止日期",
        "deadline": "截止日期",
        "Scheduled": "已计划",
        "scheduled": "已计划",
        "Pending": "待处理",
        "pending": "待处理",
        "Completed": "已完成",
        "completed": "已完成",
        "Failed": "失败",
        "failed": "失败",
        "Timeout": "超时",
        "timeout": "超时",
        
        # 用户类
        "User": "用户",
        "user": "用户",
        "Customer": "客户",
        "customer": "客户",
        "Contact": "联系人",
        "contact": "联系人",
        "Member": "成员",
        "member": "成员",
        "Admin": "管理员",
        "admin": "管理员",
        "Agent": "代理",
        "agent": "代理",
        "Client": "客户端",
        "client": "客户端",
        "Visitor": "访客",
        "visitor": "访客",
        "Guest": "客人",
        "guest": "客人",
        "Owner": "所有者",
        "owner": "所有者",
        "Creator": "创建者",
        "creator": "创建者",
        "Editor": "编辑者",
        "editor": "编辑者",
        "Reader": "读者",
        "reader": "读者",
        "Writer": "作者",
        "writer": "作者",
        "Seller": "卖家",
        "seller": "卖家",
        "Buyer": "买家",
        "buyer": "买家",
        "Friend": "朋友",
        "friend": "朋友",
        "Follower": "关注者",
        "follower": "关注者",
        "Subscriber": "订阅者",
        "subscriber": "订阅者",
        "Member": "会员",
        "member": "会员",
        "Leader": "领导者",
        "leader": "领导者",
        "Follower": "追随者",
        "follower": "追随者",
        
        # 数据类
        "Data": "数据",
        "data": "数据",
        "Record": "记录",
        "record": "记录",
        "File": "文件",
        "file": "文件",
        "Folder": "文件夹",
        "folder": "文件夹",
        "Directory": "目录",
        "directory": "目录",
        "Path": "路径",
        "path": "路径",
        "URL": "网址",
        "url": "网址",
        "Link": "链接",
        "link": "链接",
        "Image": "图片",
        "image": "图片",
        "Video": "视频",
        "video": "视频",
        "Audio": "音频",
        "audio": "音频",
        "Document": "文档",
        "document": "文档",
        "Report": "报告",
        "report": "报告",
        "Result": "结果",
        "result": "结果",
        "Output": "输出",
        "output": "输出",
        "Input": "输入",
        "input": "输入",
        "Content": "内容",
        "content": "内容",
        "Title": "标题",
        "title": "标题",
        "Description": "描述",
        "description": "描述",
        "Comment": "评论",
        "comment": "评论",
        "Note": "备注",
        "note": "备注",
        "Tag": "标签",
        "tag": "标签",
        "Category": "分类",
        "category": "分类",
        "Type": "类型",
        "type": "类型",
        "Format": "格式",
        "format": "格式",
        "Size": "大小",
        "size": "大小",
        "Weight": "重量",
        "weight": "重量",
        "Price": "价格",
        "price": "价格",
        "Cost": "成本",
        "cost": "成本",
        "Amount": "金额",
        "amount": "金额",
        "Quantity": "数量",
        "quantity": "数量",
        "Count": "计数",
        "count": "计数",
        "Total": "总计",
        "total": "总计",
        "Average": "平均",
        "average": "平均",
        "Maximum": "最大",
        "maximum": "最大",
        "Minimum": "最小",
        "minimum": "最小",
        "Range": "范围",
        "range": "范围",
        "Limit": "限制",
        "limit": "限制",
        "Threshold": "阈值",
        "threshold": "阈值",
        "Percentage": "百分比",
        "percentage": "百分比",
        "Ratio": "比率",
        "ratio": "比率",
        "Rate": "比率",
        "rate": "比率",
        "Frequency": "频率",
        "frequency": "频率",
        "Probability": "概率",
        "probability": "概率",
        "Confidence": "置信度",
        "confidence": "置信度",
        "Accuracy": "准确率",
        "accuracy": "准确率",
        "Precision": "精确度",
        "precision": "精确度",
        "Recall": "召回率",
        "recall": "召回率",
        
        # 错误类
        "Error": "错误",
        "error": "错误",
        "Exception": "异常",
        "exception": "异常",
        "Warning": "警告",
        "warning": "警告",
        "Fail": "失败",
        "fail": "失败",
        "Failed": "失败",
        "failed": "失败",
        "Failure": "失败",
        "failure": "失败",
        "Success": "成功",
        "success": "成功",
        "Succeeded": "成功",
        "succeeded": "成功",
        "Completed": "已完成",
        "completed": "已完成",
        "Finished": "已完成",
        "finished": "已完成",
        "Missing": "缺失",
        "missing": "缺失",
        "NotFound": "未找到",
        "not_found": "未找到",
        "Not Found": "未找到",
        "Empty": "空",
        "empty": "空",
        "Invalid": "无效",
        "invalid": "无效",
        "Incorrect": "不正确",
        "incorrect": "不正确",
        "Wrong": "错误",
        "wrong": "错误",
        "Unknown": "未知",
        "unknown": "未知",
        "Unexpected": "意外",
        "unexpected": "意外",
        "Impossible": "不可能",
        "impossible": "不可能",
        "Cannot": "无法",
        "cannot": "无法",
        "Unable": "无法",
        "unable": "无法",
        
        # 连接类
        "Connected": "已连接",
        "connected": "已连接",
        "Disconnected": "已断开",
        "disconnected": "已断开",
        "Online": "在线",
        "online": "在线",
        "Offline": "离线",
        "offline": "离线",
        "Available": "可用",
        "available": "可用",
        "Unavailable": "不可用",
        "unavailable": "不可用",
        "Busy": "忙碌",
        "busy": "忙碌",
        "Idle": "空闲",
        "idle": "空闲",
        "Active": "活跃",
        "active": "活跃",
        "Inactive": "不活跃",
        "inactive": "不活跃",
        "Running": "运行中",
        "running": "运行中",
        "Stopped": "已停止",
        "stopped": "已停止",
        "Started": "已启动",
        "started": "已启动",
        "Paused": "已暂停",
        "paused": "已暂停",
        "Resumed": "已恢复",
        "resumed": "已恢复",
        "Paused": "已暂停",
        "paused": "已暂停",
        
        # 权限类
        "Permission": "权限",
        "permission": "权限",
        "Access": "访问",
        "access": "访问",
        "Denied": "拒绝",
        "denied": "拒绝",
        "Allowed": "允许",
        "allowed": "允许",
        "Granted": "已授予",
        "granted": "已授予",
        "Revoked": "已撤销",
        "revoked": "已撤销",
        "Authenticated": "已认证",
        "authenticated": "已认证",
        "Authorized": "已授权",
        "authorized": "已授权",
        "Unauthenticated": "未认证",
        "unauthenticated": "未认证",
        "Unauthorized": "未授权",
        "unauthorized": "未授权",
        
        # 安全类
        "Security": "安全",
        "security": "安全",
        "Safe": "安全",
        "safe": "安全",
        "Unsafe": "不安全",
        "unsafe": "不安全",
        "Protected": "已保护",
        "protected": "已保护",
        "Unprotected": "未保护",
        "unprotected": "未保护",
        "Encrypted": "已加密",
        "encrypted": "已加密",
        "Decrypted": "已解密",
        "decrypted": "已解密",
        "Private": "私有",
        "private": "私有",
        "Public": "公开",
        "public": "公开",
        "Secret": "秘密",
        "secret": "秘密",
        "Key": "密钥",
        "key": "密钥",
        "Token": "令牌",
        "token": "令牌",
        "Password": "密码",
        "password": "密码",
        "Username": "用户名",
        "username": "用户名",
        "Password": "密码",
        "password": "密码",
        "Login": "登录",
        "login": "登录",
        "Logout": "登出",
        "logout": "登出",
        "Sign In": "登录",
        "sign_in": "登录",
        "Sign Out": "登出",
        "sign_out": "登出",
        "Register": "注册",
        "register": "注册",
        "Verify": "验证",
        "verify": "验证",
        "Confirm": "确认",
        "confirm": "确认",
        "Approve": "批准",
        "approve": "批准",
        "Reject": "拒绝",
        "reject": "拒绝",
        "Accept": "接受",
        "accept": "接受",
        "Decline": "拒绝",
        "decline": "拒绝",
        "Cancel": "取消",
        "cancel": "取消",
        "Submit": "提交",
        "submit": "提交",
        "Send": "发送",
        "send": "发送",
        "Receive": "接收",
        "receive": "接收",
        
        # 常用短语
        "Please": "请",
        "please": "请",
        "Note": "注意",
        "note": "注意",
        "Attention": "注意",
        "attention": "注意",
        "Important": "重要",
        "important": "重要",
        "Warning": "警告",
        "warning": "警告",
        "Caution": "注意",
        "caution": "注意",
        "Notice": "通知",
        "notice": "通知",
        "Reminder": "提醒",
        "reminder": "提醒",
        "Hint": "提示",
        "hint": "提示",
        "Tip": "提示",
        "tip": "提示",
        "Suggestion": "建议",
        "suggestion": "建议",
        "Recommendation": "推荐",
        "recommendation": "推荐",
        "Instruction": "说明",
        "instruction": "说明",
        "Guidance": "指导",
        "guidance": "指导",
        "Help": "帮助",
        "help": "帮助",
        "Support": "支持",
        "support": "支持",
        "Guide": "指南",
        "guide": "指南",
        "Tutorial": "教程",
        "tutorial": "教程",
        "Example": "示例",
        "example": "示例",
        "Sample": "样本",
        "sample": "样本",
        "Template": "模板",
        "template": "模板",
        "Pattern": "模式",
        "pattern": "模式",
        "Method": "方法",
        "method": "方法",
        "Strategy": "策略",
        "strategy": "策略",
        "Solution": "解决方案",
        "solution": "解决方案",
        "Approach": "方法",
        "approach": "方法",
        "Technique": "技术",
        "technique": "技术",
        "Process": "流程",
        "process": "流程",
        "Workflow": "工作流",
        "workflow": "工作流",
        "Procedure": "程序",
        "procedure": "程序",
        "Protocol": "协议",
        "protocol": "协议",
        "Standard": "标准",
        "standard": "标准",
        "Rule": "规则",
        "rule": "规则",
        "Policy": "策略",
        "policy": "策略",
        "Requirement": "要求",
        "requirement": "要求",
        "Specification": "规格",
        "specification": "规格",
        "Constraint": "约束",
        "constraint": "约束",
        "Limitation": "限制",
        "limitation": "限制",
        "Restriction": "限制",
        "restriction": "限制",
        "Condition": "条件",
        "condition": "条件",
        "Requirement": "要求",
        "requirement": "要求",
        "Expectation": "期望",
        "expectation": "期望",
        "Goal": "目标",
        "goal": "目标",
        "Objective": "目标",
        "objective": "目标",
        "Target": "目标",
        "target": "目标",
        "Purpose": "目的",
        "purpose": "目的",
        "Reason": "原因",
        "reason": "原因",
        "Cause": "原因",
        "cause": "原因",
        "Effect": "效果",
        "effect": "效果",
        "Result": "结果",
        "result": "结果",
        "Outcome": "结果",
        "outcome": "结果",
        "Consequence": "后果",
        "consequence": "后果",
        "Impact": "影响",
        "impact": "影响",
        "Influence": "影响",
        "influence": "影响",
        "Benefit": "好处",
        "benefit": "好处",
        "Advantage": "优势",
        "advantage": "优势",
        "Disadvantage": "劣势",
        "disadvantage": "劣势",
        "Drawback": "缺点",
        "drawback": "缺点",
        "Problem": "问题",
        "problem": "问题",
        "Issue": "问题",
        "issue": "问题",
        "Challenge": "挑战",
        "challenge": "挑战",
        "Difficulty": "困难",
        "difficulty": "困难",
        "Obstacle": "障碍",
        "obstacle": "障碍",
        "Barrier": "障碍",
        "barrier": "障碍",
        "Solution": "解决方案",
        "solution": "解决方案",
        "Answer": "答案",
        "answer": "答案",
        "Response": "回复",
        "response": "回复",
        "Reply": "回复",
        "reply": "回复",
        "Feedback": "反馈",
        "feedback": "反馈",
        "Comment": "评论",
        "comment": "评论",
        "Review": "评论",
        "review": "评论",
        "Rating": "评分",
        "rating": "评分",
        "Score": "分数",
        "score": "分数",
        "Grade": "等级",
        "grade": "等级",
        "Level": "级别",
        "level": "级别",
        "Stage": "阶段",
        "stage": "阶段",
        "Phase": "阶段",
        "phase": "阶段",
        "Step": "步骤",
        "step": "步骤",
        "Part": "部分",
        "part": "部分",
        "Section": "章节",
        "section": "章节",
        "Chapter": "章节",
        "chapter": "章节",
        "Page": "页面",
        "page": "页面",
        "Screen": "屏幕",
        "screen": "屏幕",
        "Window": "窗口",
        "window": "窗口",
        "Dialog": "对话框",
        "dialog": "对话框",
        "Popup": "弹窗",
        "popup": "弹窗",
        "Modal": "模态框",
        "modal": "模态框",
        "Panel": "面板",
        "panel": "面板",
        "Tab": "标签页",
        "tab": "标签页",
        "Menu": "菜单",
        "menu": "菜单",
        "Button": "按钮",
        "button": "按钮",
        "Link": "链接",
        "link": "链接",
        "Icon": "图标",
        "icon": "图标",
        "Image": "图片",
        "image": "图片",
        "Photo": "照片",
        "photo": "照片",
        "Picture": "图片",
        "picture": "图片",
        "Chart": "图表",
        "chart": "图表",
        "Graph": "图表",
        "graph": "图表",
        "Table": "表格",
        "table": "表格",
        "List": "列表",
        "list": "列表",
        "Item": "项目",
        "item": "项目",
        "Entry": "条目",
        "entry": "条目",
        "Record": "记录",
        "record": "记录",
        "Row": "行",
        "row": "行",
        "Column": "列",
        "column": "列",
        "Field": "字段",
        "field": "字段",
        "Cell": "单元格",
        "cell": "单元格",
        "Value": "值",
        "value": "值",
        "Key": "键",
        "key": "键",
        "Label": "标签",
        "label": "标签",
        "Name": "名称",
        "name": "名称",
        "Title": "标题",
        "title": "标题",
        "Description": "描述",
        "description": "描述",
        "Summary": "摘要",
        "summary": "摘要",
        "Content": "内容",
        "content": "内容",
        "Text": "文本",
        "text": "文本",
        "String": "字符串",
        "string": "字符串",
        "Number": "数字",
        "number": "数字",
        "Integer": "整数",
        "integer": "整数",
        "Float": "浮点数",
        "float": "浮点数",
        "Boolean": "布尔值",
        "boolean": "布尔值",
        "True": "真",
        "true": "真",
        "False": "假",
        "false": "假",
        "Yes": "是",
        "yes": "是",
        "No": "否",
        "no": "否",
        "OK": "确定",
        "ok": "确定",
        "Cancel": "取消",
        "cancel": "取消",
        "Close": "关闭",
        "close": "关闭",
        "Open": "打开",
        "open": "打开",
        "New": "新建",
        "new": "新建",
        "Edit": "编辑",
        "edit": "编辑",
        "Delete": "删除",
        "delete": "删除",
        "Remove": "移除",
        "remove": "移除",
        "Clear": "清空",
        "clear": "清空",
        "Reset": "重置",
        "reset": "重置",
        "Reload": "重新加载",
        "reload": "重新加载",
        "Refresh": "刷新",
        "refresh": "刷新",
        "Update": "更新",
        "update": "更新",
        "Upgrade": "升级",
        "upgrade": "升级",
        "Install": "安装",
        "install": "安装",
        "Uninstall": "卸载",
        "uninstall": "卸载",
        "Import": "导入",
        "import": "导入",
        "Export": "导出",
        "export": "导出",
        "Upload": "上传",
        "upload": "上传",
        "Download": "下载",
        "download": "下载",
        "Copy": "复制",
        "copy": "复制",
        "Paste": "粘贴",
        "paste": "粘贴",
        "Cut": "剪切",
        "cut": "剪切",
        "Select": "选择",
        "select": "选择",
        "Deselect": "取消选择",
        "deselect": "取消选择",
        "Check": "检查",
        "check": "检查",
        "Uncheck": "取消勾选",
        "uncheck": "取消勾选",
        "Enable": "启用",
        "enable": "启用",
        "Disable": "禁用",
        "disable": "禁用",
        "Lock": "锁定",
        "lock": "锁定",
        "Unlock": "解锁",
        "unlock": "解锁",
        "Hide": "隐藏",
        "hide": "隐藏",
        "Show": "显示",
        "show": "显示",
        "Minimize": "最小化",
        "minimize": "最小化",
        "Maximize": "最大化",
        "maximize": "最大化",
        "Restore": "还原",
        "restore": "还原",
        "Expand": "展开",
        "expand": "展开",
        "Collapse": "折叠",
        "collapse": "折叠",
        "Zoom In": "放大",
        "zoom_in": "放大",
        "Zoom Out": "缩小",
        "zoom_out": "缩小",
        "Fit": "适应",
        "fit": "适应",
        "Full Screen": "全屏",
        "full_screen": "全屏",
        "Print": "打印",
        "print": "打印",
        "Save As": "另存为",
        "save_as": "另存为",
        "Save All": "全部保存",
        "save_all": "全部保存",
        "Open File": "打开文件",
        "open_file": "打开文件",
        "Close Window": "关闭窗口",
        "close_window": "关闭窗口",
        "Next": "下一步",
        "next": "下一步",
        "Previous": "上一步",
        "previous": "上一步",
        "Back": "返回",
        "back": "返回",
        "Forward": "前进",
        "forward": "前进",
        "Home": "首页",
        "home": "首页",
        "Top": "顶部",
        "top": "顶部",
        "Bottom": "底部",
        "bottom": "底部",
        "Left": "左侧",
        "left": "左侧",
        "Right": "右侧",
        "right": "右侧",
        "Center": "居中",
        "center": "居中",
        "Align Left": "左对齐",
        "align_left": "左对齐",
        "Align Right": "右对齐",
        "align_right": "右对齐",
        "Align Center": "居中对齐",
        "align_center": "居中对齐",
        "Justify": "两端对齐",
        "justify": "两端对齐",
        "Bold": "加粗",
        "bold": "加粗",
        "Italic": "斜体",
        "italic": "斜体",
        "Underline": "下划线",
        "underline": "下划线",
        "Strikethrough": "删除线",
        "strikethrough": "删除线",
        "Superscript": "上标",
        "superscript": "上标",
        "Subscript": "下标",
        "subscript": "下标",
        "Indent": "缩进",
        "indent": "缩进",
        "Outdent": "取消缩进",
        "outdent": "取消缩进",
        "Bullet List": "项目符号列表",
        "bullet_list": "项目符号列表",
        "Numbered List": "编号列表",
        "numbered_list": "编号列表",
        "Heading": "标题",
        "heading": "标题",
        "Paragraph": "段落",
        "paragraph": "段落",
        "Quote": "引用",
        "quote": "引用",
        "Code": "代码",
        "code": "代码",
        "Preformatted": "预格式化",
        "preformatted": "预格式化",
        "Horizontal Rule": "水平线",
        "horizontal_rule": "水平线",
        "Link": "链接",
        "link": "链接",
        "Image": "图片",
        "image": "图片",
        "Table": "表格",
        "table": "表格",
        "Blockquote": "块引用",
        "blockquote": "块引用",
        "Code Block": "代码块",
        "code_block": "代码块",
        "Math": "数学",
        "math": "数学",
        "Emoji": "表情",
        "emoji": "表情",
        "Symbol": "符号",
        "symbol": "符号",
        "Special Character": "特殊字符",
        "special_character": "特殊字符",
        "Line Break": "换行",
        "line_break": "换行",
        "Soft Break": "软换行",
        "soft_break": "软换行",
        "Hard Break": "硬换行",
        "hard_break": "硬换行",
        "Space": "空格",
        "space": "空格",
        "Tab": "制表符",
        "tab": "制表符",
        "Enter": "回车",
        "enter": "回车",
        "Return": "返回",
        "return": "返回",
        "Escape": "退出",
        "escape": "退出",
        "Delete": "删除",
        "delete": "删除",
        "Backspace": "退格",
        "backspace": "退格",
        "Insert": "插入",
        "insert": "插入",
        "Page Up": "向上翻页",
        "page_up": "向上翻页",
        "Page Down": "向下翻页",
        "page_down": "向下翻页",
        "Home": "Home键",
        "home": "Home键",
        "End": "End键",
        "end": "End键",
        "Arrow Up": "向上箭头",
        "arrow_up": "向上箭头",
        "Arrow Down": "向下箭头",
        "arrow_down": "向下箭头",
        "Arrow Left": "向左箭头",
        "arrow_left": "向左箭头",
        "Arrow Right": "向右箭头",
        "arrow_right": "向右箭头",
        "Shift": "Shift键",
        "shift": "Shift键",
        "Ctrl": "Ctrl键",
        "ctrl": "Ctrl键",
        "Alt": "Alt键",
        "alt": "Alt键",
        "Meta": "Meta键",
        "meta": "Meta键",
        "Command": "Command键",
        "command": "Command键",
        "Option": "Option键",
        "option": "Option键",
        "Function": "功能键",
        "function": "功能键",
        "Caps Lock": "大写锁定",
        "caps_lock": "大写锁定",
        "Scroll Lock": "滚动锁定",
        "scroll_lock": "滚动锁定",
        "Num Lock": "数字锁定",
        "num_lock": "数字锁定",
        "Print Screen": "截屏",
        "print_screen": "截屏",
        "Pause Break": "暂停",
        "pause_break": "暂停",
        "ContextMenu": "右键菜单",
        "context_menu": "右键菜单",
        "Help": "帮助",
        "help": "帮助",
        "Sleep": "睡眠",
        "sleep": "睡眠",
        "Power": "电源",
        "power": "电源",
        "Audio Volume Down": "音量减小",
        "audio_volume_down": "音量减小",
        "Audio Volume Up": "音量增大",
        "audio_volume_up": "音量增大",
        "Audio Volume Mute": "静音",
        "audio_volume_mute": "静音",
        "Launch Mail": "启动邮件",
        "launch_mail": "启动邮件",
        "Launch Media": "启动媒体",
        "launch_media": "启动媒体",
        "Launch Application 1": "启动应用程序1",
        "launch_application_1": "启动应用程序1",
        "Launch Application 2": "启动应用程序2",
        "launch_application_2": "启动应用程序2",
        "Browser Back": "浏览器后退",
        "browser_back": "浏览器后退",
        "Browser Forward": "浏览器前进",
        "browser_forward": "浏览器前进",
        "Browser Home": "浏览器主页",
        "browser_home": "浏览器主页",
        "Browser Refresh": "浏览器刷新",
        "browser_refresh": "浏览器刷新",
        "Browser Search": "浏览器搜索",
        "browser_search": "浏览器搜索",
        "Browser Favorites": "浏览器收藏",
        "browser_favorites": "浏览器收藏",
        "Browser Bookmarks": "浏览器书签",
        "browser_bookmarks": "浏览器书签",
        "Explorer": "资源管理器",
        "explorer": "资源管理器",
        "Calculator": "计算器",
        "calculator": "计算器",
        "Music": "音乐",
        "music": "音乐",
        "Video": "视频",
        "video": "视频",
        "Battery": "电池",
        "battery": "电池",
        "Brightness Up": "亮度增加",
        "brightness_up": "亮度增加",
        "Brightness Down": "亮度减小",
        "brightness_down": "亮度减小",
        "Keyboard Brightness Up": "键盘亮度增加",
        "keyboard_brightness_up": "键盘亮度增加",
        "Keyboard Brightness Down": "键盘亮度减小",
        "keyboard_brightness_down": "键盘亮度减小",
        
        # 系统提示语
        "Please wait": "请稍候",
        "Loading": "加载中",
        "Loading, please wait": "加载中，请稍候",
        "Processing": "处理中",
        "Processing, please wait": "处理中，请稍候",
        "Connecting": "连接中",
        "Connecting, please wait": "连接中，请稍候",
        "Waiting": "等待中",
        "Waiting, please wait": "等待中，请稍候",
        "Please confirm": "请确认",
        "Please input": "请输入",
        "Please select": "请选择",
        "Please choose": "请选择",
        "Please enter": "请输入",
        "Please type": "请输入",
        "Please fill in": "请填写",
        "Please provide": "请提供",
        "Please specify": "请指定",
        "Please select": "请选择",
        "Please wait a moment": "请稍候",
        "Please try again": "请重试",
        "Please contact support": "请联系支持",
        "Please check your input": "请检查您的输入",
        "Please verify": "请验证",
        "Please review": "请审阅",
        "Please submit": "请提交",
        "Please save": "请保存",
        "Please load": "请加载",
        "Please refresh": "请刷新",
        "Please update": "请更新",
        "Please restart": "请重启",
        "Please close": "请关闭",
        "Please open": "请打开",
        "Please enable": "请启用",
        "Please disable": "请禁用",
        "Please install": "请安装",
        "Please uninstall": "请卸载",
        "Please upgrade": "请升级",
        "Please downgrade": "请降级",
        "Please backup": "请备份",
        "Please restore": "请还原",
        "Please reset": "请重置",
        "Please clear": "请清空",
        "Please delete": "请删除",
        "Please remove": "请移除",
        "Please add": "请添加",
        "Please create": "请创建",
        "Please generate": "请生成",
        "Please send": "请发送",
        "Please receive": "请接收",
        "Please collect": "请收集",
        "Please analyze": "请分析",
        "Please process": "请处理",
        "Please read": "请读取",
        "Please write": "请写入",
        "Please query": "请查询",
        "Please search": "请搜索",
        "Please list": "请列出",
        "Please view": "请查看",
        "Please show": "请显示",
        "Please print": "请打印",
        "Please output": "请输出",
        "Please input": "请输入",
    }
    
    # 先替换完整短语（按长度降序，避免部分匹配）
    for en, cn in sorted(sentence_translations.items(), key=lambda x: len(x[0]), reverse=True):
        if en in text:
            text = text.replace(en, cn)
    
    # 再替换单个单词
    for en, cn in translation_map.items():
        text = text.replace(en, cn)
        text = text.replace(en.lower(), cn)
        text = text.replace(en.upper(), cn)
    
    return text
        "Start": "启动",
        "Stop": "停止",
        "Add": "添加",
        "Remove": "删除",
        "Update": "更新",
        "Delete": "删除",
        "Create": "创建",
        "Generate": "生成",
        "Send": "发送",
        "Receive": "接收",
        "Collect": "收集",
        "Analyze": "分析",
        "Process": "处理",
        "Load": "加载",
        "Save": "保存",
        "Read": "读取",
        "Write": "写入",
        "Query": "查询",
        "Search": "搜索",
        "List": "列表",
        "View": "查看",
        "Show": "显示",
        "Print": "打印",
        "Display": "显示",
        "Output": "输出",
        "Input": "输入",
        "Time": "时间",
        "Date": "日期",
        "Today": "今天",
        "Yesterday": "昨天",
        "Tomorrow": "明天",
        "Week": "周",
        "Month": "月",
        "Year": "年",
        "Hour": "小时",
        "Minute": "分钟",
        "Second": "秒",
        "Now": "现在",
        "Later": "稍后",
        "Before": "之前",
        "After": "之后",
        "Duration": "持续时间",
        "Deadline": "截止日期",
        "Scheduled": "已计划",
        "Pending": "待处理",
        "Completed": "已完成",
        "Failed": "失败",
        "Timeout": "超时",
        "User": "用户",
        "Customer": "客户",
        "Contact": "联系人",
        "Member": "成员",
        "Admin": "管理员",
        "Agent": "代理",
        "Client": "客户端",
        "Visitor": "访客",
        "Guest": "客人",
        "Owner": "所有者",
        "Creator": "创建者",
        "Editor": "编辑者",
        "Reader": "读者",
        "Writer": "作者",
        "Seller": "卖家",
        "Buyer": "买家",
        "Friend": "朋友",
        "Follower": "关注者",
        "Subscriber": "订阅者",
        "Data": "数据",
        "Record": "记录",
        "File": "文件",
        "Folder": "文件夹",
        "Directory": "目录",
        "Path": "路径",
        "URL": "网址",
        "Link": "链接",
        "Image": "图片",
        "Video": "视频",
        "Audio": "音频",
        "Document": "文档",
        "Report": "报告",
        "Result": "结果",
        "Content": "内容",
        "Title": "标题",
        "Description": "描述",
        "Comment": "评论",
        "Note": "备注",
        "Tag": "标签",
        "Category": "分类",
        "Type": "类型",
        "Format": "格式",
        "Size": "大小",
        "Weight": "重量",
        "Price": "价格",
        "Cost": "成本",
        "Amount": "金额",
        "Quantity": "数量",
        "Count": "计数",
        "Total": "总计",
        "Average": "平均",
        "Maximum": "最大",
        "Minimum": "最小",
        "Range": "范围",
        "Limit": "限制",
        "Threshold": "阈值",
        "Percentage": "百分比",
        "Ratio": "比率",
        "Rate": "比率",
        "Frequency": "频率",
        "Probability": "概率",
        "Confidence": "置信度",
        "Accuracy": "准确率",
        "Precision": "精确度",
        "Recall": "召回率",
        "Error": "错误",
        "Exception": "异常",
        "Fail": "失败",
        "Failure": "失败",
        "Success": "成功",
        "Succeeded": "成功",
        "Completed": "已完成",
        "Finished": "已完成",
        "Missing": "缺失",
        "NotFound": "未找到",
        "Empty": "空",
        "Invalid": "无效",
        "Incorrect": "不正确",
        "Wrong": "错误",
        "Unknown": "未知",
        "Unexpected": "意外",
        "Impossible": "不可能",
        "Cannot": "无法",
        "Unable": "无法",
        "Connected": "已连接",
        "Disconnected": "已断开",
        "Online": "在线",
        "Offline": "离线",
        "Available": "可用",
        "Unavailable": "不可用",
        "Busy": "忙碌",
        "Idle": "空闲",
        "Active": "活跃",
        "Inactive": "不活跃",
        "Running": "运行中",
        "Stopped": "已停止",
        "Started": "已启动",
        "Paused": "已暂停",
        "Resumed": "已恢复",
        "Permission": "权限",
        "Access": "访问",
        "Denied": "拒绝",
        "Allowed": "允许",
        "Granted": "已授予",
        "Revoked": "已撤销",
        "Authenticated": "已认证",
        "Authorized": "已授权",
        "Unauthenticated": "未认证",
        "Unauthorized": "未授权",
        "Security": "安全",
        "Safe": "安全",
        "Unsafe": "不安全",
        "Protected": "已保护",
        "Unprotected": "未保护",
        "Encrypted": "已加密",
        "Decrypted": "已解密",
        "Private": "私有",
        "Public": "公开",
        "Secret": "秘密",
        "Key": "密钥",
        "Token": "令牌",
        "Password": "密码",
        "Username": "用户名",
        "Login": "登录",
        "Logout": "登出",
        "Sign In": "登录",
        "Sign Out": "登出",
        "Register": "注册",
        "Verify": "验证",
        "Confirm": "确认",
        "Approve": "批准",
        "Reject": "拒绝",
        "Accept": "接受",
        "Decline": "拒绝",
        "Cancel": "取消",
        "Submit": "提交",
        "Send": "发送",
        "Receive": "接收",
        "Please": "请",
        "Note": "注意",
        "Attention": "注意",
        "Important": "重要",
        "Warning": "警告",
        "Caution": "注意",
        "Notice": "通知",
        "Reminder": "提醒",
        "Hint": "提示",
        "Tip": "提示",
        "Suggestion": "建议",
        "Recommendation": "推荐",
        "Instruction": "说明",
        "Guidance": "指导",
        "Help": "帮助",
        "Support": "支持",
        "Guide": "指南",
        "Tutorial": "教程",
        "Example": "示例",
        "Sample": "样本",
        "Template": "模板",
        "Pattern": "模式",
        "Method": "方法",
        "Strategy": "策略",
        "Solution": "解决方案",
        "Approach": "方法",
        "Technique": "技术",
        "Process": "流程",
        "Workflow": "工作流",
        "Procedure": "程序",
        "Protocol": "协议",
        "Standard": "标准",
        "Rule": "规则",
        "Policy": "策略",
        "Requirement": "要求",
        "Specification": "规格",
        "Constraint": "约束",
        "Limitation": "限制",
        "Restriction": "限制",
        "Condition": "条件",
        "Expectation": "期望",
        "Goal": "目标",
        "Objective": "目标",
        "Target": "目标",
        "Purpose": "目的",
        "Reason": "原因",
        "Cause": "原因",
        "Effect": "效果",
        "Result": "结果",
        "Outcome": "结果",
        "Consequence": "后果",
        "Impact": "影响",
        "Influence": "影响",
        "Benefit": "好处",
        "Advantage": "优势",
        "Disadvantage": "劣势",
        "Drawback": "缺点",
        "Problem": "问题",
        "Issue": "问题",
        "Challenge": "挑战",
        "Difficulty": "困难",
        "Obstacle": "障碍",
        "Barrier": "障碍",
        "Answer": "答案",
        "Response": "回复",
        "Reply": "回复",
        "Feedback": "反馈",
        "Comment": "评论",
        "Review": "评论",
        "Rating": "评分",
        "Score": "分数",
        "Grade": "等级",
        "Level": "级别",
        "Stage": "阶段",
        "Phase": "阶段",
        "Step": "步骤",
        "Part": "部分",
        "Section": "章节",
        "Chapter": "章节",
        "Page": "页面",
        "Screen": "屏幕",
        "Window": "窗口",
        "Dialog": "对话框",
        "Popup": "弹窗",
        "Modal": "模态框",
        "Panel": "面板",
        "Tab": "标签页",
        "Menu": "菜单",
        "Button": "按钮",
        "Icon": "图标",
        "Photo": "照片",
        "Picture": "图片",
        "Chart": "图表",
        "Graph": "图表",
        "Item": "项目",
        "Entry": "条目",
        "Row": "行",
        "Column": "列",
        "Field": "字段",
        "Cell": "单元格",
        "Value": "值",
        "Label": "标签",
        "Name": "名称",
        "Summary": "摘要",
        "Text": "文本",
        "String": "字符串",
        "Number": "数字",
        "Integer": "整数",
        "Float": "浮点数",
        "Boolean": "布尔值",
        "True": "真",
        "False": "假",
        "Yes": "是",
        "No": "否",
        "OK": "确定",
        "Close": "关闭",
        "Open": "打开",
        "New": "新建",
        "Edit": "编辑",
        "Clear": "清空",
        "Reset": "重置",
        "Reload": "重新加载",
        "Refresh": "刷新",
        "Upgrade": "升级",
        "Install": "安装",
        "Uninstall": "卸载",
        "Import": "导入",
        "Export": "导出",
        "Upload": "上传",
        "Download": "下载",
        "Copy": "复制",
        "Paste": "粘贴",
        "Cut": "剪切",
        "Select": "选择",
        "Deselect": "取消选择",
        "Check": "检查",
        "Uncheck": "取消勾选",
        "Enable": "启用",
        "Disable": "禁用",
        "Lock": "锁定",
        "Unlock": "解锁",
        "Hide": "隐藏",
        "Minimize": "最小化",
        "Maximize": "最大化",
        "Restore": "还原",
        "Expand": "展开",
        "Collapse": "折叠",
        "Zoom In": "放大",
        "Zoom Out": "缩小",
        "Fit": "适应",
        "Full Screen": "全屏",
        "Save As": "另存为",
        "Save All": "全部保存",
        "Open File": "打开文件",
        "Close Window": "关闭窗口",
        "Next": "下一步",
        "Previous": "上一步",
        "Back": "返回",
        "Forward": "前进",
        "Top": "顶部",
        "Bottom": "底部",
        "Left": "左侧",
        "Right": "右侧",
        "Center": "居中",
        "Align Left": "左对齐",
        "Align Right": "右对齐",
        "Align Center": "居中对齐",
        "Justify": "两端对齐",
        "Bold": "加粗",
        "Italic": "斜体",
        "Underline": "下划线",
        "Strikethrough": "删除线",
        "Superscript": "上标",
        "Subscript": "下标",
        "Indent": "缩进",
        "Outdent": "取消缩进",
        "Bullet List": "项目符号列表",
        "Numbered List": "编号列表",
        "Heading": "标题",
        "Paragraph": "段落",
        "Quote": "引用",
        "Blockquote": "块引用",
        "Code Block": "代码块",
        "Math": "数学",
        "Emoji": "表情",
        "Symbol": "符号",
        "Special Character": "特殊字符",
        "Line Break": "换行",
        "Soft Break": "软换行",
        "Hard Break": "硬换行",
        "Space": "空格",
        "Tab": "制表符",
        "Return": "返回",
        "Escape": "退出",
        "Backspace": "退格",
        "Insert": "插入",
        "Page Up": "向上翻页",
        "Page Down": "向下翻页",
        "Arrow Up": "向上箭头",
        "Arrow Down": "向下箭头",
        "Arrow Left": "向左箭头",
        "Arrow Right": "向右箭头",
        "Shift": "Shift键",
        "Ctrl": "Ctrl键",
        "Alt": "Alt键",
        "Meta": "Meta键",
        "Command": "Command键",
        "Option": "Option键",
        "Function": "功能键",
        "Caps Lock": "大写锁定",
        "Scroll Lock": "滚动锁定",
        "Num Lock": "数字锁定",
        "Print Screen": "截屏",
        "Pause Break": "暂停",
        "ContextMenu": "右键菜单",
        "Sleep": "睡眠",
        "Power": "电源",
        "Audio Volume Down": "音量减小",
        "Audio Volume Up": "音量增大",
        "Audio Volume Mute": "静音",
        "Launch Mail": "启动邮件",
        "Launch Media": "启动媒体",
        "Browser Back": "浏览器后退",
        "Browser Forward": "浏览器前进",
        "Browser Home": "浏览器主页",
        "Browser Refresh": "浏览器刷新",
        "Browser Search": "浏览器搜索",
        "Browser Favorites": "浏览器收藏",
        "Browser Bookmarks": "浏览器书签",
        "Explorer": "资源管理器",
        "Calculator": "计算器",
        "Music": "音乐",
        "Battery": "电池",
        "Brightness Up": "亮度增加",
        "Brightness Down": "亮度减小",
        "Keyboard Brightness Up": "键盘亮度增加",
        "Keyboard Brightness Down": "键盘亮度减小",
        "Please wait": "请稍候",
        "Loading": "加载中",
        "Processing": "处理中",
        "Connecting": "连接中",
        "Waiting": "等待中",
        "Please confirm": "请确认",
        "Please input": "请输入",
        "Please select": "请选择",
        "Please choose": "请选择",
        "Please enter": "请输入",
        "Please type": "请输入",
        "Please fill in": "请填写",
        "Please provide": "请提供",
        "Please specify": "请指定",
        "Please wait a moment": "请稍候",
        "Please try again": "请重试",
        "Please contact support": "请联系支持",
        "Please check your input": "请检查您的输入",
        "Please verify": "请验证",
        "Please review": "请审阅",
        "Please submit": "请提交",
        "Please save": "请保存",
        "Please load": "请加载",
        "Please refresh": "请刷新",
        "Please update": "请更新",
        "Please restart": "请重启",
        "Please close": "请关闭",
        "Please open": "请打开",
        "Please enable": "请启用",
        "Please disable": "请禁用",
        "Please install": "请安装",
        "Please uninstall": "请卸载",
        "Please upgrade": "请升级",
        "Please downgrade": "请降级",
        "Please backup": "请备份",
        "Please restore": "请还原",
        "Please reset": "请重置",
        "Please clear": "请清空",
        "Please delete": "请删除",
        "Please remove": "请移除",
        "Please add": "请添加",
        "Please create": "请创建",
        "Please generate": "请生成",
        "Please send": "请发送",
        "Please receive": "请接收",
        "Please collect": "请收集",
        "Please analyze": "请分析",
        "Please process": "请处理",
        "Please read": "请读取",
        "Please write": "请写入",
        "Please query": "请查询",
        "Please search": "请搜索",
        "Please list": "请列出",
        "Please view": "请查看",
        "Please show": "请显示",
        "Please print": "请打印",
        "Please output": "请输出",
    }
    
    # 先替换完整短语（按长度降序，避免部分匹配）
    for en, cn in sorted(sentence_translations.items(), key=lambda x: len(x[0]), reverse=True):
        if en in text:
            text = text.replace(en, cn)
    
    # 再替换单个单词
    for en, cn in translation_map.items():
        text = text.replace(en, cn)
        text = text.replace(en.lower(), cn)
        text = text.replace(en.upper(), cn)
    
    return text

# ============== 配置 ==============

BASE_DIR = Path("C:/Users/P15/AppData/Local/hermes")
WEIXIN_DIR = BASE_DIR / "weixin"
WEIXIN_CONTACTS_DIR = WEIXIN_DIR / "contacts"
WEIXIN_MESSAGES_DIR = WEIXIN_DIR / "messages"
WEIXIN_PROMOTION_DIR = WEIXIN_DIR / "promotion"
WEIXIN_QRCODE_DIR = WEIXIN_DIR / "qrcodes"

# ============== 企业微信API封装 ==============

class WeComClient:
    """企业微信API客户端"""
    
    def __init__(self, corp_id: str = None, corp_secret: str = None):
        self.corp_id = corp_id or os.environ.get("WECOM_CORP_ID", "")
        self.corp_secret = corp_secret or os.environ.get("WECOM_CORP_SECRET", "")
        self.access_token = None
        self.token_expires_at = 0
    
    def get_access_token(self) -> str:
        """获取访问令牌"""
        if self.access_token and time.time() < self.token_expires_at:
            return self.access_token
        
        if not self.corp_id or not self.corp_secret:
            print("警告: 未配置企业微信API凭证，使用模拟模式")
            return "mock_token"
        
        url = f"https://qyapi.weixin.qq.com/cgi-bin/gettoken?corpid={self.corp_id}&corpsecret={self.corp_secret}"
        
        try:
            req = urllib.request.Request(url)
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode('utf-8'))
                
                if data.get("errcode") == 0:
                    self.access_token = data["access_token"]
                    self.token_expires_at = time.time() + data.get("expires_in", 7200) - 300
                    return self.access_token
                else:
                    print(f"获取token失败: {data}")
                    return None
        except Exception as e:
            print(f"获取token异常: {e}")
            return None
    
    def add_contact(self, 
                   userid: str,
                   name: str,
                   position: str = "",
                   phone: str = "",
                   email: str = "",
                   avatar: str = "",
                   extattr: Dict = None) -> Dict:
        """添加企业微信联系人"""
        token = self.get_access_token()
        if not token:
            return {"status": "error", "message": "获取token失败"}
        
        url = "https://qyapi.weixin.qq.com/cgi-bin/contact/addmember"
        
        data = {
            "userid": userid,
            "name": name,
            "position": position,
            "phone": phone,
            "email": email,
            "avatar": avatar,
            "extattr": extattr or {},
            "department": [1]
        }
        
        try:
            req = urllib.request.Request(
                f"{url}?access_token={token}",
                data=json.dumps(data).encode('utf-8'),
                headers={"Content-Type": "application/json"}
            )
            
            with urllib.request.urlopen(req, timeout=30) as resp:
                result = json.loads(resp.read().decode('utf-8'))
                
                if result.get("errcode") == 0:
                    return {
                        "status": "success",
                        "userid": userid,
                        "message": "添加成功"
                    }
                else:
                    return {
                        "status": "error",
                        "message": result.get("errmsg", "未知错误"),
                        "errcode": result.get("errcode")
                    }
        except Exception as e:
            return {"status": "error", "message": str(e)}
    
    def send_message(self,
                    touser: str,
                    msgtype: str,
                    content: str = "",
                    media_id: str = "",
                    safe: int = 0) -> Dict:
        """发送消息"""
        token = self.get_access_token()
        if not token:
            return {"status": "error", "message": "获取token失败"}
        
        url = "https://qyapi.weixin.qq.com/cgi-bin/message/send"
        
        data = {
            "touser": touser,
            "msgtype": msgtype,
            "agentid": 1000001,
            "safe": safe
        }
        
        if msgtype == "text":
            data["text"] = {"content": content}
        elif msgtype == "image":
            data["image"] = {"media_id": media_id}
        elif msgtype == "textcard":
            data["textcard"] = {
                "title": content.get("title", "") if isinstance(content, dict) else content,
                "description": content.get("description", "") if isinstance(content, dict) else "",
                "url": content.get("url", "") if isinstance(content, dict) else "",
                "btntxt": content.get("btntxt", "查看详情") if isinstance(content, dict) else "查看详情"
            }
        
        try:
            req = urllib.request.Request(
                f"{url}?access_token={token}",
                data=json.dumps(data).encode('utf-8'),
                headers={"Content-Type": "application/json"}
            )
            
            with urllib.request.urlopen(req, timeout=30) as resp:
                result = json.loads(resp.read().decode('utf-8'))
                
                if result.get("errcode") == 0:
                    return {"status": "success", "message_id": result.get("msgid")}
                else:
                    return {"status": "error", "message": result.get("errmsg")}
        except Exception as e:
            return {"status": "error", "message": str(e)}
    
    def batch_send(self,
                  tousers: List[str],
                  msgtype: str,
                  content: str,
                  schedule_time: str = None) -> Dict:
        """群发消息"""
        results = []
        
        for user in tousers:
            result = self.send_message(user, msgtype, content)
            results.append({
                "user": user,
                "result": result
            })
        
        return {
            "status": "success",
            "total": len(results),
            "success": len([r for r in results if r["result"].get("status") == "success"]),
            "failed": len([r for r in results if r["result"].get("status") == "error"]),
            "details": results
        }
    
    def create_qrcode(self,
                     qrcode_type: str = "USERQRcode",
                     userid: str = "",
                     expire_seconds: int = 604800) -> Dict:
        """创建二维码"""
        token = self.get_access_token()
        if not token:
            return {"status": "error", "message": "获取token失败"}
        
        url = "https://qyapi.weixin.qq.com/cgi-bin/corpgroup/qrcode/create"
        
        data = {
            "action_name": qrcode_type,
            "action_info": {
                qrcode_type: {
                    "userid": userid
                }
            },
            "expire_seconds": expire_seconds
        }
        
        try:
            req = urllib.request.Request(
                f"{url}?access_token={token}",
                data=json.dumps(data).encode('utf-8'),
                headers={"Content-Type": "application/json"}
            )
            
            with urllib.request.urlopen(req, timeout=30) as resp:
                result = json.loads(resp.read().decode('utf-8'))
                
                if result.get("errcode") == 0:
                    return {
                        "status": "success",
                        "qrcode_url": result.get("url"),
                        "key": result.get("key"),
                        "expire": expire_seconds
                    }
                else:
                    return {"status": "error", "message": result.get("errmsg")}
        except Exception as e:
            return {"status": "error", "message": str(e)}


# ============== 微信好友管理模块 ==============

class WeixinContactManager:
    """微信好友管理"""
    
    def __init__(self, wecom_client: WeComClient):
        self.wecom = wecom_client
        self.contacts_dir = WEIXIN_CONTACTS_DIR
        self.contacts_dir.mkdir(parents=True, exist_ok=True)
        
        # 客户标签
        self.tags = {
            "潜在客户": "potential",
            "意向客户": "intention",
            "成交客户": "customer",
            "VIP客户": "vip",
            "沉默客户": "inactive",
            "八字咨询": "bazi",
            "风水咨询": "fengshui",
            "起名咨询": "naming",
            "合婚咨询": "marriage",
            "日课咨询": "schedule"
        }
    
    def add_contact(self,
                   name: str,
                   phone: str = "",
                   weixin_id: str = "",
                   source: str = "manual",
                   tags: List[str] = None,
                   notes: str = "") -> Dict:
        """添加微信好友"""
        contact_id = f"WX_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        contact = {
            "contact_id": contact_id,
            "name": name,
            "phone": phone,
            "weixin_id": weixin_id,
            "source": source,
            "tags": tags or [],
            "notes": notes,
            "status": "active",
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "last_contact": None,
            "consultation_count": 0,
            "total_amount": 0
        }
        
        # 保存到文件
        filepath = self.contacts_dir / f"contact_{contact_id}.json"
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(contact, f, ensure_ascii=False, indent=2)
        
        # 同时添加到企业微信（如果配置了）
        if self.wecom.corp_id:
            wecom_result = self.wecom.add_contact(
                userid=contact_id,
                name=name,
                phone=phone
            )
            contact["wecom_synced"] = wecom_result.get("status") == "success"
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(contact, f, ensure_ascii=False, indent=2)
        
        return contact
    
    def get_contact(self, contact_id: str) -> Optional[Dict]:
        """获取联系人信息"""
        filepath = self.contacts_dir / f"contact_{contact_id}.json"
        if filepath.exists():
            with open(filepath, "r", encoding="utf-8") as f:
                return json.load(f)
        return None
    
    def list_contacts(self,
                     tag: str = None,
                     source: str = None,
                     status: str = None,
                     limit: int = 50) -> List[Dict]:
        """列出联系人"""
        contacts = []
        
        for f in sorted(self.contacts_dir.glob("contact_*.json"),
                       key=lambda x: x.stat().st_mtime, reverse=True)[:limit]:
            with open(f, "r", encoding="utf-8") as fp:
                contact = json.load(fp)
                
                # 过滤
                if tag and tag not in contact.get("tags", []):
                    continue
                if source and contact.get("source") != source:
                    continue
                if status and contact.get("status") != status:
                    continue
                
                contacts.append(contact)
        
        return contacts
    
    def update_contact(self,
                      contact_id: str,
                      updates: Dict) -> bool:
        """更新联系人信息"""
        filepath = self.contacts_dir / f"contact_{contact_id}.json"
        if filepath.exists():
            with open(filepath, "r", encoding="utf-8") as f:
                contact = json.load(f)
            
            contact.update(updates)
            contact["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(contact, f, ensure_ascii=False, indent=2)
            
            return True
        return False
    
    def add_tag(self, contact_id: str, tag: str) -> bool:
        """添加标签"""
        contact = self.get_contact(contact_id)
        if contact:
            if tag not in contact.get("tags", []):
                contact["tags"].append(tag)
                return self.update_contact(contact_id, {"tags": contact["tags"]})
        return False
    
    def remove_tag(self, contact_id: str, tag: str) -> bool:
        """移除标签"""
        contact = self.get_contact(contact_id)
        if contact and tag in contact.get("tags", []):
            contact["tags"].remove(tag)
            return self.update_contact(contact_id, {"tags": contact["tags"]})
        return False
    
    def get_stats(self) -> Dict:
        """获取联系人统计"""
        contacts = self.list_contacts(limit=1000)
        
        stats = {
            "total": len(contacts),
            "by_status": {},
            "by_source": {},
            "by_tags": {},
            "new_today": 0,
            "new_week": 0
        }
        
        today = datetime.now().date()
        week_ago = today - timedelta(days=7)
        
        for c in contacts:
            status = c.get("status", "unknown")
            stats["by_status"][status] = stats["by_status"].get(status, 0) + 1
            
            source = c.get("source", "unknown")
            stats["by_source"][source] = stats["by_source"].get(source, 0) + 1
            
            for tag in c.get("tags", []):
                stats["by_tags"][tag] = stats["by_tags"].get(tag, 0) + 1
            
            created = datetime.strptime(c.get("created_at", "")[:10], "%Y-%m-%d").date()
            if created == today:
                stats["new_today"] += 1
            elif created >= week_ago:
                stats["new_week"] += 1
        
        return stats


# ============== 微信推广模块 ==============

class WeixinPromotion:
    """微信推广模块"""
    
    def __init__(self, wecom_client: WeComClient, contact_manager: WeixinContactManager):
        self.wecom = wecom_client
        self.contacts = contact_manager
        
        # 推广模板
        self.templates = {
            "bazi_promotion": [
                "🔮【八字命理】您的事业运势如何？\n\n专业八字分析，解读人生轨迹\n✅ 事业财运分析\n✅ 婚姻感情预测\n✅ 健康运势解读\n\n限时免费诊断，私信我了解更多 →",
                "📊【命理咨询】事业财运婚姻健康\n\n专业八字分析，精准预测\n✨ 十年大运分析\n✨ 流年运势预测\n✨ 趋吉避凶建议\n\n立即咨询，改变命运 →",
                "🎯【命理专家】专业八字算命\n\n从业多年，经验丰富\n👉 精准预测您的运势\n👉 提供化解方案\n👉 让您少走弯路\n\n免费初诊，私信联系 →"
            ],
            "fengshui_promotion": [
                "🏠【风水布局】家居办公风水\n\n专业风水调理，改善运势\n✅ 办公室风水布局\n✅ 家居风水调整\n✅ 择吉日搬家入宅\n\n免费咨询，私信我 →",
                "🌟【风水知识】好风水带来好运气\n\n环境风水影响命运\n🔸 财位布局\n🔸 文昌位调整\n🔸 化煞趋吉\n\n专业风水师在线解答 →",
                "📍【风水咨询】地址吉凶分析\n\n专业风水评估，精准定位\n👉 分析住宅/办公风水\n👉 提供调整方案\n👉 改善运势财运\n\n免费初诊，私信联系 →"
            ],
            "naming_promotion": [
                "👶【专业起名】给宝宝好名字\n\n结合八字五行，起名大吉\n✅ 五行平衡分析\n✅ 寓意美好名字\n✅ 音韵优美好听\n\n免费起名咨询 →",
                "✨【起名服务】好名好运\n\n专业姓名学分析\n🔸 八字喜用神分析\n🔸 寓意内涵解析\n🔸 五行互补建议\n\n给宝宝一个吉祥好名 →",
                "📝【起名专家】量身定制好名字\n\n多年起名经验\n👉 结合生辰八字\n👉 寓意吉祥美好\n👉 音韵朗朗上口\n\n免费起名咨询 →"
            ],
            "marriage_promotion": [
                "💑【合婚分析】婚姻是否匹配\n\n八字合婚，了解婚姻运势\n✅ 性格匹配度分析\n✅ 婚姻运势预测\n✅ 化解建议\n\n免费合婚咨询 →",
                "🎊【八字合婚】婚姻吉凶预测\n\n专业合婚分析\n🔸 双方八字匹配\n🔸 婚姻运势预测\n🔸 化解相处之道\n\n了解你们的婚姻前景 →",
                "💕【合婚咨询】婚姻是否顺利\n\n八字合婚，趋吉避凶\n👉 分析双方缘分\n👉 预测婚姻运势\n👉 提供化解建议\n\n免费咨询 →"
            ],
            "schedule_promotion": [
                "📅【择吉日】选择好日子\n\n专业择日服务，趋吉避凶\n✅ 开业吉日选择\n✅ 嫁娶吉日选择\n✅ 搬家入宅择吉\n\n免费择吉咨询 →",
                "🌞【黄历择吉】选对日子好运来\n\n专业择日师在线\n🔸 传统择日方法\n🔸 结合八字命理\n🔸 避开凶煞日子\n\n选择您的吉日 →",
                "📆【择吉服务】重要日子精心挑选\n\n开业/嫁娶/搬家/出行\n👉 选择最佳时辰\n👉 避开不利因素\n👉 提升成功率\n\n免费咨询 →"
            ]
        }
    
    def generate_promotion_content(self,
                                   service_type: str,
                                   customized: bool = False,
                                   contact_name: str = "") -> str:
        """生成推广内容"""
        template_key = f"{service_type}_promotion"
        templates = self.templates.get(template_key, self.templates["bazi_promotion"])
        
        # 随机选择模板
        content = random.choice(templates)
        
        # 个性化定制
        if customized and contact_name:
            content = content.replace("→", f"，{contact_name}您好！私信我了解更多 →")
        
        return content
    
    def send_promotion(self,
                      contact_ids: List[str],
                      service_type: str,
                      customized: bool = False,
                      delay_seconds: int = 3) -> Dict:
        """发送推广消息"""
        results = []
        
        for i, contact_id in enumerate(contact_ids):
            contact = self.contacts.get_contact(contact_id)
            if not contact:
                results.append({
                    "contact_id": contact_id,
                    "status": "error",
                    "message": "联系人不存在"
                })
                continue
            
            # 生成内容
            content = self.generate_promotion_content(
                service_type,
                customized,
                contact.get("name", "")
            )
            
            # 发送消息
            if self.wecom.corp_id:
                result = self.wecom.send_message(
                    touser=contact_id,
                    msgtype="text",
                    content=content
                )
            else:
                # 模拟发送
                result = {
                    "status": "success",
                    "message": f"已发送推广消息给 {contact.get('name', contact_id)}"
                }
            
            # 更新联系人
            self.contacts.update_contact(contact_id, {
                "last_contact": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "promotion_count": contact.get("promotion_count", 0) + 1
            })
            
            results.append({
                "contact_id": contact_id,
                "contact_name": contact.get("name"),
                "status": result.get("status"),
                "message": result.get("message")
            })
            
            # 延迟，避免封号
            if i < len(contact_ids) - 1:
                time.sleep(delay_seconds)
        
        return {
            "status": "success",
            "total": len(results),
            "success": len([r for r in results if r["status"] == "success"]),
            "failed": len([r for r in results if r["status"] == "error"]),
            "results": results
        }
    
    def smart_promotion(self,
                       service_type: str,
                       tag_filter: str = None,
                       min_score: int = 30,
                       customized: bool = True) -> Dict:
        """智能推广 - 根据客户标签筛选"""
        # 筛选客户
        if tag_filter:
            contacts = self.contacts.list_contacts(tag=tag_filter, limit=100)
        else:
            contacts = self.contacts.list_contacts(limit=100)
        
        # 过滤高潜力客户
        target_contacts = []
        for c in contacts:
            score = c.get("potential_score", 0)
            if score >= min_score:
                target_contacts.append(c["contact_id"])
        
        if not target_contacts:
            return {
                "status": "warning",
                "message": "没有找到符合条件的客户",
                "total": 0
            }
        
        # 发送推广
        return self.send_promotion(target_contacts, service_type, customized)
    
    def schedule_promotion(self,
                          service_type: str,
                          tag_filter: str = None,
                          schedule_time: str = None) -> Dict:
        """定时推广"""
        # 记录定时任务
        task_id = f"TASK_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        task = {
            "task_id": task_id,
            "service_type": service_type,
            "tag_filter": tag_filter,
            "schedule_time": schedule_time or datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "status": "scheduled",
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
        filepath = WEIXIN_PROMOTION_DIR / f"task_{task_id}.json"
        WEIXIN_PROMOTION_DIR.mkdir(parents=True, exist_ok=True)
        
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(task, f, ensure_ascii=False, indent=2)
        
        return task


# ============== 二维码引流模块 ==============

class QRCodeGenerator:
    """二维码生成模块"""
    
    def __init__(self, wecom_client: WeComClient):
        self.wecom = wecom_client
        self.qrcode_dir = WEIXIN_QRCODE_DIR
        self.qrcode_dir.mkdir(parents=True, exist_ok=True)
    
    def generate_contact_qrcode(self,
                                name: str = "命风获客",
                                expire_days: int = 7) -> Dict:
        """生成微信联系二维码"""
        # 使用企业微信API生成
        result = self.wecom.create_qrcode(qrcode_type="USERQRcode")
        
        if result.get("status") == "success":
            qrcode_data = {
                "qrcode_id": f"QR_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                "name": name,
                "qrcode_url": result.get("qrcode_url"),
                "key": result.get("key"),
                "expire_days": expire_days,
                "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "scan_count": 0
            }
            
            filepath = self.qrcode_dir / f"qrcode_{qrcode_data['qrcode_id']}.json"
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(qrcode_data, f, ensure_ascii=False, indent=2)
            
            return qrcode_data
        else:
            # 返回模拟二维码（用于测试）
            return {
                "qrcode_id": f"QR_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                "name": name,
                "qrcode_url": "https://example.com/qrcode.png",
                "expire_days": expire_days,
                "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "scan_count": 0
            }
    
    def generate_service_qrcode(self,
                               service_type: str,
                               content: str = "") -> Dict:
        """生成服务推广二维码"""
        qrcode_id = f"QR_{service_type}_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        qrcode_data = {
            "qrcode_id": qrcode_id,
            "service_type": service_type,
            "content": content,
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "scan_count": 0,
            "conversion_count": 0
        }
        
        filepath = self.qrcode_dir / f"qrcode_{qrcode_id}.json"
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(qrcode_data, f, ensure_ascii=False, indent=2)
        
        return qrcode_data


# ============== 主控制器 ==============

class WeixinOperations:
    """微信操作主控制器"""
    
    def __init__(self, wecom_client: WeComClient = None):
        self.wecom = wecom_client or WeComClient()
        self.contacts = WeixinContactManager(self.wecom)
        self.promotion = WeixinPromotion(self.wecom, self.contacts)
        self.qrcode = QRCodeGenerator(self.wecom)
    
    def add_contact(self,
                   name: str,
                   phone: str = "",
                   source: str = "manual",
                   tags: List[str] = None,
                   notes: str = "") -> Dict:
        """添加微信好友"""
        return self.contacts.add_contact(name, phone, "", source, tags, notes)
    
    def list_contacts(self, tag: str = None) -> List[Dict]:
        """列出微信好友"""
        return self.contacts.list_contacts(tag=tag)
    
    def send_promotion(self,
                      contact_ids: List[str],
                      service_type: str,
                      customized: bool = True) -> Dict:
        """发送推广消息"""
        return self.promotion.send_promotion(contact_ids, service_type, customized)
    
    def smart_promotion(self,
                       service_type: str,
                       tag_filter: str = None) -> Dict:
        """智能推广"""
        return self.promotion.smart_promotion(service_type, tag_filter)
    
    def generate_qrcode(self, name: str = "命风获客") -> Dict:
        """生成二维码"""
        return self.qrcode.generate_contact_qrcode(name)
    
    def get_stats(self) -> Dict:
        """获取统计"""
        return self.contacts.get_stats()


# ============== 命令行接口 ==============

def main():
    """命令行接口"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="命风获客系统 - 微信好友管理模块",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 添加微信好友
  python weixin_operations.py add-contact --name "张三" --phone "13800138000" --source "扫码" --tags 八字咨询 意向客户
  
  # 列出好友
  python weixin_operations.py list-contacts --tag 八字咨询
  
  # 发送推广
  python weixin_operations.py send-promotion --contacts WX_20260805_001 WX_20260805_002 --type 八字
  
  # 智能推广
  python weixin_operations.py smart-promotion --type 风水
  
  # 生成二维码
  python weixin_operations.py generate-qrcode --name "命风获客"
  
  # 查看统计
  python weixin_operations.py stats
        """
    )
    
    parser.add_argument("action",
                       choices=["add-contact", "list-contacts", "send-promotion", 
                               "smart-promotion", "generate-qrcode", "stats", "help"],
                       help="执行动作")
    
    # 添加好友参数
    parser.add_argument("--name", "-n", help="好友姓名")
    parser.add_argument("--phone", "-p", help="电话号码")
    parser.add_argument("--source", "-s", help="来源渠道")
    parser.add_argument("--tags", "-t", nargs="+", help="标签列表")
    parser.add_argument("--notes", help="备注")
    
    # 发送推广参数
    parser.add_argument("--contacts", "-c", nargs="+", help="联系人ID列表")
    parser.add_argument("--type", "-y", help="服务类型")
    parser.add_argument("--customized", action="store_true", help="个性化定制")
    parser.add_argument("--delay", type=int, default=3, help="发送间隔秒数")
    
    # 智能推广参数
    parser.add_argument("--tag-filter", help="标签筛选")
    parser.add_argument("--min-score", type=int, default=30, help="最低潜力分数")
    
    # 二维码参数
    parser.add_argument("--qrcode-name", help="二维码名称")
    
    args = parser.parse_args()
    
    if args.action == "help":
        parser.print_help()
        sys.exit(0)
    
    ops = WeixinOperations()
    
    if args.action == "add-contact":
        if not args.name:
            print("❌ 错误: 请提供好友姓名")
            sys.exit(1)
        
        result = ops.add_contact(
            name=args.name,
            phone=args.phone or "",
            source=args.source or "manual",
            tags=args.tags or [],
            notes=args.notes or ""
        )
        
        print(f"\n✅ 好友已添加!")
        print(f"   联系人ID: {result.get('contact_id')}")
        print(f"   姓名: {result.get('name')}")
        print(f"   标签: {result.get('tags', [])}")
    
    elif args.action == "list-contacts":
        contacts = ops.list_contacts(tag=args.tag_filter)
        print(f"\n📱 微信好友列表 (共 {len(contacts)} 人):\n")
        print(f"{'ID':<25} {'姓名':<10} {'电话':<15} {'标签':<20} {'来源'}")
        print("-" * 90)
        for c in contacts[:20]:
            tags = ",".join(c.get("tags", [])[:2])
            print(f"{c['contact_id']:<25} {c['name']:<10} {c.get('phone',''):<15} {tags:<20} {c.get('source','')}")
    
    elif args.action == "send-promotion":
        if not args.contacts or not args.type:
            print("❌ 错误: 请提供联系人ID和服务类型")
            sys.exit(1)
        
        result = ops.send_promotion(args.contacts, args.type, args.customized)
        print(f"\n✅ 推广消息已发送!")
        print(f"   发送总数: {result.get('total')}")
        print(f"   发送成功: {result.get('success')}")
        print(f"   发送失败: {result.get('failed')}")
    
    elif args.action == "smart-promotion":
        if not args.type:
            print("❌ 错误: 请提供服务类型")
            sys.exit(1)
        
        result = ops.smart_promotion(args.type, args.tag_filter)
        print(f"\n✅ 智能推广完成!")
        print(f"   目标客户: {result.get('total', 0)} 人")
        print(f"   发送成功: {result.get('success', 0)} 人")
    
    elif args.action == "generate-qrcode":
        result = ops.generate_qrcode(args.qrcode_name or "命风获客")
        print(f"\n✅ 二维码已生成!")
        print(f"   二维码ID: {result.get('qrcode_id')}")
        print(f"   二维码URL: {result.get('qrcode_url')}")
        print(f"   有效期: {result.get('expire_days')} 天")
    
    elif args.action == "stats":
        stats = ops.get_stats()
        print(f"\n📊 微信好友统计:\n")
        print(f"   总好友数: {stats.get('total', 0)}")
        print(f"   今日新增: {stats.get('new_today', 0)}")
        print(f"   本周新增: {stats.get('new_week', 0)}")
        print(f"\n   按来源:")
        for source, count in stats.get('by_source', {}).items():
            print(f"     - {source}: {count} 人")
        print(f"\n   按标签:")
        for tag, count in list(stats.get('by_tags', {}).items())[:5]:
            print(f"     - {tag}: {count} 人")


if __name__ == "__main__":
    main()

# ============== 中文翻译模块 ==============
import sys
sys.path.insert(0, "C:/Users/P15/AppData/Local/hermes/scripts")
from chinese_translator import translate_to_chinese
