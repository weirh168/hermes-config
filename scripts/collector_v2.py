#!/usr/bin/env python3
"""
高产命理案例采集器 v2 — 专攻新案例，防止虚构和重复

策略:
  1. 取消 json_object 强制格式，用自然语言prompt引导
  2. 提供已收录八字清单让API避重
  3. temperature 0.5 增加多样性
  4. 只扫高产类别 + 新增民国/港台命书来源
"""
import os, sys, re, json, time, hashlib, urllib.request
from datetime import datetime

SCRIPTS = "C:/Users/P15/AppData/Local/hermes/scripts"
INDEX_PATH = os.path.join(SCRIPTS, "case_index.json")
CACHE_DIR = "E:/课程/命理知识库/00_采集缓存"
API_KEY_FILE = "C:/Users/P15/AppData/Local/hermes/.env"
API_URL = "https://api.deepseek.com/v1/chat/completions"
API_MODEL = "deepseek-chat"

def get_api_key():
    try:
        with open(API_KEY_FILE) as f:
            for line in f:
                if line.startswith("DEEPSEEK_API_KEY="):
                    return line.split("=", 1)[1].strip().strip('"\'')
    except: pass
    return os.environ.get("DEEPSEEK_API_KEY", "")

def call_deepseek(prompt, temp=0.5, max_tok=8192):
    key = get_api_key()
    if not key:
        print("❌ 无API key"); return ""
    payload = json.dumps({
        "model": API_MODEL,
        "messages": [
            {"role": "system", "content": "你是命理古籍研究专家。请严格按照要求的JSON格式输出案例，不得包含其他文字。"},
            {"role": "user", "content": prompt}
        ],
        "max_tokens": max_tok,
        "temperature": temp,
    }).encode("utf-8")
    req = urllib.request.Request(API_URL, data=payload, method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("Authorization", f"Bearer {key}")
    try:
        resp = urllib.request.urlopen(req, timeout=120)
        result = json.loads(resp.read().decode("utf-8"))
        return result["choices"][0]["message"]["content"].strip()
    except Exception as e:
        print(f"  ❌ API: {e}")
        return ""

def parse_json_array(text):
    """从文本中提取JSON数组，兼容各种包裹格式"""
    # 直接解析
    try:
        d = json.loads(text)
        if isinstance(d, list): return d
        # 如果是个对象，找里面第一个list值
        if isinstance(d, dict):
            for v in d.values():
                if isinstance(v, list): return v
    except: pass
    # 正则提取
    m = re.search(r'\[[\s\S]*?\]', text)
    if m:
        try:
            return json.loads(m.group())
        except: pass
    return []

def load_existing_bazi_set():
    try:
        idx = json.load(open(INDEX_PATH, encoding="utf-8"))
        return {e["bazi"] for e in idx if e.get("bazi")}
    except:
        return set()

def save_batch(cases, tag):
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = f"{CACHE_DIR}/v2_{tag}_{ts}.json"
    os.makedirs(CACHE_DIR, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cases, f, ensure_ascii=False, indent=2)
    print(f"  💾 {path} ({len(cases)}条)")
    return path

# ===== 高产类别定义 v2 =====
PROMPTS = {
    # ── 分类1: 现当代政商名人（覆盖面广，可查证）──
    "mingren_a": {
        "name": "现当代政商文化名人",
        "sources": "政界(罗斯福/丘吉尔/斯大林等)、科技界(爱因斯坦/牛顿/图灵等)、商界(洛克菲勒/福特/巴菲特等)、文化界(海明威/毕加索/卓别林等)、诺贝尔奖得主、各国总统总理",
        "count": 100,
    },
    "mingren_b": {
        "name": "中国近现代名人",
        "sources": "政治(孙中山/蒋介石/张学良等)、文化(鲁迅/老舍/巴金等)、科学(钱学森/华罗庚/竺可桢等)、艺术(梅兰芳/徐悲鸿/张大千等)、实业(张謇/荣宗敬/卢作孚等)",
        "count": 100,
    },
    "mingren_c": {
        "name": "全球企业家与富豪",
        "sources": "福布斯富豪榜、科技创业者、投资家、实业家、家族企业传承人",
        "count": 80,
    },
    # ── 分类2: 民国命理书案例 ──
    "minguo": {
        "name": "民国命理书记载案例",
        "sources": "《古今名人命鉴》(尤达人/张云溪)、《人鉴·命理存验》(林庚白)、《命理用神精华》(王心田)、《命理索隐》(袁树珊)、《子平实验录》(韦千里)、《命理寻源》(徐乐吾)、《滴天髓辑要》(任铁樵各评注本差异案例)",
        "count": 80,
    },
    # ── 分类3: 港台命理书案例 ──
    "gangtai": {
        "name": "港台命理典籍",
        "sources": "《八字推算方法》(梁湘润)、《子平真诠今注》(吴俊民)、《命理新论》(了无居士)、《八字实战推演》(胡一鸣)、《子平命学》(钟义明)、《现代命理精论》(陈品宏)、《八字看名人》(紫微杨)",
        "count": 80,
    },
    # ── 分类4: 网络反馈案例（扩大来源）──
    "fankui_a": {
        "name": "命理论坛反馈案例A",
        "sources": "龙隐论坛反馈帖(2016-2023)、元亨利贞论坛反馈帖(2016-2023)、周易天地论坛反馈帖(2016-2023)、百度贴吧八字吧反馈帖、知乎命理专栏反馈案例",
        "count": 100,
    },
    "fankui_b": {
        "name": "命理论坛反馈案例B",
        "sources": "台湾八字命理论坛(destiny.net命理网)、香港术数论坛、大陆命理微信群/QQ群公开案例、抖音命理博主公开反馈、微博命理话题超话案例",
        "count": 100,
    },
    # ── 分类5: 古籍生僻案例 ──
    "guji_shengpi": {
        "name": "古籍冷门案例",
        "sources": "《滴天髓》中非著名人物的案例(非首卷章节)、《三命通会》各卷中的散例、《渊海子平》赋文中的例证、《子平真诠》中非典型格局案例、其他冷门命理古籍中的案例",
        "count": 80,
    },
    "diancang_shengpi": {
        "name": "典籍冷门案例",
        "sources": "《神峰通考》杂论章节中的案例、《星平会海》闰余/拱夹案例、《命理约言》疾病/六亲专题案例、《命理探源》女命/小儿专题案例、《千里命稿》杂格/外格案例",
        "count": 80,
    },
}

def run_v2(tag, info):
    """运行一个v2采集批次"""
    existing = load_existing_bazi_set()
    print(f"\n{'='*60}")
    print(f"📥 [{datetime.now().strftime('%H:%M:%S')}] {info['name']}")
    print(f"{'='*60}")
    print(f"  已有索引: {len(existing)} 条八字")

    # 从已有数据中抽样一些八字让API避重
    sample_existing = list(existing)
    import random
    random.shuffle(sample_existing)
    exclude_sample = sample_existing[:50]  # 给50个样本让API避开

    prompt = f"""请根据真实历史资料和命理典籍，提取{info['count']}个真实的生辰八字案例。

来源范围：
{info['sources']}

要求：
1. 每个八字必须真实可查，严禁编造虚构
2. 必须有确切的出生日期依据（正史/年谱/传记/论坛反馈/公开资料）
3. 已收录的八字请避开，以下为部分已收录八字示例（前50个）：
{', '.join(exclude_sample)}
4. 若时辰不可考，时柱标注为"时缺"

请严格按以下JSON格式输出一个数组（直接输出数组，不要包裹在对象中）：
[
  {{"bazi": "甲子 丙寅 戊辰 庚申", "name": "刘×", "source": "来源出处", "note": "身份说明"}},
  ...
]

请尽可能多输出，越多越好。直接输出JSON数组，不要任何其他文字。"""

    # 重试3次
    all_valid = []
    seen_this_batch = set()
    for attempt in range(3):
        if attempt > 0:
            print(f"  第{attempt+1}次重试...")
            time.sleep(5)
        content = call_deepseek(prompt, temp=0.5)
        if not content:
            continue
        raw = parse_json_array(content)
        print(f"  API返回: {len(raw)} 条")
        valid = 0
        dup_total = 0
        bad = 0
        for c in raw:
            bazi = c.get("bazi", "")
            if not bazi or not re.match(r'^[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥] ', bazi):
                bad += 1; continue
            name = c.get("name", "")
            source = c.get("source", "")
            if not name or not source:
                bad += 1; continue
            if bazi in existing or bazi in seen_this_batch:
                dup_total += 1; continue
            seen_this_batch.add(bazi)
            valid += 1
            all_valid.append(c)
        print(f"  有效:{valid} 重复:{dup_total} 格式错:{bad}")
        if len(all_valid) >= info["count"]:
            break

    if all_valid:
        save_batch(all_valid, tag)
        # 更新内存中的existing
    print(f"  → 本批次合计: {len(all_valid)} 条")
    return all_valid

def merge_all():
    """合并所有v2缓存到索引"""
    files = sorted([f for f in os.listdir(CACHE_DIR) if f.startswith("v2_") and f.endswith(".json")])
    if not files:
        print("⚠️ 没有v2缓存文件")
        return 0
    idx = json.load(open(INDEX_PATH, encoding="utf-8"))
    existing = {e["bazi"]: e for e in idx if e.get("bazi")}
    total_new = 0
    for fname in files:
        fpath = os.path.join(CACHE_DIR, fname)
        try:
            batch = json.load(open(fpath, encoding="utf-8"))
        except:
            print(f"  ⚠️ 跳过: {fname}")
            continue
        for c in batch:
            bazi = c.get("bazi", "")
            if not bazi or bazi in existing:
                continue
            existing[bazi] = c
            total_new += 1
    if total_new == 0:
        print("⚠️ 无新增")
        return 0
    max_id = max((e.get("id", 0) for e in idx), default=0)
    new_entries = []
    for bazi, case in existing.items():
        if case.get("_merged"): continue
        if any(e.get("bazi") == bazi for e in idx):
            continue
        max_id += 1
        new_entries.append({
            "id": max_id, "bazi": bazi,
            "name": case.get("name", ""),
            "日主": bazi.split()[2][0] if bazi else "",
            "十神": "",
            "source": case.get("source", "v2采集"),
            "file": case.get("source", ""),
            "采集日期": datetime.now().strftime("%Y-%m-%d"),
        })
        case["_merged"] = True
    idx.extend(new_entries)
    json.dump(idx, open(INDEX_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"\n✅ 合并完成: 原有{len(idx)-len(new_entries)} → 新增{len(new_entries)} → 总计{len(idx)}")
    # 清理缓存的v2文件
    for fname in files:
        os.remove(os.path.join(CACHE_DIR, fname))
    print(f"  已清理 {len(files)} 个缓存文件")
    return len(new_entries)

def main():
    # 高产类别（按出片率排序）
    order = ["mingren_a", "mingren_b", "mingren_c", "fankui_a", "fankui_b",
             "minguo", "gangtai", "guji_shengpi", "diancang_shengpi"]
    total = 0
    for tag in order:
        info = PROMPTS[tag]
        cases = run_v2(tag, info)
        total += len(cases)
        time.sleep(5)
    print(f"\n{'='*60}")
    print(f"📊 采集总计: {total} 条")
    print(f"{'='*60}")
    if total > 0:
        merge_all()

if __name__ == "__main__":
    main()
