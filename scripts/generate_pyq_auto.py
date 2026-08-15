#!/usr/bin/env python3
"""福运堂朋友圈全自动生成 v1.0
自动：算干支 → 按星期取主题 → Agnes LLM文案(≤130字) → Agnes文生图+PIL叠字+印章 → 保存 → 输出
用法：python generate_pyq_auto.py
"""
import base64
import json
import os
import re
import sys
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

# ============ 配置 ============
KEY = base64.b64decode(Path.home().joinpath('.hermes/.agnes_key_b64').read_text().strip()).decode()
BASE = "https://apihub.agnes-ai.cn/v1"
LLM_MODEL = "agnes-2.5-flash"
IMG_MODEL = "agnes-image-2.1-flash"
SEAL = r"C:/Users/P15/AppData/Local/hermes/pyq_imgs/brand_seal.jpg"

OUT_DIR = Path(r"E:/输出文章/内容发布")
IMG_BASE = Path(r"E:/输出文章/图片")

# ============ 干支计算 ============
ANCHOR = date(1900, 1, 31)  # 甲子日
TIANGAN = ['甲','乙','丙','丁','戊','己','庚','辛','壬','癸']
DIZHI = ['子','丑','寅','卯','辰','巳','午','未','申','酉','戌','亥']

def day_ganzhi(d):
    diff = (d - ANCHOR).days
    return TIANGAN[diff % 10] + DIZHI[diff % 12]

# ============ 主题轮换 ============
TOPICS = [
    ("日主性格", "十天干日主性格，你是哪种日主"),
    ("五行健康", "五行对应五脏，五行失衡身体早知道"),
    ("事业格局", "十神事业格局，为什么你越努力越焦虑"),
    ("婚姻宫位", "日支配偶星夫妻宫，你俩合不合看这两柱"),
    ("财富密码", "财星食伤生财，钱从哪里来八字早写了"),
    ("大运流年", "大运走势流年应期，今年你走什么运"),
    ("互动答疑", "用户八字互动，评论区报出生时间答疑"),
]
WEEKDAY_CN = ['周一','周二','周三','周四','周五','周六','周日']

IMG_PROMPTS = [
    "摄影级实影风格：清晨山林中的太极石盘，禅意庭院意境，暖黄色自然光透过树叶形成丁达尔光柱，浅景深虚化背景，静谧庄严，高级感",
    "摄影级实影风格：五行养生主题，药草与山水意象，青绿色调与暖黄交织，晨光柔和，治愈系，专业摄影水准",
    "摄影级实影风格：登山之路与云海山峦，金色晨曦与深蓝天空，气势磅礴，广角镜头，纪实摄影风格",
    "摄影级实影风格：并蒂莲与明月倒影，温暖静谧的荷塘月色，暖金色月光，柔美意境，专业风光摄影",
    "摄影级实影风格：金色稻浪与潺潺溪流，秋收时节的富足景象，暖黄与深绿交织，田园诗意，纪实摄影",
    "摄影级实影风格：蜿蜒山路与四季更迭，时光流逝的意境，暖金与青灰色调，悠远苍茫，风光摄影",
    "摄影级实影风格：星空银河与云海山峰，神秘宁静的夜空，深蓝与暖金交织，专业天文摄影风格",
]
NO_TEXT = " 纯图案装饰，禁止出现任何汉字文字，禁止印章文字，禁止手写文字，无水印，禁止八卦，禁止罗盘，禁止符咒，禁止鬼神形象"

# ============ 标杆范文（prompt） ============
BENCHMARK = """昨天一个客户找我，说忙了大半年还是原地踏步，特别焦虑。我问他：你累吗？他说：累。其实这事跟努力没关系。一个人哪天出生，整个八字就不一样。有的人天生七杀格，做事风风火火，压力来得早；有的人正印格，慢条斯理，反而容易迷茫。不是努力不够，是格局没选对。"""

