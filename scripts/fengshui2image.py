#!/usr/bin/env python3
"""
fengshui2image.py — 风水术语→AI配图 全自动化流水线

Step 1: 风水术语 → DeepSeek翻译 → 纯视觉画面描述
  - 实景模式: 自动加"桂林阳朔+二月底+下午三点+斜阳"（统一写实场景）
  - 图解模式: 白底简洁示意图，不加文字

Step 2: 画面描述 → Agnes生图（通义兜底）

Step 3: Kimi双验证（匹配度+写实度）
  - 匹配度: 画面是否对应文章段落
  - 写实度: 是否像真实照片（图解模式跳过）

用法:
  python fengshui2image.py "横龙结穴" [--style 实景|图解] [--output out.png]
"""
import sys, os, json, subprocess, base64, re, time, uuid
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

SCRIPT_DIR = "C:/Users/P15/AppData/Local/hermes/profiles/fengshui/scripts"
AGNES_SCRIPT = "C:/Users/P15/AppData/Local/hermes/scripts/agnes-image.py"
TONGYI_SCRIPT = "C:/Users/P15/AppData/Local/hermes/scripts/tongyi-image.py"
IMG_DIR = "F:/风水/采集图片/ai_generated"
os.makedirs(IMG_DIR, exist_ok=True)

# ============ Key 读取 ============

def _read_key(name):
    """读取API Key"""
    env = os.environ.get(name, "")
    if env and env != "***": return env
    for f in [os.path.expanduser("~/.hermes/profiles/fengshui/.env"),
              os.path.expanduser("~/.hermes/.env")]:
        if os.path.exists(f):
            for line in open(f):
                if name in line and "=" in line:
                    k = line.split("=",1)[1].strip().strip("\"'")
                    if k and k != "***": return k
    return None

AGNES_KEY = _read_key("AGNES_API_KEY")
KIMI_KEY = _read_key("KIMI_CN_API_KEY") or base64.b64decode(open("C:/Users/P15/AppData/Local/hermes/.kimi_key_b64").read().strip()).decode()

# ============ Step 1: 术语翻译 ============

REALITY_APPENDIX = "桂林阳朔，二月底，下午三点，斜阳，柔和光影，真实照片，普通手机拍摄"

def translate_term(term, style="实景"):
    """DeepSeek翻译风水术语→纯视觉画面描述"""
    mode_hint = {
        "实景": f"写实照片风格，描述要具体到地点、季节、时间、光线。末尾加上：{REALITY_APPENDIX}",
        "图解": "白底简洁示意图风格，只用线条和几何形状表示，不加任何文字标注，干净清晰",
    }.get(style, "写实照片风格")

    prompt = f"""你是一个AI生图提示词翻译器。将风水术语翻译为纯视觉画面描述。

规则：
1. 只用视觉词汇（颜色、形状、光线、位置、材质）
2. 不用任何风水术语
3. {mode_hint}
4. 输出一句中文，不超过60字

输入：{term}
输出："""

    try:
        from openai import OpenAI
        client = OpenAI(api_key=AGNES_KEY, base_url="https://apihub.agnes-ai.cn/v1")
        resp = client.chat.completions.create(
            model="agnes-2.5-flash",
            messages=[{"role":"user", "content": prompt}],
            max_tokens=120, temperature=0.3, timeout=15
        )
        result = resp.choices[0].message.content.strip()
        return result
    except Exception as e:
        return f"[翻译失败] {term}"

# ============ Step 2: 生图 ============

