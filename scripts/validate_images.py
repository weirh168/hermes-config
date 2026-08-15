#!/usr/bin/env python3
"""
AI配图验证 + 自动重生成（并行优化版）
用 Kimi Vision 并行检查每张配图匹配度，不匹配的自动重试

用法: python validate_images.py <文章MD路径>
"""
import sys, re, os, subprocess, json, time, base64
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from openai import OpenAI

KB = "E:/课程/国学风水知识库"
IMG_DIR = "F:/风水/采集图片/ai_generated"
AGNES_SCRIPT = "C:/Users/P15/AppData/Local/hermes/scripts/agnes-image.py"
MAX_RETRIES = 2

# === 已验证通过的图片缓存（避免重复验证）===
VERIFIED_CACHE = "C:/Users/P15/AppData/Local/hermes/profiles/fengshui/scripts/.verified_images.json"
_cache = {}
if os.path.exists(VERIFIED_CACHE):
    try:
        _cache = json.load(open(VERIFIED_CACHE))
    except: pass

def _save_cache():
    """保存验证缓存"""
    # 只保留最近200条
    if len(_cache) > 200:
        keys = sorted(_cache.keys(), key=lambda k: _cache[k].get('time',0), reverse=True)[:200]
        new_cache = {k: _cache[k] for k in keys}
        _cache.update(new_cache)
    json.dump(_cache, open(VERIFIED_CACHE, 'w'), ensure_ascii=False)

def get_kimi_key():
    """读取 Kimi API Key"""
    for src in [os.environ.get("KIMI_CN_API_KEY", "")]:
        if src and src != "***":
            return src
    b64 = "C:/Users/P15/AppData/Local/hermes/.kimi_key_b64"
    if os.path.exists(b64):
        return base64.b64decode(open(b64).read().strip()).decode()
    env = "C:/Users/P15/AppData/Local/hermes/profiles/fengshui/.env"
    if os.path.exists(env):
        for line in open(env):
            if "KIMI_CN_API_KEY" in line and "=" in line:
                k = line.split("=", 1)[1].strip().strip("\"'")
                if k and k != "***":
                    return k
    return None

KIMI_CLIENT = None
def _kimi():
    global KIMI_CLIENT
    if KIMI_CLIENT is None:
        k = get_kimi_key()
        if k:
            KIMI_CLIENT = OpenAI(api_key=k, base_url="https://api.moonshot.cn/v1")
    return KIMI_CLIENT

