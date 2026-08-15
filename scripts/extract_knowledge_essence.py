#!/usr/bin/env python3
"""从所有已提取的课程文案中提取精华知识点
输出: E:/课程/国学风水知识库/知识精华/
"""
import os, json, re, glob
from collections import defaultdict

TRANSCRIPTS_DIR = "E:/课程/国学风水知识库/课程文字"
OUTPUT_DIR = "E:/课程/国学风水知识库/知识精华"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# 知识分类
CATEGORIES = {
    "寻龙/龙脉": ["龙", "脉", "祖宗山", "少祖", "父母山", "干龙", "枝龙", "星体"],
    "点穴": ["穴", "点穴", "穴位", "窝钳乳突", "太极", "晕"],
    "水法": ["水", "水法", "来水", "去水", "水口", "城门", "放水"],
    "砂法": ["砂", "案山", "朝山", "青龙", "白虎", "朱雀", "玄武"],
    "理气/八宅": ["八宅", "理气", "九星", "翻卦", "游年", "大游年"],
    "形峦/形势": ["形", "势", "形势", "峦头", "喝形", "五星"],
    "日课/择日": ["日课", "择日", "选时", "择吉"],
    "阴宅/葬法": ["葬", "阴宅", "倒杖", "十二倒杖", "二十四葬法"],
    "阳宅": ["阳宅", "办公室", "店铺", "住宅", "选房", "开门"],
    "罗盘/工具": ["罗盘", "指南针", "分金", "穿山"],
    "案例/实勘": ["案例", "实勘", "实例", "考察", "遊记"],
}

def extract_timestamp(line):
    m = re.match(r'\[([\d.]+)s?-?([\d.]*)\]', line)
    return m.group(1) if m else ""

def clean_text(text):
    text = re.sub(r'\[[\d.]+\-?[\d.]*s?\]', '', text).strip()
    text = re.sub(r'```', '', text).strip()
    return text

def classify(text):
    """按关键词分类"""
    scores = {}
    for cat, keywords in CATEGORIES.items():
        score = sum(1 for kw in keywords if kw in text)
        if score > 0:
            scores[cat] = score
    return sorted(scores.items(), key=lambda x: -x[1])[:3]

def extract_golden_phrases(text):
    """提取金句（简短有力的核心论断）"""
    phrases = []
    for line in text.split('\n'):
        line = line.strip()
        if not line or line.startswith('#') or line.startswith('[') or line.startswith('```'):
            continue
        # 判断是否为论断性语句
        if any(kw in line for kw in ['就是', '必须', '一定', '不能', '不可', '切忌', '主', '凶', '吉', '要诀', '秘诀', '关键']):
            if 10 < len(line) < 200:
                phrases.append(line)
    return phrases[:10]

def extract_cases(text):
    """提取案例"""
    cases = []
    lines = text.split('\n')
    for i, line in enumerate(lines):
        if any(kw in line for kw in ['案例', '例子', '例如', '比如', '实战', '实勘', '我们看']):
            case_text = line
            # 获取后续行
            for j in range(i+1, min(i+5, len(lines))):
                l = lines[j].strip()
                if l and not l.startswith('[') and not l.startswith('```'):
                    case_text += ' ' + clean_text(l)
            cases.append(case_text[:300])
    return cases[:5]

def extract_techniques(text):
    """提取技法/实操步骤"""
    techniques = []
    lines = text.split('\n')
    for line in lines:
        line = line.strip()
        if any(kw in line for kw in ['步骤', '方法', '做法', '操作', '技巧', '如何使用', '先...后']):
            techniques.append(clean_text(line)[:200])
    return techniques[:5]

def main():
    all_data = defaultdict(list)
    
    for course_dir in sorted(os.listdir(TRANSCRIPTS_DIR)):
        dir_path = os.path.join(TRANSCRIPTS_DIR, course_dir)
        if not os.path.isdir(dir_path):
            continue
        
        print(f"处理: {course_dir}")
        course_data = {
            "课程": course_dir,
            "金句": [],
            "案例": [],
            "技法": [],
            "知识点": defaultdict(list),
        }
        
        txt_files = sorted(glob.glob(os.path.join(dir_path, "*.txt")))
        for fp in txt_files:
            with open(fp, 'r', encoding='utf-8', errors='ignore') as f:
                text = f.read()
            
            # 提取
            course_data["金句"].extend(extract_golden_phrases(text))
            course_data["案例"].extend(extract_cases(text))
            course_data["技法"].extend(extract_techniques(text))
            
            # 按分类
            cats = classify(text)
            for cat, score in cats:
                course_data["知识点"][cat].append(fp)
        
        # 只保留非空
        out = {
            "课程": course_dir,
            "文件数": len(txt_files),
        }
        if course_data["金句"]:
            out["金句"] = course_data["金句"][:20]  # 限制数量
        if course_data["案例"]:
            out["案例"] = course_data["案例"][:10]
        if course_data["技法"]:
            out["技法"] = course_data["技法"][:10]
        if course_data["知识点"]:
            out["知识点"] = {k: len(v) for k, v in course_data["知识点"].items()}
        
        # 写单个课程文件
        with open(os.path.join(OUTPUT_DIR, f"{course_dir}.json"), 'w', encoding='utf-8') as f:
            json.dump(out, f, ensure_ascii=False, indent=2)
        
        # 汇总
        for k, v in course_data["知识点"].items():
            all_data[k].extend(v)
        for p in course_data["金句"]:
            all_data["__金句__"].append({"课程": course_dir, "内容": p})
        for c in course_data["案例"]:
            all_data["__案例__"].append({"课程": course_dir, "内容": c})
    
    # 写汇总
    summary = {
        "总课程": len([d for d in os.listdir(TRANSCRIPTS_DIR) if os.path.isdir(os.path.join(TRANSCRIPTS_DIR, d))]),
        "各分类篇数": {k: len(v) for k, v in all_data.items() if not k.startswith("__")},
        "金句总数": len(all_data.get("__金句__", [])),
        "案例总数": len(all_data.get("__案例__", [])),
    }
    with open(os.path.join(OUTPUT_DIR, "_汇总.json"), 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    
    # 写金句合集
    with open(os.path.join(OUTPUT_DIR, "_金句合集.md"), 'w', encoding='utf-8') as f:
        f.write("# 风水金句合集\n\n")
        for item in all_data.get("__金句__", []):
            f.write(f"## {item['课程']}\n\n")
            f.write(f"{item['内容']}\n\n")
    
    print(f"\n完成！输出目录: {OUTPUT_DIR}")
    print(json.dumps(summary, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