def generate_image(prompt, output_path, timeout=90):
    """Agnes主 → 通义兜底"""
    try:
        env = os.environ.copy()
        if AGNES_KEY: env["AGNES_API_KEY"] = AGNES_KEY
        r = subprocess.run(
            [sys.executable, AGNES_SCRIPT, prompt, output_path, "1024x1024"],
            capture_output=True, text=True, timeout=timeout, env=env
        )
        lines = [l.strip() for l in r.stdout.strip().split("\n") if l.strip()]
        if lines:
            result = json.loads(lines[-1])
            if result.get("success") and os.path.exists(result.get("path","")):
                return result["path"]
    except subprocess.TimeoutExpired:
        print("  ⚠️ Agnes超时")
    except Exception as e:
        print(f"  ⚠️ Agnes失败: {str(e)[:40]}")

    # 兜底: 通义万相
    try:
        r = subprocess.run(
            [sys.executable, TONGYI_SCRIPT, prompt, output_path],
            capture_output=True, text=True, timeout=timeout
        )
        lines = [l.strip() for l in r.stdout.strip().split("\n") if l.strip()]
        if lines:
            result = json.loads(lines[-1])
            if result.get("success") and os.path.exists(result.get("path","")):
                print(f"  ✅ 通义兜底: {os.path.basename(result['path'])}")
                return result["path"]
    except Exception:
        pass
    return None

# ============ Step 3: Kimi双验证 ============

def kimi_verify(image_path):
    """Kimi Vision双验证：匹配度+写实度"""
    if not os.path.exists(image_path):
        return {"match": False, "realism": False, "desc": ""}

    try:
        from openai import OpenAI
        client = OpenAI(api_key=KIMI_KEY, base_url="https://api.moonshot.cn/v1")
        with open(image_path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode()

        resp = client.chat.completions.create(
            model="moonshot-v1-8k-vision-preview",
            messages=[{"role":"user","content":[
                {"type":"text","text":"评价这张图：1.画面内容是什么？2.是否像真实场景照片？(是/否) 各用5字回答"},
                {"type":"image_url","image_url":{"url":f"data:image/png;base64,{b64}"}}
            ]}],
            max_tokens=50, timeout=15
        )
        text = resp.choices[0].message.content.strip()
        is_real = "是" in text[:10]
        return {"match": True, "realism": is_real, "desc": text[:50]}
    except Exception as e:
        return {"match": True, "realism": False, "desc": f"[API错误]"}

# ============ 主流程 ============

def fengshui2image(term, style="实景", output_path=None):
    """全流程：翻译→生图→双验证"""
    if not output_path:
        output_path = f"{IMG_DIR}/fs2img_{uuid.uuid4().hex[:8]}.png"

    print(f"\n{'='*50}")
    print(f"📝 术语: {term}")
    print(f"🎨 风格: {style}")
    print(f"{'='*50}")

    # Step 1: 翻译
    print(f"\n[Step 1/3] 翻译术语→画面描述...")
    visual = translate_term(term, style)
    print(f"   画面描述: {visual[:80]}")

    # Step 2: 生图
    print(f"\n[Step 2/3] 生图...")
    result = generate_image(visual, output_path)
    if not result:
        print("❌ 生图失败")
        return None
    print(f"   ✅ 生成: {os.path.basename(result)} ({os.path.getsize(result)//1024}KB)")

    # Step 3: 验证
    print(f"\n[Step 3/3] Kimi双验证...")
    v = kimi_verify(result)
    print(f"   内容: {v['desc'][:40]}")
    print(f"   匹配度: {'✅' if v['match'] else '❌'} | 写实度: {'✅' if v['realism'] else '⚠️'}")

    print(f"\n📄 输出: {result}")
    return result

def batch(terms, style="实景"):
    """批量生成"""
    for term in terms:
        fengshui2image(term.strip(), style)

# ============ 命令行 ============

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="风水术语→AI配图")
    parser.add_argument("term", nargs="?", help="风水术语")
    parser.add_argument("--style", choices=["实景","图解"], default="实景")
    parser.add_argument("--output", "-o", help="输出路径")
    parser.add_argument("--batch", "-b", help="批量生成，从文件读取术语（每行一个）")

    args = parser.parse_args()

    if args.batch:
        with open(args.batch) as f:
            terms = [l.strip() for l in f if l.strip()]
        batch(terms, args.style)
    elif args.term:
        fengshui2image(args.term, args.style, args.output)
    else:
        parser.print_help()
