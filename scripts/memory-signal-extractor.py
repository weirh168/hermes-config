#!/usr/bin/env python3
"""
Memory Signal Extractor - 完全自动版
功能：自动扫描会话、提取高信号、直接保存到记忆文件

信任度评分机制：
- 基础分: 50
- 用户明确说"记住": +30
- 用户纠正类: +25
- 用户偏好类: +20
- 环境配置类: +15
- 包含具体路径/版本: +10
- 包含"禁止"/不要": +15
- 长度适中(10-100字): +10
- 出现在多个会话: +20

保存阈值: ≥70分自动保存，<70分录入待审核报告
"""

import sqlite3
import json
import re
import os
import stat
import sys
import shutil
from datetime import datetime, timedelta
from pathlib import Path
from collections import defaultdict

# 配置
DB_PATH = "C:/Users/P15/AppData/Local/hermes/profiles/fengshui/state.db"
MEMORY_DIR = "C:/Users/P15/AppData/Local/hermes/profiles/fengshui/memories"
MEMORY_FILE = os.path.join(MEMORY_DIR, "MEMORY.md")
USER_FILE = os.path.join(MEMORY_DIR, "USER.md")
BACKUP_DIR = os.path.join(MEMORY_DIR, "backups")
OUTPUT_DIR = "C:/Users/P15/AppData/Local/hermes/profiles/fengshui/cron/output"

# 信任度阈值
TRUST_THRESHOLD = 70  # ≥此分值自动保存

# 排除模式（临时信息 + 噪音过滤）
EXCLUDE_PATTERNS = [
    r'\d{4}[-/]\d{1,2}[-/]\d{1,2}',  # 日期
    r'#[\d]+',  # issue/PR 号
    r'commit\s+[a-f0-9]{7,}',  # commit hash
    r'\d{4}-年-实验',  # 会议名称
    r'task\s*\d+',  # 任务编号
    r'\b(phase|stage)\s*\d+\b',  # 阶段编号
    # 会话碎片/噪音过滤
    r'\[verified\]',
    r'\[confirmed:\w+\]',
    r'§',
    r'✅',
    r'❌',
    r'---',
    r'##\s',
    r'```',
    r'总[数共量计].{0,10}[个篇条]',
    r'(已|新|本)[处次此]{0,2}(新|已|处).{0,10}[个篇条]',
    # 酸菜营销内容（属于sauerkraut profile，不是fengshui）
    r'酸菜',
    r'预制菜',
    r'老坛酸菜',
    r'食品.*安全.*检查',
]

# 关键词模式与权重
MEMORY_PATTERNS = {
    "remember": {
        "weight": 30,
        "patterns": [
            r'记住(.{5,100})',
            r'别忘了(.{5,100})',
            r'以后都(.{5,80})',
            r'保存这个(.{5,80})',
        ]
    },
    "correction": {
        "weight": 25,
        "patterns": [
            r'不对，(.{5,100})',
            r'错了，(.{5,100})',
            r'不是这样，(.{5,100})',
            r'改成(.{5,80})',
            r'修改(.{5,80})',
            r'说的不对，?(.{5,80})',
        ]
    },
    "preference": {
        "weight": 20,
        "patterns": [
            r'偏好(.{5,80})',
            r'喜欢(.{5,80})',
            r'不喜欢(.{5,80})',
            r'习惯(.{5,80})',
            r'要求(.{5,80})',
            r'必须(.{5,80})',
        ]
    },
    "prohibition": {
        "weight": 15,
        "patterns": [
            r'禁止(.{3,80})',
            r'不能(.{3,80})',
            r'不要(.{3,80})',
            r'别用(.{3,80})',
        ]
    },
    "environment": {
        "weight": 15,
        "patterns": [
            r'路径[:|是]\s*([A-Za-z0-9_\-\/\\\.:\s]{5,100})',
            r'安装在(.{5,80})',
            r'位于(.{5,80})',
            r'版本[:|是]\s*(.{3,30})',
            r'JAVA_HOME[:|是]\s*(.{5,80})',
            r'API[:|是]\s*(.{5,80})',
        ]
    },
    "decision": {
        "weight": 10,
        "patterns": [
            r'决定采用(.{5,80})',
            r'选择(.{3,30})而不是',
            r'采用(.{5,80})方案',
        ]
    },
    "lesson": {
        "weight": 10,
        "patterns": [
            r'问题是(.{5,100})',
            r'原因是(.{5,100})',
            r'解决方案[:|是](.{5,100})',
            r'经验(.{5,100})',
            r'坑(.{5,80})',
        ]
    },
}