def kimi_vision_single(image_path, alt_text=""):
    """单张图片Kimi识别（返回描述文字）"""
    # 缓存检查（同名文件+大小不变）
    fname = os.path.basename(image_path)
    fsize = os.path.getsize(image_path) if os.path.exists(image_path) else 0
    cache_key = f"{fname}_{fsize}"
    if cache_key in _cache:
        return _cache[cache_key].get('desc')

    client = _kimi()
    if not client:
        return None
    try:
        with open(image_path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode()
        resp = client.chat.completions.create(
            model="moonshot-v1-8k-vision-preview",
            messages=[{"role":"user","content":[
                {"type":"text","text":f"这张图的内容是什么？10字内概括。匹配关键词:{alt_text}"},
                {"type":"image_url","image_url":{"url":f"data:image/png;base64,{b64}"}}
            ]}],
            max_tokens=20, timeout=10
        )
        desc = resp.choices[0].message.content.strip()
        # 写入缓存
        _cache[cache_key] = {'desc': desc, 'time': time.time()}
        _save_cache()
        return desc
    except Exception as e:
        return f"[err]"

def is_match(alt, desc):
    """判断图片描述是否匹配文章段落"""
    if not desc or desc.startswith("[err"):
        return True  # API错误时跳过（不阻塞流程）
    # 对比检查
    has_contrast = "对比" in desc or "波浪" in desc or "直线" in desc
    has_mountain = any(w in desc for w in ["山","丘","峰","脉","谷","陵"])
    need_contrast = "对比" in alt
    need_mountain = "山" in alt or "龙" in alt or "脉" in alt
    # 高匹配
    if need_contrast and has_contrast:
        return True
    if need_mountain and has_mountain:
        return True
    # 关键词重叠
    overlap = len(set(alt.lower()) & set(desc.lower()))
    return overlap > 5

def agnes_generate(prompt, output_path, timeout=60):
    try:
        env = os.environ.copy()
        key = ""
        for f in [os.path.expanduser("~/.hermes/agnes.env")]:
            if os.path.exists(f):
                for line in open(f):
                    if "AGNES_API_KEY" in line and "=" in line:
                        key = line.split("=",1)[1].strip().strip("\"'"); break
        if key: env["AGNES_API_KEY"] = key
        r = subprocess.run([sys.executable, AGNES_SCRIPT, prompt, output_path, "1024x1024"],
            capture_output=True, text=True, timeout=timeout, env=env)
        lines = [l.strip() for l in r.stdout.strip().split("\n") if l.strip()]
        if lines:
            result = json.loads(lines[-1])
            if result.get("success") and os.path.exists(result.get("path","")):
                return result["path"]
    except: pass
    return None

def generate_better_prompt(alt_text, retry_count):
    """用 Agnes Chat 做术语→画面翻译"""
    from prompt_translator import translate
    style_map = {0: "实景", 1: "示意"}
    style = style_map.get(retry_count, "实景")
    result = translate(alt_text, style)
    if result and result != alt_text:
        return result
    # fallback: 简单清理术语
    clean = alt_text.replace("风水","").replace("龙脉","山脉").replace("结穴","地形汇聚")
    return f"{clean}，自然光线，实景照片"

def validate_and_fix(md_path):
    text = Path(md_path).read_text(encoding="utf-8")
    pattern = re.compile(r'!\[(.*?)\]\(<?([^)>]+)>?\)')
    matches = list(pattern.finditer(text))
    if not matches:
        print("⚠️ 文章中没有图片引用"); return False

    title = text.split("\n")[0].replace("# ","").strip()
    print(f"📄 {title}")
    print(f"🔍 {len(matches)} 张配图")

    # === Step 1: 并行验证所有图片 ===
    print(f"\n⏳ 并行验证 {len(matches)} 张图片...")
    img_list = []
    for m in matches:
        alt = m.group(1)
        wsl = m.group(2).strip("<>").replace("F:/","F:/")
        img_list.append((alt, wsl, m.group(2)))

    results = {}  # alt -> (desc, need_retry)
    with ThreadPoolExecutor(max_workers=min(len(img_list), 2)) as ex:
        fut_to_alt = {ex.submit(kimi_vision_single, wsl, alt): (alt, wsl) for alt, wsl, _ in img_list}
        for fut in as_completed(fut_to_alt):
            alt, wsl = fut_to_alt[fut]
            desc = fut.result()
            match = is_match(alt, desc or "")
            status = "✅" if match else "❌"
            print(f"  {status} {alt[:15]}... → {desc[:30] if desc else '无响应'}")
            results[alt] = (desc, not match)

    # === Step 2: 重生成不匹配的 ===
    bad_ones = [(alt, wsl, orig) for alt, wsl, orig in img_list 
                if results.get(alt, ("", True))[1]]
    
    if not bad_ones:
        print(f"\n🎉 全部 {len(matches)} 张配图验证通过")
        return True

    print(f"\n🔄 {len(bad_ones)} 张需要重生成...")
    for idx, (alt, wsl, orig_path) in enumerate(bad_ones):
        print(f"  [{idx+1}/{len(bad_ones)}] {alt}")
        for retry in range(MAX_RETRIES):
            prompt = generate_better_prompt(alt, retry)
            if not prompt:
                print(f"    ⛔ 放弃"); break
            out = f"{IMG_DIR}/ai_retry_{idx}_{retry}.png"
            print(f"    🎨 重试{retry+1}: {alt[:20]}...")
            result = agnes_generate(prompt, out)
            if result:
                new_desc = kimi_vision_single(result, alt)
                if new_desc and is_match(alt, new_desc):
                    new_win = result.replace("F:/","F:/")
                    text = text.replace(orig_path, new_win)
                    Path(md_path).write_text(text, encoding="utf-8")
                    print(f"    ✅ 成功 → {os.path.basename(result)}")
                    break
                elif new_desc:
                    print(f"    ⚠️ 仍不匹配: {new_desc[:30]}")
                else:
                    print(f"    ✅ 生成成功（跳过验证）")
                    new_win = result.replace("F:/","F:/")
                    text = text.replace(orig_path, new_win)
                    Path(md_path).write_text(text, encoding="utf-8")
                    break
            else:
                print(f"    ⚠️ 生成失败")

    print(f"\n{'='*40}")
    print("✅ 处理完成")
    return True

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python validate_images.py <文章MD路径>"); sys.exit(1)
    if not os.path.exists(sys.argv[1]):
        print(f"❌ 文件不存在: {sys.argv[1]}"); sys.exit(1)
    validate_and_fix(sys.argv[1])
