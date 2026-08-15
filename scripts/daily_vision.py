#!/usr/bin/env python3
"""
每日自动分批标注风水图片
用法:
  python daily_vision.py 25    # 处理25张
  python daily_vision.py 50    # 处理50张（分两批25）
"""
import base64, json, urllib.request, os, time, sys, random
from pathlib import Path
from collections import Counter

# === 配置 ===
IMG_BASE = "F:/风水/风水图片及视频"
OUTPUT = "E:/课程/国学风水知识库/图片索引.json"
MAX_SIZE_MB = 10
DELAY_SEC = 5

# 从参数取批量大小
BATCH_SIZE = int(sys.argv[1]) if len(sys.argv) > 1 else 25

# === 读取API密钥（优先kimi.env + base64回退）===
kimi_key = os.environ.get("KIMI_CN_API_KEY", "")
if not kimi_key or kimi_key == "***":
    import base64 as b64mod
    for env_path in ["C:/Users/P15/AppData/Local/hermes/kimi.env", "C:/Users/P15/AppData/Local/hermes/profiles/fengshui/.env"]:
        if os.path.exists(env_path):
            with open(env_path) as f:
                for line in f:
                    if "KIMI_CN_API_KEY" in line and not line.strip().startswith("#"):
                        kimi_key = line.strip().split("=", 1)[1].strip().strip('"').strip("'")
                        break
        if kimi_key and kimi_key != "***":
            break
if (not kimi_key or kimi_key == "***") and os.path.exists("C:/Users/P15/AppData/Local/hermes/.kimi_key_b64"):
    with open("C:/Users/P15/AppData/Local/hermes/.kimi_key_b64") as f:
        kimi_key = b64mod.b64decode(f.read().strip()).decode()
if not kimi_key or kimi_key == "***":
    print("错误: 无法读取KIMI_CN_API_KEY")
    sys.exit(1)

# === 加载已处理文件集合 ===
processed_files = set()
if os.path.exists(OUTPUT):
    with open(OUTPUT, 'r', encoding='utf-8') as f:
        index = json.load(f)
        processed_files = {r["文件名"] for r in index}
else:
    index = []

print(f"已标注: {len(processed_files)}张, 本次目标: {BATCH_SIZE}张")

# === 扫描未处理图片 ===
all_dirs = [d for d in Path(IMG_BASE).iterdir() if d.is_dir()]
candidates = []

for d in sorted(all_dirs):
    for ext in ('*.jpg', '*.jpeg', '*.png', '*.JPG', '*.JPEG', '*.PNG'):
        for f in d.rglob(ext):
            fname = f.name
            if fname in processed_files:
                continue
            size_mb = f.stat().st_size / (1024*1024)
            if size_mb > MAX_SIZE_MB:
                continue
            candidates.append((str(f.relative_to(IMG_BASE)), fname, size_mb))

# 每天随机取一批（保证多样性）
random.shuffle(candidates)
batch = candidates[:BATCH_SIZE]

print(f"未标注候选: {len(candidates)}张, 本次取: {len(batch)}张\n")

if not batch:
    print("✅ 所有图片已标注完毕！")
    sys.exit(0)

# === 分批处理（每批25张） ===
SUB_BATCH = min(25, len(batch))

def call_kimi(img_b64, fname):
    payload = {
        "model": "moonshot-v1-8k-vision-preview",
        "messages": [{
            "role": "user",
            "content": [
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"}},
                {"type": "text", "text": f"你是风水专家。分析这张风水图片（文件名：{fname}），用JSON返回（只返回JSON）：{{\"简述\":\"一句话描述\",\"风水要素\":[\"标签\"],\"地形特征\":\"地形描述\",\"风水解读\":\"风水解读\",\"适用主题\":[\"文章主题\"]}}"}
            ]
        }],
        "max_tokens": 500
    }
    req = urllib.request.Request(
        "https://api.moonshot.cn/v1/chat/completions",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + kimi_key},
        method="POST"
    )
    with urllib.request.urlopen(req, timeout=90) as resp:
        result = json.loads(resp.read())
    return result["choices"][0]["message"]["content"]

success = 0
errors = 0

for sub_idx in range(0, len(batch), SUB_BATCH):
    sub = batch[sub_idx:sub_idx+SUB_BATCH]
    print(f"--- 子批次 {sub_idx//SUB_BATCH + 1}/{(len(batch)-1)//SUB_BATCH + 1} ({len(sub)}张) ---")

    for i, (rel_path, fname, size_mb) in enumerate(sub):
        full_path = os.path.join(IMG_BASE, rel_path)
        global_i = sub_idx + i + 1

        try:
            with open(full_path, "rb") as f:
                img_b64 = base64.b64encode(f.read()).decode()

            print(f"  [{global_i}/{len(batch)}] {fname} ({size_mb:.1f}MB)...", end=" ", flush=True)

            raw = call_kimi(img_b64, fname)
            raw = raw.strip()
            if raw.startswith("```"):
                raw = raw.split("\n", 1)[1].rsplit("\n```", 1)[0]

            try:
                analysis = json.loads(raw)
            except json.JSONDecodeError:
                analysis = {"简述": raw[:200], "风水要素": [], "地形特征": "", "风水解读": "", "适用主题": []}

            record = {
                "相对路径": rel_path,
                "文件名": fname,
                "来源目录": rel_path.split("/")[0],
                "文件大小MB": round(size_mb, 2),
                **analysis
            }
            index.append(record)
            processed_files.add(fname)
            success += 1
            print("✅")

        except Exception as e:
            print(f"❌ {str(e)[:60]}")
            errors += 1

        # 每张保存
        with open(OUTPUT, 'w', encoding='utf-8') as f:
            json.dump(index, f, ensure_ascii=False, indent=2)

        if global_i < len(batch):
            time.sleep(DELAY_SEC)

    # 子批次间休息
    if sub_idx + SUB_BATCH < len(batch):
        print(f"\n  休息30秒...\n")
        time.sleep(30)

# === 统计 ===
sources = Counter(r["来源目录"] for r in index)
print(f"\n{'='*50}")
print(f"本次: 成功{success}, 失败{errors}")
print(f"索引总计: {len(index)}张")
print(f"剩余未标注: ~{len(candidates) - len(batch)}张")
print(f"来源分布: {dict(sources.most_common(5))}")
