#!/usr/bin/env python3
"""
命理知识库日报生成器
扫描当日新增/变更内容，生成简明日志并推送到微信
"""

import os, json, datetime, glob, hashlib
from collections import defaultdict

KB_PATH = "E:/课程/命理知识库"
TODAY = datetime.date.today()
TODAY_STR = TODAY.strftime("%Y%m%d")
TODAY_LABEL = TODAY.strftime("%Y-%m-%d")
YESTERDAY_STR = (TODAY - datetime.timedelta(days=1)).strftime("%Y%m%d")

def fmt_size(n):
    if n < 1024:
        return f"{n}B"
    elif n < 1024*1024:
        return f"{n/1024:.1f}KB"
    else:
        return f"{n/1024/1024:.1f}MB"

def scan_today_changes():
    """扫描今日新增/变更的文件"""
    today_files = []
    today_bytes = 0
    change_log = defaultdict(list)
    
    # 统计全部md文件
    total_md = 0
    total_bytes = 0
    
    for root, dirs, files in os.walk(KB_PATH):
        # 跳过 macOS 隐藏目录
        dirs[:] = [d for d in dirs if not d.startswith('.')]
        for f in files:
            fp = os.path.join(root, f)
            try:
                mtime = os.path.getmtime(fp)
                fsize = os.path.getsize(fp)
            except:
                continue
            mdate = datetime.datetime.fromtimestamp(mtime).date()
            
            if f.endswith('.md'):
                total_md += 1
                total_bytes += fsize
            
            if mdate == TODAY:
                rel = os.path.relpath(fp, KB_PATH)
                ext = os.path.splitext(f)[1]
                today_files.append((rel, fsize, ext))
                today_bytes += fsize
                
                # 按目录分类
                parts = rel.split(os.sep)
                if len(parts) >= 2:
                    cat = parts[0]
                else:
                    cat = "根目录"
                
                change_log[cat].append({
                    'path': rel,
                    'size': fsize,
                    'ext': ext
                })
    
    return change_log, today_files, today_bytes, total_md, total_bytes