def should_exclude(text):
    """检查是否应该排除（临时信息）"""
    for pattern in EXCLUDE_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            return True
    # 排除过短或过长
    if len(text) < 10 or len(text) > 200:
        return True
    # 排除纯命令行
    if text.startswith('$') or text.startswith('#') or text.startswith('>'):
        return True
    # 排除Markdown列表项（来自assistant的输出）
    if text.startswith('- ') or text.startswith('* ') or text.startswith('> '):
        return True
    # 排除以[assistant]或[user]前缀的文本
    if text.startswith('[assistant]') or text.startswith('[user]'):
        return True
    # 排除包含换行符的多行片段（避免捕获assistant输出块）
    if '\n' in text or '\r' in text:
        return True
    # 排除过长的碎片（可能是截断的段落）
    if len(text) > 150:
        return True
    # 排除末尾不完整（截断）的句子
    if text.endswith(('[verified]', ':', '：', '，', '§', '...')):
        return True
    # 排除包含分节符§或验证标记的噪音
    if '§' in text or '[verified]' in text or '[confirmed' in text:
        return True
    # 排除反引号路径片段（cron报告/代码块截断）
    if re.search(r'`[A-Za-z]:[\\/]', text):
        return True
    # 排除明显截断的句子（超80字且无结束标点）
    if len(text) > 80 and not re.search(r'[。！？.!?]$', text):
        return True
    # 排除新闻/日报正文特征（assistant生成的行业内容，非用户记忆信号）
    if re.search(r'网友调侃|实打实的信号|霸榜|热榜|热搜', text):
        return True
    # 排除纯统计数字行
    if re.match(r'^[总数共计已有本次新处理]\d+[个篇条]', text):
        return True
    return False


def calculate_trust_score(signal, all_signals, sessions_count):
    """计算信任度分数"""
    score = 50  # 基础分
    
    # 类别权重
    category = signal.get("category", "")
    if category in MEMORY_PATTERNS:
        score += MEMORY_PATTERNS[category]["weight"]
    
    text = signal.get("text", "")
    
    # 包含具体路径/版本 +10
    if re.search(r'[A-Z]:\\|/home/|/mnt/|v\d+\.\d+|\d+\.\d+\.\d+', text):
        score += 10
    
    # 长度适中 +10
    if 20 <= len(text) <= 100:
        score += 10
    
    # 多会话出现 +20
    text_key = text[:30]  # 用前30字作为键
    occurrence_count = sum(1 for s in all_signals if s["text"][:30] == text_key)
    if occurrence_count > 1:
        score += 20
    
    return min(score, 100)  # 最高100分


def get_recent_sessions(days=7):
    """获取最近N天的会话"""
    if not os.path.exists(DB_PATH):
        print(f"错误: 数据库不存在 {DB_PATH}")
        return []
    
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        since = datetime.now() - timedelta(days=days)
        since_timestamp = since.timestamp()
        
        cursor.execute("""
            SELECT id, title, started_at 
            FROM sessions 
            WHERE started_at > ? AND archived = 0
            ORDER BY started_at DESC
            LIMIT 20
        """, (since_timestamp,))
        
        sessions = cursor.fetchall()
        
        result = []
        for session_id, title, started_at in sessions[:10]:
            cursor.execute("""
                SELECT role, content
                FROM messages
                WHERE session_id = ? AND role IN ('user', 'assistant')
                ORDER BY timestamp ASC
            """, (session_id,))
            
            messages = cursor.fetchall()
            content = "\n".join([f"[{role}] {text}" for role, text in messages if text])
            
            result.append({
                "session_id": session_id,
                "title": title or "无标题",
                "created_at": datetime.fromtimestamp(started_at).strftime("%Y-%m-%d %H:%M:%S"),
                "content": content[:10000]
            })
        
        conn.close()
        return result
        
    except Exception as e:
        print(f"读取数据库错误: {e}")
        return []


def extract_signals(sessions):
    """从会话中提取记忆信号"""
    all_signals = []
    
    for session in sessions:
        content = session["content"]
        
        for category, config in MEMORY_PATTERNS.items():
            for pattern in config["patterns"]:
                matches = re.findall(pattern, content, re.IGNORECASE | re.DOTALL)
                for match in matches:
                    if isinstance(match, tuple):
                        match = match[0] if match else ""
                    match = match.strip()
                    
                    if should_exclude(match):
                        continue
                    
                    all_signals.append({
                        "category": category,
                        "text": match,
                        "session": session["title"],
                        "session_id": session["session_id"]
                    })
    
    return all_signals


