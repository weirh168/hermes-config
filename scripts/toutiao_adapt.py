#!/usr/bin/env python3
"""一鱼多吃：公众号文章 → 头条版改写 + 配图 + docx + 推微信"""
import json, os, requests, time, datetime, subprocess, re, sys

QWEN_KEY = None
with open("C:/Users/P15/AppData/Local/hermes/dashscope.env") as f:
    for line in f:
        if line.startswith("export DASHSCOPE_API_KEY="):
            QWEN_KEY = line.split("=", 1)[1].strip().strip('"').strip("'")

DOUBAO_MODEL = "doubao-seedream-5-0-lite-260128"
OUTPUT_DIR = "C:/Users/P15/AppData/Local/hermes/profiles/mingli/cache/daily_articles"
IMG_DIR = "C:/Users/P15/AppData/Local/hermes/profiles/mingli/cache/images"
os.makedirs(IMG_DIR, exist_ok=True)

def call_qwen(prompt, system):
    headers = {"Authorization": f"Bearer {QWEN_KEY}", "Content-Type": "application/json"}
    data = {"model": "qwen-plus", "messages": [
        {"role": "system", "content": system},
        {"role": "user", "content": prompt}
    ], "temperature": 0.7, "max_tokens": 3000}
    resp = requests.post("https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
                         headers=headers, json=data, timeout=180)
    result = resp.json()
    return result["choices"][0]["message"]["content"]

def gen_image(prompt, filename):
    key = None
    with open("C:/Users/P15/AppData/Local/hermes/doubao.env") as f:
        for line in f:
            if line.startswith("DOUBAO_API_KEY="):
                key = line.split("=", 1)[1].strip().strip('"').strip("'")
    out_path = os.path.join(IMG_DIR, filename)
    try:
        resp = requests.post("https://ark.cn-beijing.volces.com/api/v3/images/generations",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json={"model": DOUBAO_MODEL, "prompt": prompt, "n": 1, "size": "1920x1920", "response_format": "url"},
            timeout=120)
        url = resp.json()["data"][0]["url"]
        img_data = requests.get(url, timeout=30).content
        with open(out_path, "wb") as f:
            f.write(img_data)
        print(f"  ✅ 生图: {filename}")
        return out_path
    except Exception as e:
        print(f"  ❌ 生图异常: {e}")
        return None

def brand_image(img_path):
    r = subprocess.run(["python3", "C:/Users/P15/AppData/Local/hermes/scripts/apply_brand_stamp.py", img_path],
                       capture_output=True, text=True, timeout=30)
    branded = img_path.replace(".png", "_branded.png")
    return branded if os.path.exists(branded) else img_path

def gen_toutiao_docx(article_text, img_paths, output_path):
    from docx import Document
    from docx.shared import Pt, RGBColor, Inches, Emu
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn
    
    img_map = {}
    for i, p in enumerate(img_paths, 1):
        img_map[f"<!--IMG{i}-->"] = p
    
    doc = Document()
    section = doc.sections[0]
    section.page_width = Emu(11906000)
    section.page_height = Emu(16838000)
    
    style = doc.styles["Normal"]
    style.font.name = "微软雅黑"
    style.font.size = Pt(11)
    style.paragraph_format.line_spacing = 1.5
    try:
        style.element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")
    except:
        pass
    
    title_done = False
    for line in article_text.strip().split("\n"):
        ls = line.strip()
        if not ls:
            continue
        if not title_done:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(12)
            r = p.add_run(ls)
            r.font.size = Pt(18); r.font.bold = True
            r.font.color.rgb = RGBColor(0x1E, 0x3A, 0x5F)
            title_done = True
            continue
        if ls in img_map and os.path.exists(img_map[ls]):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(6)
            p.add_run().add_picture(img_map[ls], width=Inches(5.5))
            continue
        if ls.startswith("#"):
            p = doc.add_paragraph()
            r = p.add_run(ls)
            r.font.size = Pt(10)
            r.font.color.rgb = RGBColor(0x66, 0x66, 0x66)
            continue
        p = doc.add_paragraph(ls)
        p.paragraph_format.first_line_indent = Pt(22)
        p.paragraph_format.line_spacing = 1.5
    
    doc.add_paragraph("")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = p.add_run("—— 荣浩说易 · 福运堂")
    r.font.size = Pt(10)
    r.font.color.rgb = RGBColor(0x66, 0x66, 0x66)
    doc.save(output_path)
    print(f"✅ DOCX: {output_path}")

