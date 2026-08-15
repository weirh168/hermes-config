#!/usr/bin/env python3
"""
DeepSeek 命理案例采集器 v1
每天多批次提取真实可查的命理案例，去重灌入索引。

用法:
  python deepseek_collector.py --category guji --count 60
  python deepseek_collector.py --all              # 跑所有类别（每日总量约500条）

类别说明:
  guji       古籍经典（滴天髓/子平真诠/穷通宝鉴/渊海子平/三命通会）
  diwang     历史帝王（各朝皇帝/开国君主）
  mingren    历史名人（名臣/文人/艺术家/科学家）
  gongzhong  现当代公众人物（政要/企业家/明星/文化名人）
  fankui     网络反馈（命理论坛真实反馈案例）
  diancang   命理典籍珍藏（神峰通考/星平会海/栏江网等）
"""

import os, sys, re, json, time, hashlib
from datetime import datetime

SCRIPTS = "C:/Users/P15/AppData/Local/hermes/scripts"
INDEX_PATH = os.path.join(SCRIPTS, "case_index.json")
CONFIG_PATH = os.path.join(os.path.dirname(SCRIPTS), "profiles/mingli/config.yaml")

# API配置
API_URL = "https://api.deepseek.com/v1/chat/completions"
API_MODEL = "deepseek-v4-flash"  # DeepSeek V4 Flash (省成本)

TG = "[甲乙丙丁戊己庚辛壬癸]"
DZ = "[子丑寅卯辰巳午未申酉戌亥]"

# ===== 类别定义 =====
CATEGORIES = {
    "guji": {
        "name": "古籍经典案例",
        "prompt_template": """
你是一位精通八字命理的古籍研究专家。请从以下古籍中提取真实的命理案例（必须是古籍中真实记载的案例，不得虚构）：
- 《滴天髓》任铁樵评注本中的真实命例
- 《子平真诠》沈孝瞻原文中的命例
- 《穷通宝鉴》（栏江网）中的真实命例
- 《渊海子平》中的经典命例
- 《三命通会》中的命例（万民英所著）

要求：
1. 每个案例必须真实出自上述古籍，不得编造
2. 给出完整的四柱八字（年柱 月柱 日柱 时柱）
3. 标示出自哪本书、哪个章节/命例编号
4. 简要描述此人身份或命理特征

请输出 {count} 个案例，每个案例严格按照以下 JSON 格式：

{{"bazi": "甲子 丙寅 戊辰 庚申", "name": "刘×", "source": "滴天髓·何知章·例3", "note": "任铁樵评注中原例，富命"}}

直接输出JSON数组，不要其他文字。
"""
    },
    "diwang": {
        "name": "历史帝王名人",
        "prompt_template": """
你是一位历史学家，精通中国历代帝王将相的生辰八字。请根据确凿的历史记载，提取以下人物的真实八字：
- 中国历代皇帝（秦始皇至溥仪，有确切生年月的）
- 开国君主、重要王朝奠基人

要求：
1. 每个八字必须有可靠的历史文献依据（如《国史》《实录》《资治通鉴》等记载了生辰的）
2. 只收录有明确出生年月日时记载的历史人物，模糊不可考的不收录
3. 若时辰不详，标注"时缺"，不计入缺失统计
4. 必须可查证，不得编造

请输出 {count} 个案例，每个严格按照以下 JSON 格式：

{{"bazi": "庚戌 乙酉 甲辰 戊辰", "name": "朱元璋", "source": "明太祖实录·卷首", "note": "洪武皇帝，1328年生"}}

直接输出JSON数组，不要其他文字。
"""
    },
    "mingren": {
        "name": "历史名人",
        "prompt_template": """
你是一位研究中国历史人物生平的学者。请根据可靠史料，提取以下人物的生辰八字：
- 历代名臣将相（如诸葛亮、王安石、曾国藩、左宗棠等）
- 文学大家（如李白、杜甫、苏轼、曹雪芹等）
- 科学家/发明家（如张衡、沈括、李时珍等）
- 艺术家（如王羲之、吴道子、齐白石等）
- 宗教/哲学人物（如孔子、老子、慧能、朱熹等）

要求：
1. 每个八字必须有确切的出生年月日记录（正史、年谱、墓志铭等）
2. 时辰可考则列，不可考标注"时缺"
3. 必须可查证，不得编造
4. 优先收录有完整四柱的案例

请输出 {count} 个案例，每个严格按照以下 JSON 格式：

{{"bazi": "丙子 庚子 丙申 戊子", "name": "曾国藩", "source": "曾国藩年谱", "note": "晚清名臣，1811年生"}}

直接输出JSON数组，不要其他文字。
"""
    },
    "gongzhong": {
        "name": "现当代公众人物",
        "prompt_template": """
输出 {count} 个现当代知名人士的真实生辰八字JSON数组。

人物范围：政界（毛泽东/周恩来/邓小平等）、商界（李嘉诚/马云等）、文化界（鲁迅/金庸等）、演艺体育界（已有公开生日记录的名人）。

每个条目必须包含以下字段（字段名严格使用英文）：
- "bazi": 四柱八字，格式"甲子 乙丑 丙寅 丁卯"
- "name": 人物姓名
- "source": 出生信息来源（如"1900-01-01"）
- "note": 简短身份说明

示例：
[{{"bazi": "癸巳 甲寅 丁酉 甲辰", "name": "毛泽东", "source": "维基百科/1893-12-26", "note": "政治家"}}]

请确保每个八字都由真实干支组成，注意农历公历转换。
直接输出JSON数组，不要任何其他文字。
"""
    },
    "fankui": {
        "name": "网络真实反馈案例",
        "prompt_template": """
列出命理论坛和社交媒体上真实验证过的八字反馈案例。

来源包括：元亨利贞论坛、龙隐论坛、周易天地、百度贴吧、知乎命理板块等。
每个案例必须包含命主的真实反馈结果。

格式要求：每个条目输出为JSON对象，所有条目组成一个JSON数组。

示例：
[
  {{"bazi": "丙午 庚子 甲寅 乙丑", "name": "李×", "source": "元亨利贞/2018反馈帖", "note": "求测事业，反馈2019升职"}},
  {{"bazi": "己未 丙寅 壬申 戊申", "name": "王×", "source": "知乎命理专栏/2020", "note": "求测婚姻，反馈2021结婚"}}
]

请直接输出 {count} 个案例的JSON数组，不要输出任何其他文字。
"""
    },
    "diancang": {
        "name": "命理典籍珍藏案例",
        "prompt_template": """
你是一位命理典籍研究者。请从以下命理典籍中提取真实案例（非前述古籍重复）：
- 《神峰通考》张楠著——其中的真实命例
- 《星平会海》中的命例
- 《命理约言》陈素庵著——中的案例
- 《命理探源》袁树珊著——中的案例
- 《千里命稿》韦千里著——中的案例
- 《古今名人命鉴》中的案例
- 《子平真诠评注》徐乐吾评注中的案例
- 《滴天髓阐微》中的案例

要求：
1. 每个案例必须真实出自上述典籍
2. 标注原书名称和章节
3. 不可编造
4. 尽量收录有完整故事背景的案例

请输出 {count} 个案例，每个严格按照以下 JSON 格式：

{{"bazi": "壬申 壬子 丙午 乙未", "name": "张×", "source": "千里命稿·第八章·例5", "note": "韦千里原例，富商命"}}

直接输出JSON数组，不要其他文字。
"""
    }
}

