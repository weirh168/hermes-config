#!/usr/bin/env python3
"""
酸菜素材库自动采集 — Cron 13:00
从每日生成内容 + 竞品分析 + 视频拆解中提炼素材精华
输出到 03_素材库/（金句库/钩子模板/BGM推荐/分镜模板）
"""
import os, re, glob, json
from datetime import datetime
from collections import defaultdict, Counter

KB_DIR = "E:/课程/知识库/03_素材库"
DAILY_DIR = "E:/课程/每日内容"
today = datetime.now().strftime("%Y-%m-%d")

os.makedirs(KB_DIR, exist_ok=True)

# ── 加载已有的素材库（如果存在）──
def load_json(path):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# ════════════════════════════════════════
# 1. 金句提取
# ════════════════════════════════════════
def extract_golden_phrases(text, source=""):
    """提取金句特征：感叹句/对比句/排比句/总结句"""
    phrases = []
    lines = text.split('\n')
    
    for line in lines:
        line = line.strip()
        if len(line) < 10 or len(line) > 80:
            continue
        
        # 金句特征检查
        score = 0
        # 感叹号
        if '！' in line or '!' in line:
            score += 2
        # 对比结构（不是...而是/与其...不如）
        if re.search(r'不是.*而是|与其.*不如|虽然.*但是|宁可.*也不', line):
            score += 3
        # 排比/重复
        if re.search(r'[，,].*[，,].*', line) and len(set(line)) < len(line) * 0.7:
            score += 2
        # 金句常用词
        if re.search(r'安心|安全|传统|匠心|品质|健康|好吃|地道|真心|值得|经典', line):
            score += 2
        # 数字开头
        if re.match(r'^\d+', line):
            score += 1
        # 短句（12字以内，可能是个好金句）
        if len(line) <= 15 and '。' not in line:
            score += 1
        
        if score >= 4 and not line.startswith('#'):
            phrases.append({
                "text": line[:80],
                "score": score,
                "source": source,
                "date": today,
            })
    
    return phrases


# ════════════════════════════════════════
# 2. 钩子模板提取
# ════════════════════════════════════════
def extract_hooks(text, source=""):
    """提取钩子式开头"""
    hooks = []
    lines = text.split('\n')
    
    hook_patterns = [
        (r'^(为什么|怎么|如何|怎样)', "疑问钩"),
        (r'^(千万别|不要再|别再|别傻了)', "警示钩"),
        (r'^\d', "数字钩"),
        (r'^(99%|90%|80%|大多数人|很多人)', "反常识钩"),
        (r'^(我|我们|这家店|这个品牌)', "故事钩"),
        (r'^(原来|终于|才发现)', "揭秘钩"),
        (r'^(一招|一个方法|一个技巧|学会这)', "实用钩"),
        (r'^(后悔|可惜|遗憾)', "遗憾钩"),
    ]
    
    for line in lines:
        line = line.strip()
        if len(line) < 8 or len(line) > 60:
            continue
        
        for pattern, hook_type in hook_patterns:
            if re.match(pattern, line):
                # 必须是文件的前半部分（钩子通常在开头）
                hooks.append({
                    "text": line[:60],
                    "type": hook_type,
                    "source": source,
                    "date": today,
                })
                break
    
    return hooks


# ════════════════════════════════════════
# 3. BGM提取
# ════════════════════════════════════════
def extract_bgm(text, source=""):
    """提取BGM/音乐相关描述"""
    bgms = []
    bgm_keywords = ['BGM', '音乐', '配乐', '音效', '背景音', '节奏', '旋律']
    
    for line in text.split('\n'):
        line_lower = line.lower()
        if any(kw in line_lower for kw in bgm_keywords) and len(line) < 80:
            bgms.append({
                "text": line.strip()[:80],
                "source": source,
                "date": today,
            })
    
    return bgms


