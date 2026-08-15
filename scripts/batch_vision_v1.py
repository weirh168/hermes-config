#!/usr/bin/env python3
"""批量识别风水图片 - 第1批（20张测试）"""
import base64, json, urllib.request, os, time, sys
from pathlib import Path

# === 配置 ===
IMG_BASE = "F:/风水/风水图片及视频"
OUTPUT = "E:/课程/国学风水知识库/图片索引.json"
BATCH_LIMIT = 20
MAX_SIZE_MB = 10  # 超过12MB跳过（Kimi API限制约20MB base64）
DELAY_SEC = 2  # API调用间隔

# 读取API密钥
env_path = "C:/Users/P15/AppData/Local/hermes/profiles/fengshui/.env"
kimi_key = ""
with open(env_path) as f:
    for line in f:
        if "KIMI_CN_API_KEY" in line and not line.strip().startswith("#"):
            kimi_key = line.strip().split("=", 1)[1]
            break

# 样本图片列表
samples = [
    "形气风水（阳宅）/三台1.png",
    "形气风水（阳宅）/三台2.png",
    "形气风水（阳宅）/三台3.png",
    "四川泸州/jpg/File0000001.jpg",
    "四川泸州/jpg/File0000002.jpg",
    "四川泸州/jpg/File0000003.jpg",
    "南宁/大明山/新建文件夹/101MEDIA/DJI_0612.JPG",
    "南宁/大明山/新建文件夹/101MEDIA/DJI_0613.JPG",
    "南宁/大明山/新建文件夹/101MEDIA/DJI_0614.JPG",
    "3.18/101MEDIA/三江口/DJI_0822.JPG",
    "3.18/101MEDIA/三江口/DJI_0824.JPG",
    "3.18/101MEDIA/三江口/DJI_0825.JPG",
    "兰3.28/DCIM/102MEDIA/DJI_0003.JPG",
    "兰3.28/DCIM/102MEDIA/DJI_0004.JPG",
    "兰3.28/DCIM/102MEDIA/DJI_0005.JPG",
    "扶绥/DJI_0469.JPG",
    "扶绥/DJI_0471.JPG",
    "扶绥/DJI_0472.JPG",
    "容县都桥脉/DJI_0276.JPG",
    "容县都桥脉/DJI_0277.JPG",
]

def call_kimi_vision(img_b64, filename):
    """调用Kimi Vision API识别图片"""
    payload = {
        "model": "moonshot-v1-8k-vision-preview",
        "messages": [{
            "role": "user",
            "content": [
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"}},
                {"type": "text", "text": f"你是一位风水专家。请分析这张风水图片（文件名：{filename}），用JSON格式返回，只返回JSON不要其他文字：{{\"简述\":\"一句话描述图片内容\",\"风水要素\":[\"标签1\",\"标签2\"],\"地形特征\":\"描述地形地貌\",\"风水解读\":\"从风水角度简要解读\",\"适用主题\":[\"可写文章主题1\",\"主题2\"]}}"}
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

    with urllib.request.urlopen(req, timeout=60) as resp:
        result = json.loads(resp.read())
        content = result["choices"][0]["message"]["content"]
        return content

# 初始化或加载已有索引
if os.path.exists(OUTPUT):
    with open(OUTPUT, 'r', encoding='utf-8') as f:
        index = json.load(f)
else:
    index = []

# 加载已处理文件列表
processed_files = set()
if os.path.exists(OUTPUT):
    with open(OUTPUT, 'r', encoding='utf-8') as f:
        existing = json.load(f)
        processed_files = {r["文件名"] for r in existing}
    index = existing

processed = 0
errors = 0
skipped = 0

for i, rel_path in enumerate(samples):
    fname = Path(rel_path).name
    if fname in processed_files:
        print(f"[{i+1}/{len(samples)}] ⏭ 已处理: {fname}")
        skipped += 1
        continue
    full_path = os.path.join(IMG_BASE, rel_path)

    # 检查文件
    if not os.path.exists(full_path):
        print(f"[{i+1}/{len(samples)}] ❌ 不存在: {rel_path}")
        errors += 1
        continue

    size_mb = os.path.getsize(full_path) / (1024*1024)
    if size_mb > MAX_SIZE_MB:
        print(f"[{i+1}/{len(samples)}] ⏭ 跳过(文件{size_mb:.1f}MB): {Path(rel_path).name}")
        continue

    print(f"[{i+1}/{len(samples)}] 🔍 识别中: {Path(rel_path).name} ({size_mb:.1f}MB)...", end=" ", flush=True)

    try:
        # 读取并编码
        with open(full_path, "rb") as f:
            img_b64 = base64.b64encode(f.read()).decode()

        # 调API
        raw_result = call_kimi_vision(img_b64, Path(rel_path).name)

        # 解析JSON
        try:
            # 清理可能的markdown包裹
            raw_result = raw_result.strip()
            if raw_result.startswith("```"):
                raw_result = raw_result.split("\n", 1)[1].rsplit("\n```", 1)[0]
            analysis = json.loads(raw_result)
        except json.JSONDecodeError:
            analysis = {"简述": raw_result[:200], "风水要素": [], "地形特征": "", "风水解读": "", "适用主题": []}

        # 构建索引记录
        record = {
            "相对路径": rel_path,
            "文件名": Path(rel_path).name,
            "来源目录": rel_path.split("/")[0],
            "文件大小MB": round(size_mb, 2),
            **analysis
        }

        index.append(record)
        processed += 1
        print("✅")

    except Exception as e:
        print(f"❌ {str(e)[:80]}")
        errors += 1

    # 保存进度
    with open(OUTPUT, 'w', encoding='utf-8') as f:
        json.dump(index, f, ensure_ascii=False, indent=2)

    # 间隔延迟
    if i < len(samples) - 1:
        time.sleep(DELAY_SEC)

print(f"\n{'='*50}")
print(f"第1批完成: 成功{processed}张, 失败{errors}张, 索引{len(index)}条")
print(f"输出: {OUTPUT}")