# ═══ 主流程 ═══
today = sys.argv[1] if len(sys.argv) > 1 else datetime.date.today().strftime("%Y%m%d")

# 读公众号文章
json_path = os.path.join(OUTPUT_DIR, f"{today}.json")
if not os.path.exists(json_path):
    print(f"❌ 公众号文章JSON不存在: {json_path}")
    sys.exit(1)

with open(json_path) as f:
    gzh_data = json.load(f)

original = gzh_data["article"]
print(f"📰 公众号原文: {len(original)}字")

# 第1步：千问改写头条版
print("\n🔄 第1步：改写头条版...")
system = """你是荣浩说易的头条号写手。擅长改写。
【头条规则】①不用"风水"用"空间布局/家居美学" ②禁用"八字/命理/算命" ③无确定性断言 ④无恐吓引导 ⑤标题不用【】 ⑥结尾3-5个标签
【10模块结构】标题→金句→痛点排比(3个"你是不是")→个人故事(140-180字)→心理洞察(后来我才明白)→古人故事→典籍引用→情绪升华→自测3题+行动清单3条→评论区钩子+标签
【过渡句】故事→心理：「后来我才明白」 心理→古人：「两百年前」 古人→典籍：「有句话我背了很多年」 升华→方法：「说点实际能用的」
字数1400-1500字。嵌入<!--IMG1--><!--IMG2--><!--IMG3-->占位。"""

prompt = f"请把这篇公众号文章改写成头条格式。保持主题一致，重新组织为10模块结构。\n\n原文：\n{original}"
toutiao_article = call_qwen(prompt, system)
print(f"✅ 改写完成: {len(toutiao_article)}字")

# 第2步：生3张头条配图
print("\n🔄 第2步：生成配图...")
img_prompts = [
    "realistic interior photography, messy cramped hallway entrance, stacked cardboard boxes and clutter, narrow dark corridor, dim shadowy lighting, tense atmosphere, high contrast, 1920x1920",
    "realistic interior photography, clean spacious hallway with floating cabinet, warm soft lighting from wall lamp, oval mirror, small sansevieria plant, calm zen atmosphere, 1920x1920",
    "realistic interior photography, warm cozy home entrance, gentle golden hour sunlight, keys on wall hook, warm wooden floor, welcoming home feeling, 1920x1920",
]
img_paths = []
for i, p in enumerate(img_prompts, 1):
    fn = f"toutiao_{today}_{i}.png"
    print(f"  图{i}...")
    raw = gen_image(p, fn)
    if raw:
        branded = brand_image(raw)
        img_paths.append(branded)
        if raw != branded and os.path.exists(raw):
            os.remove(raw)
        time.sleep(3)

# 第3步：生成docx
print("\n🔄 第3步：生成docx...")
docx_path = os.path.join(OUTPUT_DIR, f"{today}_头条文章.docx")
gen_toutiao_docx(toutiao_article, img_paths, docx_path)

# 第4步：复制到/tmp供MEDIA发送
send_path = f"/tmp/{today}_头条文章.docx"
import shutil
shutil.copy2(docx_path, send_path)
print(f"\n✅ 全部完成！发送路径: {send_path}")
print(f"   字数: {len(toutiao_article)}")
print(f"   配图: {len(img_paths)}张")
print(f"   docx: {docx_path}")
print(f"\n📲 用 MEDIA:{send_path} 发到微信")
