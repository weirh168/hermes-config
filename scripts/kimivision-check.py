#!/usr/bin/env python3
"""
Kimi 视觉检查（DeepSeek 后备）：AI 生成的图片与文章内容是否匹配
用法: python3 kimivision-check.py <md_path> <img_dir>
输出: JSON {pass_count, total, results: [{file, score, verdict, reason}]}
"""
import sys, os, json, base64, urllib.request, re, io
from pathlib import Path
from PIL import Image

PASS_THRESHOLD = 6  # 6分以上才通过

# 读取 API key (Kimi → DeepSeek 后备)
def load_key():
    key = ""
    for env_path in [
        os.path.expanduser("~/.hermes/kimi.env"),
        os.path.expanduser("~/.hermes/deepseek.env"),
    ]:
        if os.path.exists(env_path):
            with open(env_path) as f:
                for line in f:
                    kw = "KIMI_CN_API_KEY" if "kimi" in env_path else "DEEPSEEK_API_KEY"
                    if kw in line and "=" in line:
                        val = line.split("=", 1)[1].strip().strip('"').strip("'")
                        if val:
                            key = val
                            break
            if key:
                break
    return key

KIMI_KEY = load_key()

# 模型栈：按顺序尝试
VISION_PROVIDERS = [
    {"name": "Kimi", "url": "https://api.moonshot.cn/v1/chat/completions",
     "model": "moonshot-v1-8k-vision-preview", "key": ""},
    {"name": "DeepSeek", "url": "https://api.deepseek.com/v1/chat/completions",
     "model": "deepseek-v4-flash", "key": ""},
]

# DeepSeek key
ds_key = ""
ds_env = os.path.expanduser("~/.hermes/deepseek.env")
if os.path.exists(ds_env):
    with open(ds_env) as f:
        for line in f:
            if "DEEPSEEK_API_KEY" in line and "=" in line:
                ds_key = line.split("=", 1)[1].strip().strip('"').strip("'")
                break

VISION_PROVIDERS[0]["key"] = KIMI_KEY
VISION_PROVIDERS[1]["key"] = ds_key


def encode_image(img_path, max_size=1024):
    """读图并 base64 编码，大图压缩"""
    try:
        from PIL import Image
        img = Image.open(img_path)
        w, h = img.size
        if max(w, h) > max_size:
            scale = max_size / max(w, h)
            img = img.resize((int(w * scale), int(h * scale)))
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=85)
        return base64.b64encode(buf.getvalue()).decode()
    except Exception as e:
        print(f"  ⚠ 图片编码失败: {e}", file=sys.stderr)
        return ""

def call_kimi_vision(img_b64, article_snippet, article_title):
    """调视觉模型检查图片与文章的匹配度（Kimi → DeepSeek 自动降级）"""
    prompt = f"""你是一个专业的 AI 内容质检员。请检查这张 AI 生成的图片与文章内容的匹配度。

文章标题：{article_title}
文章节选：{article_snippet[:800]}

请从以下3个维度评分（每项1-10分，10分最高）：
1. **主题匹配度**：图片内容与文章主题是否一致
2. **场景合理性**：图片场景是否符合文章描述的场景（食品/产品/工艺等）
3. **风格契合度**：图片风格（实拍感/产品展示/传统工艺）是否适合文章调性

输出格式（严格按以下格式，不要额外说明）：
总分: X
主题匹配度: X
场景合理性: X
风格契合度: X
评价: 一句话描述
"""

    last_error = ""
    for provider in VISION_PROVIDERS:
        if not provider["key"]:
            continue
        try:
            data = json.dumps({
                "model": provider["model"],
                "messages": [{"role": "user", "content": [
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"}},
                    {"type": "text", "text": prompt},
                ]}],
                "temperature": 0.3,
                "max_tokens": 256
            }).encode()

            req = urllib.request.Request(
                provider["url"],
                data=data,
                headers={"Content-Type": "application/json",
                         "Authorization": f"Bearer {provider['key']}"},
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                result = json.loads(resp.read())
                return result["choices"][0]["message"]["content"]
        except Exception as e:
            last_error = str(e)
            continue

    return f"[VISION ERROR] All providers failed: {last_error}"


def parse_score(response):
    """从 Kimi 响应中解析分数"""
    total = 0
    scores = {"主题匹配度": 0, "场景合理性": 0, "风格契合度": 0}
    for line in response.split("\n"):
        line = line.strip()
        for key in scores:
            if key in line:
                nums = re.findall(r'(\d+)', line)
                if nums:
                    scores[key] = int(nums[0])
        if line.startswith("总分"):
            nums = re.findall(r'(\d+)', line)
            if nums:
                total = int(nums[0])
    if total == 0:
        total = sum(scores.values())
    return total, scores


def main():
    if len(sys.argv) < 3:
        md_path = sys.argv[1] if len(sys.argv) > 1 else ""
        img_dir = sys.argv[2] if len(sys.argv) > 2 else ""
    else:
        md_path = sys.argv[1]
        img_dir = sys.argv[2]

    if not os.path.exists(md_path):
        print(json.dumps({"error": f"文章不存在: {md_path}"}, ensure_ascii=False))
        sys.exit(1)
    if not os.path.isdir(img_dir):
        print(json.dumps({"error": f"图片目录不存在: {img_dir}"}, ensure_ascii=False))
        sys.exit(1)

    # 读文章
    with open(md_path, encoding="utf-8") as f:
        article_text = f.read()
    article_title = os.path.basename(md_path).replace(".md", "")
    # 取正文前1000字作为检查依据
    body = re.sub(r'!\[.*?\]\(.*?\)', '', article_text)  # 去图片引用
    article_snippet = body[:1000]

    # 扫图片
    img_exts = {"png", "jpg", "jpeg", "webp"}
    img_files = sorted([f for f in os.listdir(img_dir)
                        if f.split(".")[-1].lower() in img_exts])

    results = []
    for img_file in img_files:
        img_path = os.path.join(img_dir, img_file)
        size_kb = os.path.getsize(img_path) / 1024
        print(f"  🔍 检查: {img_file} ({size_kb:.0f}KB)...")

        img_b64 = encode_image(img_path)
        if not img_b64:
            results.append({"file": img_file, "score": 0, "verdict": "FAIL", "reason": "图片编码失败"})
            continue

        resp = call_kimi_vision(img_b64, article_snippet, article_title)
        total, scores = parse_score(resp)

        # 提取评价
        reason = ""
        for line in resp.split("\n"):
            if line.strip().startswith("评价"):
                reason = line.strip()
                break
        if not reason:
            reason = resp.strip()[:100]

        verdict = "PASS" if total >= PASS_THRESHOLD else "FAIL"
        results.append({
            "file": img_file,
            "score": total,
            "scores": scores,
            "verdict": verdict,
            "reason": reason,
        })
        print(f"    → 总分 {total}/30 {'✅' if verdict=='PASS' else '❌'} {reason[:60]}")

    # 汇总
    passed = [r for r in results if r["verdict"] == "PASS"]
    output = {
        "total": len(results),
        "pass_count": len(passed),
        "pass_threshold": PASS_THRESHOLD,
        "results": results,
    }

    print(json.dumps(output, ensure_ascii=False, indent=2))
    sys.exit(0 if len(passed) > 0 else 1)


if __name__ == "__main__":
    import io  # 给 encode_image 用
    main()