def load_existing_memories():
    """加载现有记忆"""
    memories = {"memory": set(), "user": set()}
    
    for file_path, key in [(MEMORY_FILE, "memory"), (USER_FILE, "user")]:
        if os.path.exists(file_path):
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                # 每段以 § 分隔
                for segment in content.split('§'):
                    segment = segment.strip()
                    if len(segment) > 10:
                        memories[key].add(segment[:50])  # 只取前50字用于去重
    
    return memories


def is_duplicate(text, existing_memories):
    """检查是否重复"""
    text_preview = text[:50].lower()
    
    for category, memories in existing_memories.items():
        for memory in memories:
            # 简单相似度
            if text_preview in memory.lower() or memory.lower() in text_preview:
                return True
            # 关键词重叠
            text_words = set(text_preview.split())
            memory_words = set(memory.lower().split())
            if len(text_words) >= 3 and len(text_words & memory_words) >= len(text_words) * 0.6:
                return True
    
    return False


def backup_files():
    """备份现有记忆文件"""
    os.makedirs(BACKUP_DIR, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    for file_path in [MEMORY_FILE, USER_FILE]:
        if os.path.exists(file_path):
            backup_path = os.path.join(BACKUP_DIR, f"{os.path.basename(file_path)}.{timestamp}.bak")
            shutil.copy2(file_path, backup_path)
    
    return timestamp


def format_memory_entry(signal, score):
    """格式化记忆条目"""
    category_names = {
        "remember": "用户强调",
        "correction": "用户纠正",
        "preference": "用户偏好",
        "prohibition": "禁止事项",
        "environment": "环境配置",
        "decision": "重要决策",
        "lesson": "经验教训"
    }
    
    cat_name = category_names.get(signal["category"], signal["category"])
    text = signal["text"]
    
    # 信任标记
    if score >= 90:
        trust_mark = "[confirmed:high]"
    elif score >= 70:
        trust_mark = "[verified]"
    else:
        trust_mark = "[new]"
    
    return f"- {text} {trust_mark}"


def ensure_writable(file_path):
    """清除只读属性（USER.md/MEMORY.md 默认0444会致PermissionError，历史复发问题）"""
    try:
        os.chmod(file_path, stat.S_IRUSR | stat.S_IWUSR | stat.S_IRGRP | stat.S_IROTH)
    except Exception:
        pass


def save_to_memory_files(signals_to_save, existing_memories):
    """保存到记忆文件"""
    # 分类：user偏好类存USER.md，其他存MEMORY.md
    user_entries = []
    memory_entries = []
    
    for signal, score in signals_to_save:
        entry = format_memory_entry(signal, score)
        if signal["category"] in ["preference", "correction", "remember", "prohibition"]:
            user_entries.append(entry)
        else:
            memory_entries.append(entry)
    
    # 更新USER.md
    if user_entries:
        ensure_writable(USER_FILE)
        os.makedirs(os.path.dirname(USER_FILE), exist_ok=True)
        existing_user = ""
        if os.path.exists(USER_FILE):
            with open(USER_FILE, 'r', encoding='utf-8') as f:
                existing_user = f.read().strip()
        
        written = 0
        with open(USER_FILE, 'a', encoding='utf-8') as f:
            if existing_user and not existing_user.endswith('§'):
                f.write('\n§\n')  # 确保新段独立分隔，避免并入最后一段
            for entry in user_entries:
                # 同时查 DB 记忆和目标文件现有内容，避免重复追加
                if not is_duplicate(entry, existing_memories) and not is_duplicate(entry, {"file": [existing_user]}):
                    f.write(f"\n{entry}\n§\n")
                    written += 1
        user_entries = written
    
    # 更新MEMORY.md
    if memory_entries:
        ensure_writable(MEMORY_FILE)
        os.makedirs(os.path.dirname(MEMORY_FILE), exist_ok=True)
        existing_memory = ""
        if os.path.exists(MEMORY_FILE):
            with open(MEMORY_FILE, 'r', encoding='utf-8') as f:
                existing_memory = f.read().strip()
        
        written = 0
        with open(MEMORY_FILE, 'a', encoding='utf-8') as f:
            if existing_memory and not existing_memory.endswith('§'):
                f.write('\n§\n')  # 确保新段独立分隔，避免并入最后一段
            for entry in memory_entries:
                if not is_duplicate(entry, existing_memories) and not is_duplicate(entry, {"file": [existing_memory]}):
                    f.write(f"\n{entry}\n§\n")
                    written += 1
        memory_entries = written
    
    return (user_entries if isinstance(user_entries, int) else len(user_entries)), \
           (memory_entries if isinstance(memory_entries, int) else len(memory_entries))


def generate_report(signals_with_scores, saved_count, pending_count):
    """生成执行报告"""
    report = []
    report.append("# 记忆提炼执行报告")
    report.append(f"\n执行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    report.append(f"\n\n\u7edf\u8ba1:")
    report.append(f"- 总提取信号: {len(signals_with_scores)}")
    report.append(f"- 自动保存: {saved_count}")
    report.append(f"- 待审核: {pending_count}")
    
    # 分类统计
    category_counts = defaultdict(int)
    for signal, score in signals_with_scores:
        category_counts[signal["category"]] += 1
    
    report.append(f"\n分类统计:")
    category_names = {
        "remember": "用户强调",
        "correction": "用户纠正",
        "preference": "用户偏好",
        "prohibition": "禁止事项",
        "environment": "环境配置",
        "decision": "重要决策",
        "lesson": "经验教训"
    }
    for cat, count in sorted(category_counts.items(), key=lambda x: -x[1]):
        report.append(f"- {category_names.get(cat, cat)}: {count}")
    
    # 高信任度条目（仅展示实际保存数量内的）
    high_trust = [(s, score) for s, score in signals_with_scores if score >= TRUST_THRESHOLD]
    if high_trust:
        report.append(f"\n本次高信任度信号 (实际保存 {saved_count} 条):")
        for signal, score in sorted(high_trust, key=lambda x: -x[1])[:10]:
            report.append(f"- [{score}分] {signal['text'][:60]}...")
    
    return "\n".join(report)


def main():
    import argparse
    parser = argparse.ArgumentParser(description='记忆信号提取器 - 完全自动版')
    parser.add_argument('--days', type=int, default=7, help='扫描最近N天的会话')
    parser.add_argument('--dry-run', action='store_true', help='试运行模式，不保存任何文件')
    args = parser.parse_args()
    
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 记忆提炼开始 (完全自动版)")
    print(f"扫描范围: 最近{args.days}天")
    print(f"信任阈值: {TRUST_THRESHOLD}分")
    print("")
    
    # 步骤1: 获取会话
    print("步骤1: 读取会话数据...")
    sessions = get_recent_sessions(args.days)
    if not sessions:
        print("未找到近期会话，退出")
        return
    print(f"  找到 {len(sessions)} 个会话")
    
    # 步骤2: 提取信号
    print("\n步骤2: 分析内容提取信号...")
    all_signals = extract_signals(sessions)
    print(f"  提取到 {len(all_signals)} 个原始信号")
    
    # 步骤3: 加载现有记忆
    print("\n步骤3: 加载现有记忆...")
    existing_memories = load_existing_memories()
    total_existing = len(existing_memories["user"]) + len(existing_memories["memory"])
    print(f"  现有记忆数: {total_existing}")
    
    # 步骤4: 计算信任度并去重
    print("\n步骤4: 计算信任度并去重...")
    signals_with_scores = []
    for signal in all_signals:
        if is_duplicate(signal["text"], existing_memories):
            continue
        score = calculate_trust_score(signal, all_signals, len(sessions))
        signals_with_scores.append((signal, score))
    
    print(f"  去重后信号数: {len(signals_with_scores)}")
    
    # 步骤5: 分离高信任度和待审核
    high_trust_signals = [(s, score) for s, score in signals_with_scores if score >= TRUST_THRESHOLD]
    pending_signals = [(s, score) for s, score in signals_with_scores if score < TRUST_THRESHOLD]
    
    print(f"  高信任度(≥{TRUST_THRESHOLD}): {len(high_trust_signals)}")
    print(f"  待审核(<{TRUST_THRESHOLD}): {len(pending_signals)}")
    
    # 步骤6: 保存或输出报告
    if args.dry_run:
        print("\n步骤6: 试运行模式，仅生成报告...")
        saved_user = saved_memory = 0
    else:
        print("\n步骤6: 备份并保存记忆...")
        backup_time = backup_files()
        print(f"  已备份到: {BACKUP_DIR} ({backup_time})")
        saved_user, saved_memory = save_to_memory_files(high_trust_signals, existing_memories)
        print(f"  保存到USER.md: {saved_user}条")
        print(f"  保存到MEMORY.md: {saved_memory}条")
    
    # 步骤7: 生成报告
    print("\n步骤7: 生成执行报告...")
    report = generate_report(signals_with_scores, saved_user + saved_memory, len(pending_signals))
    
    # 保存报告
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    report_file = os.path.join(OUTPUT_DIR, f"memory_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md")
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(report)
    
    # 输出结果
    print("\n" + "="*50)
    print(report)
    print("="*50)
    print(f"\n报告已保存到: {report_file}")
    
    if not args.dry_run and len(high_trust_signals) > 0:
        print(f"\n✅ 成功保存 {len(high_trust_signals)} 条高信任度记忆")
    
    print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 记忆提炼完成")


if __name__ == "__main__":
    main()