# ════════════════════════════════════════
# 4. 分镜/拍摄手法提取
# ════════════════════════════════════════
def extract_storyboard(text, source=""):
    """提取分镜描述或拍摄手法"""
    boards = []
    
    # 镜头描述特征
    patterns = [
        r'(画面|镜头|拍摄|构图|运镜|视角|特写|近景|中景|远景|俯拍|仰拍)[^。\n]{5,50}',
        r'(分镜|场景|镜头切换|转场)[^。\n]{5,50}',
        r'(灯光|色调|色彩|滤镜|打光)[^。\n]{5,50}',
        r'(口播|旁白|字幕|配音)[^。\n]{5,50}',
    ]
    
    for pattern in patterns:
        matches = re.findall(pattern, text)
        for m in matches[:3]:
            boards.append({
                "text": m.strip()[:80],
                "source": source,
                "date": today,
            })
    
    return boards


# ════════════════════════════════════════
# 主流程：扫描内容并提取素材
# ════════════════════════════════════════
golden_phrases = []
hooks = []
bgms = []
storyboards = []

# ── 扫描每日内容 ──
daily_paths = []
for i in range(3):  # 最近3天
    from datetime import timedelta
    d = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
    dp = f"{DAILY_DIR}/{d}"
    if os.path.isdir(dp):
        daily_paths.extend(glob.glob(f"{dp}/*.md"))

print(f"📦 素材库采集 | {today}")
print(f"   扫描每日内容: {len(daily_paths)}个文件")