def llm_call(system, user, max_tokens=800):
    payload = {
        "model": LLM_MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "max_tokens": max_tokens,
        "temperature": 0.8,
    }
    req = urllib.request.Request(
        f"{BASE}/chat/completions",
        data=json.dumps(payload).encode('utf-8'),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {KEY}"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = json.loads(resp.read().decode('utf-8'))
    return data['choices'][0]['message']['content'].strip()

def gen_text(d, gz, topic, topic_desc):
    wd = WEEKDAY_CN[d.weekday()]
    system = f"""你是福运堂创始人"荣浩说易"的御用文案师，写朋友圈短文案。
必须模仿以下标杆范文风格：
【标杆】
{BENCHMARK}
【必须全部模仿】
1. 场景对话开场：昨天/上周+一个朋友/客户找我+具体对话
2. 认知反转："其实这事跟XX没关系"
3. 命理软植入："哪天出生"口语化，禁止用"几点出生"；古籍可揉进句子
4. 对比排比："有的人…有的人…"
5. 金句收尾："不是X，是Y"
6. 全文130字以内
7. 自然收尾，禁止引流话术
8. 今天{d} {gz}日，{wd}主题：{topic}。{topic_desc}
9. 只输出正文"""
    text = llm_call(system, "写一篇130字以内的朋友圈文案。")
    # 字数截断保护
    clean = text.replace('\n', '').replace(' ', '')
    if len(clean) > 130:
        # 截断到最近句号
        for i in range(130, max(60, 130-30), -1):
            if clean[i] in '。！？':
                text = clean[:i+1]
                break
        else:
            text = clean[:130]
        print(f"  字数{len(clean)}→截断至{len(text)}")
    return text

def gen_image(prompt, out_path):
    payload = {"model": IMG_MODEL, "prompt": prompt, "n": 1, "size": "1024x1024"}
    req = urllib.request.Request(
        f"{BASE}/images/generations",
        data=json.dumps(payload).encode('utf-8'),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {KEY}"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read().decode('utf-8'))
    url = data['data'][0]['url']
    urllib.request.urlretrieve(url, out_path)
    return out_path

def overlay(img_path, title_line1, title_line2):
    img = Image.open(img_path).convert('RGB')
    w, h = img.size
    overlay = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    band_h = h // 3
    for y in range(0, band_h):
        draw.line([(0, y), (w, y)], fill=(0, 0, 0, 80))
    for y in range(h - band_h, h):
        draw.line([(0, y), (w, y)], fill=(0, 0, 0, 80))
    img = Image.alpha_composite(img.convert('RGBA'), overlay)
    draw = ImageDraw.Draw(img)

    font_path = next((fp for fp in ["C:/Windows/Fonts/msyhbd.ttc", "C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simhei.ttf"] if os.path.exists(fp)), None)
    if not font_path:
        raise SystemExit("no CJK font")

    def center(text, idx, size, fill):
        font = ImageFont.truetype(font_path, size)
        bbox = draw.textbbox((0, 0), text, font=font)
        tw = bbox[2] - bbox[0]
        x = (w - tw) // 2
        y = h // 3 - 90 + idx * 65
        draw.text((x+2, y+2), text, font=font, fill=(0,0,0,180))
        draw.text((x, y), text, font=font, fill=fill)

    center(title_line1, 0, 52, (212,175,55))
    center(title_line2, 1, 28, (255,255,255))

    if os.path.exists(SEAL):
        seal = Image.open(SEAL).convert('RGBA')
        seal_w = int(w * 0.11)
        seal_h = int(seal.height * seal_w / seal.width)
        seal = seal.resize((seal_w, seal_h), Image.LANCZOS)
        margin = int(w * 0.02)
        img.paste(seal, (w - seal_w - margin, h - seal_h - margin), seal)

    final = img.convert('RGB').resize((1080, 1080), Image.LANCZOS)
    final.save(img_path, 'JPEG', quality=95)

def main():
    d = date.today()
    gz = day_ganzhi(d)
    idx = d.weekday()
    topic, topic_desc = TOPICS[idx]
    wd = WEEKDAY_CN[idx]
    print(f"📅 {d} {wd} | 干支: {gz}日 | 主题: {topic}")

    # 1. 文案
    print("✍️ 生成文案...")
    text = gen_text(d, gz, topic, topic_desc)
    clean_len = len(text.replace('\n', '').replace(' ', ''))
    print(f"  字数: {clean_len}")

    md_path = OUT_DIR / f"朋友圈_{d.strftime('%Y%m%d')}_{gz}_{topic}.md"
    md_path.write_text(text, encoding='utf-8')
    print(f"  ✅ 保存: {md_path}")

    # 2. 配图
    print("🎨 生成配图...")
    img_dir = IMG_BASE / f"{d.isoformat()}_{gz}_{topic}"
    img_dir.mkdir(parents=True, exist_ok=True)
    img_path = img_dir / f"配图_{gz}_{topic}.jpg"
    gen_image(IMG_PROMPTS[idx] + NO_TEXT, img_path)
    overlay(img_path, f"{gz} 日 · {topic}", "福运堂 · 荣浩说易")
    print(f"  ✅ 保存: {img_path}")

    # 3. 复制到剪贴板并提示发送
    import subprocess
    print("📋 复制到剪贴板...")
    subprocess.run(['powershell', '-Command', f"Add-Type -AssemblyName System.Windows.Forms; [System.Windows.Forms.Clipboard]::SetImage([System.Drawing.Image]::FromFile('{img_path}'))"], check=False)
    
    # 4. 输出（供cron交付）
    print("\n" + "=" * 40)
    print(text)
    print(f"\nMEDIA:{img_path}")
    print("=" * 40)
    print("\n✅ 请在微信ClawBot聊天窗口按 Ctrl+V 粘贴发送")

if __name__ == '__main__':
    main()
