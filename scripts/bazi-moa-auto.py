#!/usr/bin/env python3
"""
bazi-moa-auto.py — 命理自动 MoA 分析
检测到出生时间 → 排盘 + 引擎基础数据 → 三模型并行分析 → 聚合输出

用法:
  python3 bazi-moa-auto.py "1990-1-18 男 婚姻"
  python3 bazi-moa-auto.py "1990-1-18 子时 男 性格"
  python3 bazi-moa-auto.py "1989-12-22 男 一生"

输出: JSON {bazi, dayun, engine_data, references, aggregated, time}
"""
import json, os, sys, re, time, urllib.request, urllib.error

BASE = os.path.expanduser("~/AppData/Local/hermes/profiles/weixin-bazi")
sys.path.insert(0, os.path.join(BASE, "scripts"))

# ── 从 .env 读取真实 key（config.yaml 中可能是占位符） ──────
def load_env_keys():
    keys = {}
    env_paths = [
        os.path.join(BASE, ".env"),
        os.path.expanduser("~/.hermes/.env"),
    ]
    for p in env_paths:
        if not os.path.exists(p):
            continue
        with open(p, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if "=" in line and not line.startswith("#"):
                    k, _, v = line.partition("=")
                    v = v.strip().strip('"').strip("'")
                    if v and v != "***":
                        keys[k.strip()] = v
    return keys

ENV_KEYS = load_env_keys()

def _good_key(k):
    return bool(k) and k != "***" and "..." not in k and len(k) >= 20

# ── 加载配置 ──────────────────────────────────────
import yaml
cfg = yaml.safe_load(open(os.path.join(BASE, "config.yaml"), encoding="utf-8"))
moa_cfg = cfg.get("moa", {})
providers_cfg = cfg.get("providers", {})

def resolve_slot(slot):
    """把 MoA 槽位解析成 (model, base_url, api_key)"""
    model = slot.get("model", "")
    prov = slot.get("provider", "")
    base_url = slot.get("base_url", "")
    api_key = slot.get("api_key", "")
    if prov == "deepseek":
        p = providers_cfg.get("deepseek", {})
        base_url = p.get("base_url", "https://api.deepseek.com")
        api_key = p.get("api_key", "")
        if not _good_key(api_key):
            api_key = ENV_KEYS.get("DEEPSEEK_API_KEY", "")
    elif prov == "dashscope":
        p = providers_cfg.get("dashscope", {})
        base_url = p.get("base_url", "https://dashscope.aliyuncs.com/compatible-mode/v1")
        api_key = p.get("api_key", "")
        if not _good_key(api_key):
            api_key = ENV_KEYS.get("DASHSCOPE_API_KEY", "")
    elif prov == "agnes":
        p = providers_cfg.get("agnes", {})
        base_url = p.get("base_url", "https://apihub.agnes-ai.cn/v1")
        api_key = p.get("api_key", "")
        if not _good_key(api_key):
            api_key = ENV_KEYS.get("AGNES_API_KEY", "")
    elif prov == "custom":
        if not _good_key(api_key):
            api_key = ENV_KEYS.get("MOONSHOT_API_KEY", "") or ENV_KEYS.get("DASHSCOPE_API_KEY", "")
    if not base_url:
        base_url = "https://api.deepseek.com"
    if base_url.endswith("/"):
        base_url = base_url[:-1]
    return model, base_url, api_key

def call_llm(model, base_url, api_key, messages, max_tokens=4000, temperature=0.4):
    url = f"{base_url}/chat/completions"
    payload = {"model": model, "messages": messages,
               "max_tokens": max_tokens}
    # KIMI K3 只接受 temperature=1
    if "kimi" in model.lower() or "moonshot" in model.lower():
        payload["temperature"] = 1
    else:
        payload["temperature"] = temperature
    data = json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"}
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        resp = urllib.request.urlopen(req, timeout=180)
        body = json.loads(resp.read().decode("utf-8"))
        return body["choices"][0]["message"].get("content", ""), None
    except urllib.error.HTTPError as e:
        return None, f"HTTP {e.code}: {e.read().decode()[:300]}"
    except Exception as e:
        return None, str(e)

# ── 出生时间解析 ──────────────────────────────────
def parse_birth_text(text):
    """解析 '1990-1-18 男 婚姻' / '1990年1月18日子时 男' 等"""
    # 年月日: 1990-1-18 / 1990/1/18 / 1990年1月18日 / 1990.1.18
    m = re.search(r"(\d{4})\s*[-年/.]\s*(\d{1,2})\s*[-月/.]\s*(\d{1,2})\s*日?", text)
    if not m:
        return None
    y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    # 时辰: 子丑寅卯辰巳午未申酉戌亥 + 时
    sc_match = re.search(r"([子丑寅卯辰巳午未申酉戌亥])\s*时?", text)
    gender = "男" if re.search(r"男|乾", text) else ("女" if re.search(r"女|坤", text) else None)
    # 默认按农历（福运堂习惯），显式写"公历/阳历/新历"才按公历
    is_lunar = not bool(re.search(r"公历|阳历|新历", text))
    return {"year": y, "month": mo, "day": d,
            "shichen": sc_match.group(1) if sc_match else None,
            "gender": gender,
            "is_lunar": is_lunar}

SHICHEN_HOUR = {"子": 0, "丑": 1, "寅": 3, "卯": 5, "辰": 7, "巳": 9,
                "午": 11, "未": 13, "申": 15, "酉": 17, "戌": 19, "亥": 21}
SHICHEN_MIN = {"子": 0, "丑": 30, "寅": 30, "卯": 30, "辰": 30, "巳": 30,
               "午": 30, "未": 30, "申": 30, "酉": 30, "戌": 30, "亥": 30}

# ── 主流程 ──────────────────────────────────────
def run(text):
    start = time.time()
    info = parse_birth_text(text)
    if not info:
        return {"success": False, "error": "无法识别出生日期，请用格式：1990-1-18 男"}

    # 1. 排盘（农历默认 / 公历可选）
    from bazi import bazi_from_solar, bazi_from_lunar, calc_dayun
    hour = SHICHEN_HOUR.get(info["shichen"], 0)
    minute = SHICHEN_MIN.get(info["shichen"], 0)
    if info.get("is_lunar"):
        yg, mg, dg, sg, sc, solar_ref, lunar = bazi_from_lunar(info["year"], info["month"], info["day"], hour, minute)
        calendar_label = "农历"
    else:
        yg, mg, dg, sg, sc, lunar = bazi_from_solar(info["year"], info["month"], info["day"], hour, minute)
        calendar_label = "公历"
    bazi_str = f"{yg} {mg} {dg} {sg}"
    is_male = info["gender"] != "女"
    # 大运计算必须用公历参数
    if info.get("is_lunar"):
        sy, sm, sd = lunar.getSolar().getYear(), lunar.getSolar().getMonth(), lunar.getSolar().getDay()
    else:
        sy, sm, sd = info["year"], info["month"], info["day"]
    dy = calc_dayun(sy, sm, sd, hour, minute, is_male=is_male)

    dayun_str = " ".join([f"{g}{z}({s}-{e}岁)" for g, z, s, e in dy["大运"]])

    # 2. 引擎基础数据
    engine_data = {}
    try:
        from engine import analyze
        age = None
        ra = analyze(bazi_str, age=age, birth_lunar=lunar,
                     gender="male" if is_male else "female")
        for k in ["格局评分", "喜用神", "交叉验证", "正反局", "体用分析", "病药",
                  "婚姻翻译", "六亲", "健康", "人群位置", "行动指南", "三年一跃"]:
            if k in ra:
                v = ra[k]
                engine_data[k] = v if not isinstance(v, (dict, list)) else json.dumps(v, ensure_ascii=False)
    except Exception as e:
        engine_data["error"] = f"引擎分析失败: {e}"

    # 3. 组装上下文
    gender_label = "男" if is_male else "女"
    shichen_label = info["shichen"] or "未知(默认子时)"
    calendar_label = calendar_label if "calendar_label" in dir() else ("农历" if info.get("is_lunar") else "公历")
    context = f"""【八字排盘】
出生: {info['year']}-{info['month']}-{info['day']}（{calendar_label}） {shichen_label} {gender_label}
八字: {bazi_str}（{yg} {mg} {dg} {sg}）
农历: {lunar}
纳音: 以排盘为准
起运: {dy['起运']} {dy['顺逆']}
大运: {dayun_str}

【引擎分析数据】
{json.dumps(engine_data, ensure_ascii=False, indent=1)[:3000]}"""

    user_ask = text
    print(f"📋 {bazi_str} | {shichen_label} | {gender_label}", file=sys.stderr)

    # 4. 三模型并行分析
    refs = moa_cfg.get("reference_models", [])
    refs = [r for r in refs if r.get("enabled", True)]
    aggregator = moa_cfg.get("aggregator", {})

    ref_prompt = f"""你是资深八字命理师。根据以下排盘和引擎数据，从你擅长的角度（可结合盲派/子平/纳音）对【{user_ask}】进行分析。
要求：
1. 用中文，文学化叙事风格，禁止十神术语堆砌
2. 先给出总断语（一句话定调），再展开分析
3. 结合命局实义（做功、体用、冲刑合害），不要泛泛而谈
4. 输出600-1200字

{context}"""

    tasks = []
    for slot in refs:
        model, base_url, api_key = resolve_slot(slot)
        tasks.append((slot.get("model", model), model, base_url, api_key, ref_prompt))

    ref_results = []
    for label, model, base_url, api_key, prompt in tasks:
        print(f"  ├─ {label} 分析中...", file=sys.stderr)
        msgs = [{"role": "user", "content": prompt}]
        resp, err = call_llm(model, base_url, api_key, msgs)
        if resp:
            ref_results.append({"model": label, "content": resp})
            print(f"  │  ✅ {label} ({len(resp)}字)", file=sys.stderr)
        else:
            print(f"  │  ❌ {label}: {err}", file=sys.stderr)

    if not ref_results:
        return {"success": False, "error": "所有参考模型均失败"}

    # 5. 聚合
    agg_model, agg_base, agg_key = resolve_slot(aggregator)
    refs_text = "\n\n---\n\n".join(
        [f"【{r['model']}】\n{r['content']}" for r in ref_results])

    agg_prompt = f"""你是最终裁决的资深命理师。综合以下多个模型的命理分析，交叉验证、去伪存真，形成一份统一、准确、完整的最终答案。

用户问题: {user_ask}
八字: {bazi_str}（{shichen_label} {gender_label}）

各模型分析:
{refs_text}

输出要求:
1. 文学化叙事，运道堂风格，禁止表格/十神术语堆砌/确定性断言
2. 开篇一句话定调（总断语）
3. 结构自然，每层先总断语再意象段落
4. 三套体系观点冲突处，说明取舍理由
5. 最终输出1500-2500字"""

    print(f"  └─ 聚合({agg_model})...", file=sys.stderr)
    final, err = call_llm(agg_model, agg_base, agg_key,
                          [{"role": "user", "content": agg_prompt}],
                          max_tokens=6000, temperature=0.3)
    if not final:
        final = ref_results[0]["content"]  # 降级：用第一个成功模型
        print(f"  ⚠️ 聚合失败({err})，降级使用参考模型", file=sys.stderr)

    elapsed = round(time.time() - start, 1)
    print(f"✅ 完成 耗时{elapsed}s", file=sys.stderr)

    return {
        "success": True,
        "bazi": bazi_str,
        "shichen": shichen_label,
        "gender": gender_label,
        "dayun": dayun_str,
        "engine_data": engine_data,
        "references": [{"model": r["model"], "content": r["content"][:500]} for r in ref_results],
        "aggregated": final,
        "models_used": [r["model"] for r in ref_results],
        "time": elapsed,
    }

if __name__ == "__main__":
    q = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else (sys.stdin.read().strip() if not sys.stdin.isatty() else "")
    if not q:
        print("用法: python3 bazi-moa-auto.py \"1990-1-18 男 婚姻\"", file=sys.stderr)
        sys.exit(1)
    print(json.dumps(run(q), ensure_ascii=False, indent=2))