for fp in daily_paths:
    try:
        with open(fp, "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()
        fname = os.path.basename(fp)
        
        golden_phrases.extend(extract_golden_phrases(text, fname))
        hooks.extend(extract_hooks(text, fname))
        bgms.extend(extract_bgm(text, fname))
        storyboards.extend(extract_storyboard(text, fname))
    except:
        pass

# ── 扫描竞品文案 ──
comp_dir = "E:/课程/知识库/01_爆款文案"
if os.path.isdir(comp_dir):
    comp_files = glob.glob(f"{comp_dir}/*.md")
    print(f"   扫描竞品文案: {len(comp_files)}个文件")
    for fp in comp_files:
        try:
            with open(fp, "r", encoding="utf-8", errors="ignore") as f:
                text = f.read()
            fname = os.path.basename(fp)
            golden_phrases.extend(extract_golden_phrases(text, fname))
            hooks.extend(extract_hooks(text, fname))
        except:
            pass

# ── 扫描视频拆解 ──
video_dir = "E:/课程/知识库/07_视频素材灵感"
if os.path.isdir(video_dir):
    video_files = sorted(glob.glob(f"{video_dir}/*.md"), reverse=True)[:5]
    print(f"   扫描视频灵感: {len(video_files)}个文件")
    for fp in video_files:
        try:
            with open(fp, "r", encoding="utf-8", errors="ignore") as f:
                text = f.read()
            fname = os.path.basename(fp)
            bgms.extend(extract_bgm(text, fname))
            storyboards.extend(extract_storyboard(text, fname))
            hooks.extend(extract_hooks(text, fname))
        except:
            pass

print(f"\n   提取结果:")
print(f"   金句: {len(golden_phrases)}条")
print(f"   钩子: {len(hooks)}条")
print(f"   BGM: {len(bgms)}条")
print(f"   分镜: {len(storyboards)}条")

# ════════════════════════════════════════
# 写入素材库
# ════════════════════════════════════════

# -- 金句库 --
phrases_path = f"{KB_DIR}/金句库.json"
existing_phrases = load_json(phrases_path)
# 去重+追加
existing_texts = {p["text"] for p in existing_phrases.get("items", [])}
new_phrases = [p for p in golden_phrases if p["text"] not in existing_texts]
all_phrases = existing_phrases.get("items", []) + new_phrases
# 只保留最近500条
all_phrases = sorted(all_phrases, key=lambda x: x["score"], reverse=True)[:500]
save_json(phrases_path, {"count": len(all_phrases), "items": all_phrases})

# 生成MD版
phrases_md = f"# 金句库 · 更新于 {today}\n\n"
phrases_md += f"> 共 {len(all_phrases)} 条，新增 {len(new_phrases)} 条\n\n---\n\n"
for p in all_phrases[:50]:  # MD只展示前50条
    stars = "⭐" * min(5, p["score"] // 2 + 1)
    phrases_md += f"- {stars} {p['text']}  \n  _来源: {p['source']} | {p['date']}_\n\n"
with open(f"{KB_DIR}/金句库.md", "w", encoding="utf-8") as f:
    f.write(phrases_md)

# -- 钩子模板 --
hooks_path = f"{KB_DIR}/钩子模板.json"
existing_hooks = load_json(hooks_path)
existing_hook_texts = {h["text"] for h in existing_hooks.get("items", [])}
new_hooks = [h for h in hooks if h["text"] not in existing_hook_texts]
all_hooks = existing_hooks.get("items", []) + new_hooks
all_hooks = all_hooks[:300]
save_json(hooks_path, {"count": len(all_hooks), "items": all_hooks})

# 按类型分组生成MD
hooks_by_type = defaultdict(list)
for h in all_hooks:
    hooks_by_type[h["type"]].append(h)
hooks_md = f"# 钩子模板库 · 更新于 {today}\n\n"
hooks_md += f"> 共 {len(all_hooks)} 条，新增 {len(new_hooks)} 条\n\n---\n\n"
for htype, items in sorted(hooks_by_type.items()):
    hooks_md += f"## {htype}\n\n"
    for h in items[:15]:
        hooks_md += f"- 「{h['text']}」  \n  _来源: {h['source']} | {h['date']}_\n\n"
    if len(items) > 15:
        hooks_md += f"- ... 还有 {len(items)-15} 条\n\n"
with open(f"{KB_DIR}/钩子模板.md", "w", encoding="utf-8") as f:
    f.write(hooks_md)

# -- BGM推荐 --
bgms_path = f"{KB_DIR}/BGM推荐.json"
existing_bgms = load_json(bgms_path)
existing_bgm_texts = {b["text"] for b in existing_bgms.get("items", [])}
new_bgms = [b for b in bgms if b["text"] not in existing_bgm_texts]
all_bgms = existing_bgms.get("items", []) + new_bgms
all_bgms = all_bgms[:200]
save_json(bgms_path, {"count": len(all_bgms), "items": all_bgms})

bgms_md = f"# BGM推荐库 · 更新于 {today}\n\n"
bgms_md += f"> 共 {len(all_bgms)} 条，新增 {len(new_bgms)} 条\n\n---\n\n"
for b in all_bgms[:30]:
    bgms_md += f"- {b['text']}  \n  _来源: {b['source']} | {b['date']}_\n\n"
with open(f"{KB_DIR}/BGM推荐.md", "w", encoding="utf-8") as f:
    f.write(bgms_md)

# -- 分镜模板 --
boards_path = f"{KB_DIR}/分镜模板.json"
existing_boards = load_json(boards_path)
existing_board_texts = {b["text"] for b in existing_boards.get("items", [])}
new_boards = [b for b in storyboards if b["text"] not in existing_board_texts]
all_boards = existing_boards.get("items", []) + new_boards
all_boards = all_boards[:200]
save_json(boards_path, {"count": len(all_boards), "items": all_boards})

boards_md = f"# 分镜/拍摄手法模板 · 更新于 {today}\n\n"
boards_md += f"> 共 {len(all_boards)} 条，新增 {len(new_boards)} 条\n\n---\n\n"
for b in all_boards[:30]:
    boards_md += f"- {b['text']}  \n  _来源: {b['source']} | {b['date']}_\n\n"
with open(f"{KB_DIR}/分镜模板.md", "w", encoding="utf-8") as f:
    f.write(boards_md)

print(f"\n✅ 素材库已更新")
print(f"   金句库: {len(all_phrases)}条(+{len(new_phrases)})")
print(f"   钩子模板: {len(all_hooks)}条(+{len(new_hooks)})")
print(f"   BGM推荐: {len(all_bgms)}条(+{len(new_bgms)})")
print(f"   分镜模板: {len(all_boards)}条(+{len(new_boards)})")
print(f"===OUTPUT==={KB_DIR}")

# 微信推送
import subprocess as _sp
_sp.run(["python3", "C:/Users/P15/AppData/Local/hermes/scripts/sauerkraut-wechat-push.py",
         "--subject", f"🎨 素材库已更新 · {today}",
         f"金句+{len(new_phrases)} 钩子+{len(new_hooks)} BGM+{len(new_bgms)} 分镜+{len(new_boards)}"],
        timeout=120, capture_output=True)