# ===== 核心函数 =====

def load_env_key():
    """从 .hermes/.env 加载 DeepSeek API key"""
    env_path = "C:/Users/P15/AppData/Local/hermes/.env"
    try:
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if line.startswith("DEEPSEEK_API_KEY="):
                    key = line.split("=", 1)[1].strip().strip('"').strip("'")
                    if key:
                        return key
    except:
        pass
    return os.environ.get("DEEPSEEK_API_KEY", "")


def call_deepseek(prompt, max_tokens=16384, temperature=0.1):
    """调用 DeepSeek API"""
    api_key = load_env_key()
    if not api_key:
        print("❌ 未找到 DeepSeek API key")
        return ""

    import urllib.request

    payload = json.dumps({
        "model": API_MODEL,
        "messages": [
            {"role": "system", "content": "你是一个专业的八字命理研究助手。输出必须是严格的JSON格式，不得包含任何额外文字。"},
            {"role": "user", "content": prompt}
        ],
        "max_tokens": max_tokens,
        "temperature": temperature,
        "response_format": {"type": "json_object"}
    }).encode("utf-8")

    req = urllib.request.Request(API_URL, data=payload, method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("Authorization", f"Bearer {api_key}")

    try:
        resp = urllib.request.urlopen(req, timeout=300)
        raw = resp.read().decode("utf-8")
        result = json.loads(raw)
        content = result["choices"][0]["message"]["content"]
        return content.strip()
    except Exception as e:
        print(f"❌ API调用失败: {e}")
        return ""


def parse_response(content):
    """解析API返回的JSON案例列表"""
    # 尝试直接解析
    try:
        cases = json.loads(content)
        if isinstance(cases, list):
            return cases
    except:
        pass
    
    # 尝试从文本中提取JSON数组
    m = re.search(r'\[.*?\]', content, re.DOTALL)
    if m:
        try:
            cases = json.loads(m.group())
            if isinstance(cases, list):
                return cases
        except:
            pass
    
    # 尝试JSONL格式（每行一个JSON）
    cases = []
    for line in content.split("\n"):
        line = line.strip()
        if line.startswith("{"):
            try:
                cases.append(json.loads(line))
            except:
                pass
    
    return cases


def validate_bazi(bazi):
    """验证八字格式是否合法"""
    parts = bazi.split()
    if len(parts) != 4:
        return False
    TG_SET = set("甲乙丙丁戊己庚辛壬癸")
    DZ_SET = set("子丑寅卯辰巳午未申酉戌亥")
    for p in parts:
        if len(p) != 2:
            return False
        if p[0] not in TG_SET or p[1] not in DZ_SET:
            return False
    return True


def validate_case(case):
    """验证单个案例是否完整有效（含字段名归一化）"""
    if not isinstance(case, dict):
        return False, "非JSON对象"
    
    # 字段名归一化：处理 DeepSeek 用交替字段名的情况
    field_aliases = {
        "bazi": ["bazi", "四柱", "八字", "命盘", "四柱八字", "柱", "年柱月柱日柱时柱"],
        "name": ["name", "姓名", "名字", "人物", "名称", "命主"],
        "source": ["source", "来源", "出处", "典籍", "书目", "参考文献"],
    }
    
    for canonical, aliases in field_aliases.items():
        if canonical not in case or not case[canonical]:
            for alias in aliases:
                if alias in case and case[alias]:
                    case[canonical] = case[alias]
                    break
    
    bazi = case.get("bazi", "")
    # 清理空格
    bazi = bazi.strip().replace("　", " ")
    case["bazi"] = bazi
    
    if not validate_bazi(bazi):
        # 尝试从四柱分开的字段重建（年柱 月柱 日柱 时柱 分开存的情况）
        y = case.get("年柱", case.get("年", ""))
        m = case.get("月柱", case.get("月", ""))
        d = case.get("日柱", case.get("日", ""))
        h = case.get("时柱", case.get("时", ""))
        if y and m and d and h:
            bazi = f"{y[:2]} {m[:2]} {d[:2]} {h[:2]}"
            if validate_bazi(bazi):
                case["bazi"] = bazi
    
    if not validate_bazi(case["bazi"]):
        return False, f"八字格式无效: {case['bazi']}"
    name = case.get("name", "")
    if not name:
        return False, "缺少姓名"
    source_val = case.get("source", "")
    if not source_val:
        return False, "缺少来源"
    return True, "OK"


def load_existing_bazi():
    """加载已有索引中的八字集合"""
    try:
        idx = json.load(open(INDEX_PATH, encoding="utf-8"))
        return {e["bazi"] for e in idx if e.get("bazi")}
    except:
        return set()


def save_batch(cases, category):
    """保存一批已采集的案例到临时文件"""
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = f"E:/课程/命理知识库/00_采集缓存/ds_{category}_{ts}.json"
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(cases, f, ensure_ascii=False, indent=2)
    print(f"💾 已保存: {out_path} ({len(cases)}条)")
    return out_path


def merge_into_index():
    """将所有采集缓存合并到 case_index.json"""
    cache_dir = "E:/课程/命理知识库/00_采集缓存"
    if not os.path.isdir(cache_dir):
        print("❌ 采集缓存目录不存在")
        return False
    
    cache_files = sorted([
        f for f in os.listdir(cache_dir)
        if f.startswith("ds_") and f.endswith(".json")
    ])
    
    if not cache_files:
        print("⚠️ 没有待合并的缓存文件")
        return False
    
    # 加载已有索引
    existing = json.load(open(INDEX_PATH, encoding="utf-8"))
    existing_bazi = {e["bazi"]: e for e in existing if e.get("bazi")}
    
    all_new = []
    total_skipped = 0
    
    for fname in cache_files:
        fpath = os.path.join(cache_dir, fname)
        try:
            batch = json.load(open(fpath, encoding="utf-8"))
        except:
            print(f"  ⚠️ 无法解析: {fname}")
            continue
        
        for case in batch:
            bazi = case.get("bazi", "")
            if not bazi or bazi in existing_bazi:
                total_skipped += 1
                continue
            existing_bazi[bazi] = case
            all_new.append(case)
    
    if not all_new:
        print(f"⚠️ 无新增（已有索引{len(existing)}条，跳过{total_skipped}条重复）")
        return False
    
    # 重排ID并合并
    max_id = max((e.get("id", 0) for e in existing), default=0)
    new_entries = []
    for case in all_new:
        max_id += 1
        entry = {
            "id": max_id,
            "bazi": case.get("bazi", ""),
            "name": case.get("name", ""),
            "日主": case["bazi"].split()[2][0] if case.get("bazi") else "",
            "十神": "",
            "source": case.get("source", "DeepSeek采集"),
            "file": case.get("source", ""),
            "采集日期": datetime.now().strftime("%Y-%m-%d"),
        }
        new_entries.append(entry)
    
    existing.extend(new_entries)
    json.dump(existing, open(INDEX_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    
    print(f"\n✅ 合并完成:")
    print(f"  原有: {len(existing) - len(new_entries)} 条")
    print(f"  新增: {len(new_entries)} 条")
    print(f"  跳过重复: {total_skipped} 条")
    print(f"  现在总计: {len(existing)} 条")
    return True


def run_batch(category, count=60, retries=2):
    """运行单个批次的采集"""
    cat_info = CATEGORIES.get(category)
    if not cat_info:
        print(f"❌ 未知类别: {category}")
        return []
    
    print(f"\n{'='*60}")
    print(f"📥 [{datetime.now().strftime('%H:%M:%S')}] 采集: {cat_info['name']}")
    print(f"{'='*60}")
    
    prompt = cat_info["prompt_template"].format(count=count)
    existing_bazi = load_existing_bazi()
    print(f"  已有索引: {len(existing_bazi)} 条八字")
    
    # 重试机制
    all_valid = []
    for attempt in range(retries + 1):
        if attempt > 0:
            print(f"  第{attempt}次重试...")
            time.sleep(3)
        
        content = call_deepseek(prompt)
        if not content:
            continue
        
        raw_cases = parse_response(content)
        print(f"  API返回: {len(raw_cases)} 条原始数据")
        
        # 验证
        valid = []
        skipped_bad = 0
        skipped_dup = 0
        for c in raw_cases:
            ok, msg = validate_case(c)
            if not ok:
                skipped_bad += 1
                continue
            bazi = c["bazi"]
            if bazi in existing_bazi:
                skipped_dup += 1
                continue
            if bazi in {v["bazi"] for v in valid}:
                skipped_dup += 1
                continue
            valid.append(c)
            existing_bazi.add(bazi)
        
        all_valid.extend(valid)
        print(f"  有效: {len(valid)} | 格式不符: {skipped_bad} | 已存在: {skipped_dup}")
        
        # 如果够了，停止
        if len(all_valid) >= count:
            break
    
    if all_valid:
        save_batch(all_valid, category)
    
    print(f"  → 本批次共采集: {len(all_valid)} 条")
    return all_valid


def run_all():
    """运行所有类别（每日总量约500条）"""
    # 各批次分配数量（总量约500）
    batches = {
        "guji": 60,        # 古籍案例
        "diancang": 60,    # 典籍珍藏
        "diwang": 50,      # 历史帝王
        "mingren": 80,     # 历史名人
        "gongzhong": 80,   # 现当代公众人物
        "fankui": 70,      # 网络反馈
    }
    
    total = 0
    for cat, cnt in batches.items():
        cases = run_batch(cat, count=cnt)
        total += len(cases)
        # API限流：批次间间隔5秒
        time.sleep(5)
    
    print(f"\n{'='*60}")
    print(f"📊 今日采集总计: {total} 条")
    print(f"{'='*60}")
    
    # 合并
    if total > 0:
        merge_into_index()
    
    return total


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    
    # --all: 跑所有类别
    if sys.argv[1] == "--all":
        run_all()
        return
    
    # --category X --count N: 指定类别
    if sys.argv[1] == "--category":
        category = sys.argv[2] if len(sys.argv) > 2 else ""
        count = 60
        if "--count" in sys.argv:
            idx = sys.argv.index("--count")
            if idx + 1 < len(sys.argv):
                try:
                    count = int(sys.argv[idx + 1])
                except:
                    pass
        run_batch(category, count=count)
        return
    
    # --merge: 合并缓存到索引
    if sys.argv[1] == "--merge":
        merge_into_index()
        return
    
    # --list-categories: 列出可用类别
    if sys.argv[1] == "--list-categories":
        print("可用采集类别:\n")
        for key, info in CATEGORIES.items():
            print(f"  {key:<15} {info['name']}")
        return
    
    print(__doc__)


if __name__ == "__main__":
    main()