def check_collection_today():
    """检查今日采集情况"""
    coll_file = os.path.join(KB_PATH, "06_外部收集", f"收集_{TODAY_STR}.md")
    cache_dir = os.path.join(KB_PATH, "00_采集缓存")
    
    result = {"status": "未运行", "articles": 0, "sources": [], "cache_files": []}
    
    if os.path.exists(coll_file):
        with open(coll_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        has_content = len(content) > 100
        
        # 提取来源信息
        sources = []
        for line in content.split('\n'):
            line = line.strip()
            if line.startswith('来源:'):
                sources.append(line.replace('来源:', '').strip())
            elif line.startswith('关键词:'):
                result['keywords'] = line.replace('关键词:', '').strip()
        
        result['sources'] = sources
        result['status'] = "已完成采集" if has_content else "采集骨架（待补充）"
    
    # 检查缓存
    if os.path.isdir(cache_dir):
        for f in os.listdir(cache_dir):
            if TODAY_STR in f:
                fp = os.path.join(cache_dir, f)
                result['cache_files'].append(f"{f} ({fmt_size(os.path.getsize(fp))})")
    
    return result


def check_content_production():
    """检查今日内容产出"""
    produced = defaultdict(list)
    
    # 文案素材
    for subdir in ['guoxue', 'shorts', 'wechat']:
        basedir = os.path.join(KB_PATH, "01_文案素材", subdir)
        if os.path.isdir(basedir):
            for d in os.listdir(basedir):
                if TODAY_STR in d:
                    dirpath = os.path.join(basedir, d)
                    if os.path.isdir(dirpath):
                        files = []
                        for f in os.listdir(dirpath):
                            fp = os.path.join(dirpath, f)
                            if os.path.isfile(fp):
                                files.append(f"{f} ({fmt_size(os.path.getsize(fp))})")
                        produced[subdir].extend(files)
    
    return produced


def generate_report():
    """生成日报内容"""
    change_log, today_files, today_bytes, total_md, total_bytes = scan_today_changes()
    collection = check_collection_today()
    produced = check_content_production()
    
    lines = []
    lines.append(f"📊 命理知识库日报 · {TODAY_LABEL}")
    lines.append(f"━━━━━━━━━━━━━━━━━━")
    lines.append(f"")
    
    # 一、知识库总览
    lines.append(f"📁 知识库规模")
    lines.append(f"总文件: {total_md} 篇 / {fmt_size(total_bytes)}")
    lines.append(f"")
    
    # 二、今日更新
    if today_files:
        lines.append(f"📝 今日变更 ({len(today_files)} 项 / {fmt_size(today_bytes)})")
        for cat in sorted(change_log.keys()):
            items = change_log[cat]
            cat_name = {
                "06_外部收集": "📡 外部采集",
                "01_文案素材": "✍️ 文案素材",
                "00_索引备份": "🗂 索引备份",
                "00_采集缓存": "💾 采集缓存",
            }.get(cat, f"📂 {cat}")
            lines.append(f"  {cat_name} ({len(items)} 项)")
            for item in items[:5]:  # 最多显示5条
                lines.append(f"    · {item['path']} ({fmt_size(item['size'])})")
            if len(items) > 5:
                lines.append(f"    ... 还有 {len(items)-5} 项")
        lines.append(f"")
    else:
        lines.append(f"📝 今日变更: 无新增文件")
        lines.append(f"")
    
    # 三、采集状态
    lines.append(f"📡 外部采集")
    lines.append(f"  状态: {collection['status']}")
    if collection.get('sources'):
        lines.append(f"  来源: {' / '.join(collection['sources'])}")
    if collection.get('keywords'):
        lines.append(f"  关键词: {collection['keywords']}")
    if collection.get('cache_files'):
        lines.append(f"  缓存文件:")
        for cf in collection['cache_files']:
            lines.append(f"    · {cf}")
    lines.append(f"")
    
    # 四、内容产出
    has_production = any(v for v in produced.values())
    if has_production:
        lines.append(f"✍️ 今日内容产出")
        for k, v in produced.items():
            if v:
                label = {"guoxue": "国学日更", "shorts": "短视频", "wechat": "朋友圈"}.get(k, k)
                lines.append(f"  {label}: {len(v)} 篇")
                for item in v:
                    lines.append(f"    · {item}")
        lines.append(f"")
    
    # 五、近期趋势
    lines.append(f"📈 近期趋势")
    for offset in range(7):
        d = (TODAY - datetime.timedelta(days=offset)).strftime("%Y%m%d")
        coll_path = os.path.join(KB_PATH, "06_外部收集", f"收集_{d}.md")
        coll_has = os.path.exists(coll_path)
        day_label = (TODAY - datetime.timedelta(days=offset)).strftime("%m-%d")
        marker = "✅" if coll_has else "❌"
        lines.append(f"  {marker} {day_label} 采集{'' if coll_has else '未'}运行")
    
    # 六、总结
    lines.append(f"")
    lines.append(f"━━━━━━━━━━━━━━━━━━")
    
    if not today_files:
        summary = "今日知识库无新增内容，外部采集已生成骨架待补充数据。"
    elif len(today_files) <= 3:
        summary = f"今日小幅更新，共 {len(today_files)} 项文件变更。"
    else:
        summary = f"今日更新活跃，共 {len(today_files)} 项文件变更 ({fmt_size(today_bytes)})。"
    
    if collection['status'] == '已完成采集':
        summary += " 外部采集已完成。"
    elif collection['status'] == '采集骨架（待补充）':
        summary += " 外部采集骨架已生成，内容待补充。"
    
    lines.append(f"💡 {summary}")
    lines.append(f"")
    lines.append(f"— 自动生成 {TODAY_LABEL} {datetime.datetime.now().strftime('%H:%M')}")
    
    return "\n".join(lines), change_log


if __name__ == "__main__":
    report, changes = generate_report()
    
    print("=" * 60)
    print(report)
    print("=" * 60)
    
    # 输出详细变更JSON供调试
    # print("\n\n[DETAILED_CHANGES]")
    # print(json.dumps({k: [i['path'] for i in v] for k, v in changes.items()}, ensure_ascii=False, indent=2))
