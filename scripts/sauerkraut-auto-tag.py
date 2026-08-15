#!/usr/bin/env python3
"""
酸菜知识库自动标签 — Cron 19:00
扫描当日新增/更新的文件，自动打标签，更新标签索引
"""
import os, re, json, glob
from datetime import datetime
from collections import defaultdict, Counter

KB_DIR = "E:/课程/知识库"
INDEX_FILE = f"{KB_DIR}/标签索引.json"
today = datetime.now().strftime("%Y-%m-%d")

# 标签规则：关键词 -> 标签
TAG_RULES = {
    # 产品
    "丰润一品": ["产品", "品牌"],
    "零添加": ["产品", "卖点"],
    "可溯源": ["产品", "安全"],
    "传统工艺": ["产品", "工艺"],
    "自然发酵": ["产品", "工艺"],
    # 竞品
    "六必居": ["竞品", "六必居"],
    "吉香居": ["竞品", "吉香居"],
    "榆园": ["竞品", "榆园"],
    "饭扫光": ["竞品", "饭扫光"],
    "北大荒": ["竞品", "北大荒"],
    # 品类
    "酸菜": ["品类"],
    "泡菜": ["品类"],
    "酱菜": ["品类"],
    "酸菜鱼": ["品类", "菜品"],
    # 场景
    "食谱": ["内容类型", "食谱"],
    "教程": ["内容类型", "教程"],
    "种草": ["内容类型", "种草"],
    "厨房": ["场景", "家庭"],
    "餐厅": ["场景", "餐饮"],
    # 营销
    "标题": ["文案", "标题库"],
    "话术": ["文案", "话术库"],
    "脚本": ["内容类型", "视频脚本"],
    "抖音": ["平台", "抖音"],
    "快手": ["平台", "快手"],
    "小红书": ["平台", "小红书"],
    "公众号": ["平台", "公众号"],
    "知乎": ["平台", "知乎"],
    "视频号": ["平台", "视频号"],
    "头条": ["平台", "头条"],
    # 时间
    today[:7]: ["日期", today[:7]],
}

def extract_tags(text, filename=""):
    """从文本和文件名提取标签"""
    tags = set()
    text_lower = text.lower() + filename.lower()
    for keyword, tag_list in TAG_RULES.items():
        if keyword.lower() in text_lower:
            tags.update(tag_list)
    return sorted(tags)


def get_date_from_filename(fname):
    """从文件名提取日期"""
    m = re.search(r'(\d{4}-\d{2}-\d{2})', fname)
    return m.group(1) if m else today


def scan_kb_dir():
    """扫描知识库，构建标签索引"""
    index = defaultdict(lambda: {"tags": [], "files": [], "last_updated": today})
    
    md_files = glob.glob(f"{KB_DIR}/**/*.md", recursive=True)
    # 03_素材库 的 .json 素材同样入库（BGM/分镜/金句/钩子模板）
    md_files += glob.glob(f"{KB_DIR}/03_素材库/*.json")
    
    for fp in md_files:
        rel_path = os.path.relpath(fp, KB_DIR)
        fname = os.path.basename(fp)
        
        try:
            with open(fp, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()[:5000]
        except:
            continue
        
        tags = extract_tags(content, fname)
        file_date = get_date_from_filename(fname)
        
        # 03_素材库 .json 素材与同名 .md 标签对偶，避免关键词覆盖不全
        if fp.endswith(".json") and fp.startswith(f"{KB_DIR}/03_素材库/"):
            base = os.path.basename(fp).replace(".json", "")
            pair_tags = {
                "BGM推荐": ["视频脚本", "教程"],
                "分镜模板": ["视频脚本", "教程"],
                "金句库": ["话术库", "卖点", "种草"],
                "钩子模板": ["话术库", "标题库", "卖点"],
            }.get(base, [])
            pair_tags.append(today[:7])  # 素材json无日期字段，补当月标签
            tags = sorted(set(tags) | set(pair_tags))
        
        for tag in tags:
            if tag in ("产品", "竞品", "品类", "内容类型", "场景", "文案", "平台", "日期"):
                continue
            
            primary_tag = tag if "_" not in tag else tag
            index[primary_tag]["tags"] = list(set(index[primary_tag]["tags"] + tags))
            if rel_path not in index[primary_tag]["files"]:
                index[primary_tag]["files"].append(rel_path)
    
    return index


def build_markdown_index(index):
    """生成可读的标签索引 MD"""
    md = f"# 知识库标签索引 · 更新于 {today}\n\n"
    md += "> 自动生成，按标签归类\n\n---\n\n"
    
    for tag in sorted(index.keys()):
        info = index[tag]
        file_count = len(info["files"])
        tag_list = ", ".join(info["tags"][:10])
        md += f"## {tag}\n\n"
        md += f"- **标签**: {tag_list}\n"
        md += f"- **文件数**: {file_count}\n\n"
        
        for f in info["files"][:20]:
            md += f"  - {f}\n"
        if file_count > 20:
            md += f"  - ... 还有 {file_count - 20} 个\n"
        md += "\n"
    
    md += "---\n*自动生成于 " + datetime.now().strftime("%Y-%m-%d %H:%M") + "*"
    return md


if __name__ == "__main__":
    print(f"🏷️ 知识库自动标签 | {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"   扫描目录: {KB_DIR}")
    
    index = scan_kb_dir()
    
    # 保存 JSON（每个标签桶按文件修改时间倒序截断50，保证新文件不被挤出）
    json_output = {}
    for k, v in index.items():
        files = sorted(v["files"], key=lambda rp: os.path.getmtime(f"{KB_DIR}/{rp}"), reverse=True)
        json_output[k] = {
            "tags": v["tags"],
            "files": files[:50],
            "last_updated": v["last_updated"]
        }
    
    with open(INDEX_FILE, "w", encoding="utf-8") as f:
        json.dump(json_output, f, ensure_ascii=False, indent=2)
    print(f"   ✅ JSON 标签索引: {INDEX_FILE}")
    
    # 保存 MD（非关键，失败不影响 JSON）
    md_file = INDEX_FILE.replace(".json", ".md")
    try:
        md_content = build_markdown_index(index)
        with open(md_file, "w", encoding="utf-8") as f:
            f.write(md_content)
        print(f"   ✅ MD 标签索引: {md_file}")
    except PermissionError:
        print(f"   ⚠️ MD 标签索引写入失败（权限不足）: {md_file}")
    except Exception as e:
        print(f"   ⚠️ MD 标签索引写入失败: {e}")
    
    total_tags = len(index)
    total_files = sum(len(v["files"]) for v in index.values())
    print(f"   📊 统计: {total_tags} 个标签, {total_files} 次文件关联")
    print(f"===OUTPUT==={INDEX_FILE}")
    print(f"===OUTPUT_MD==={md_file}")
    print("✅ 自动标签完成")
