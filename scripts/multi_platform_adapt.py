#!/usr/bin/env python3
"""一鱼多吃：公众号文章 → 头条版 + 小红书版 自动改写+配图+docx"""
import json, os, requests, time, datetime, subprocess, sys

# ─── API配置 ───
QWEN_KEY = None
with open("C:/Users/P15/AppData/Local/hermes/dashscope.env") as f:
    for line in f:
        if line.startswith("export DASHSCOPE_API_KEY="):
            QWEN_KEY = line.split("=", 1)[1].strip().strip('"').strip("'")

DOUBAO_MODEL = "doubao-seedream-5-0-lite-260128"
OUTPUT_DIR = "C:/Users/P15/AppData/Local/hermes/profiles/mingli/cache/daily_articles"
IMG_DIR = "C:/Users/P15/AppData/Local/hermes/profiles/mingli/cache/images"
os.makedirs(IMG_DIR, exist_ok=True)

# ─── 平台配置 ───
PLATFORMS = {
    "toutiao": {
        "suffix": "头条文章",
        "img_prefix": "toutiao",
        "word_count": "1400-1500字",
        "system_prompt": """你是荣浩说易的头条号写手。擅长把公众号文章改写成今日头条爆款格式。
【头条规则】①不用"风水"用"空间布局/家居美学" ②禁用"八字/命理/算命" ③无确定性断言 ④无恐吓引导 ⑤标题不用【】 ⑥结尾3-5个标签
【10模块结构】标题→金句→痛点排比(3个"你是不是")→个人故事(140-180字)→心理洞察(后来我才明白)→古人故事→典籍引用→情绪升华→自测3题+行动清单3条→评论区钩子+标签
【过渡句】故事→心理：「后来我才明白」 心理→古人：「两百年前」 古人→典籍：「有句话我背了很多年」 升华→方法：「说点实际能用的」
字数1400-1500字。嵌入<!--IMG1--><!--IMG2--><!--IMG3-->占位。""",
        "img_prompts": [
            "realistic interior photography, messy cramped hallway entrance, stacked cardboard boxes and clutter, narrow dark corridor, dim shadowy lighting, tense atmosphere, high contrast, 1920x1920",
            "realistic interior photography, clean spacious hallway with floating cabinet, warm soft lighting from wall lamp, oval mirror, small sansevieria plant, calm zen atmosphere, 1920x1920",
            "realistic interior photography, warm cozy home entrance, gentle golden hour sunlight, keys on wall hook, warm wooden floor, welcoming home feeling, 1920x1920",
        ]
    },
    "xiaohongshu": {
        "suffix": "小红书笔记",
        "img_prefix": "xhs",
        "word_count": "500-800字",
        "system_prompt": """你是荣浩说易的小红书写手。擅长把文章改写成小红书"种草"风格。
【小红书规则】①绝对不出现：风水/八字/命理/算命/财运/桃花运 ②风水→空间布局/家居美学 ③无确定性断言 ④无恐吓引导 ⑤无个人测算暗示
【小红书风格】①标题：数字+痛点/反差 ②短句短段每段≤3行 ③大量emoji🏠✨✅💡🔑 ④种草感：像跟闺蜜聊天 ⑤字数500-800字，精炼不废话 ⑥结尾8-15个标签
嵌入<!--IMG1--><!--IMG2--><!--IMG3-->配图占位。""",
        "img_prompts": [
            "Aesthetic interior photography, messy cluttered hallway entrance with boxes and shoes, natural daylight, realistic home scene, clean composition, pastel tones, 1920x1920",
            "Aesthetic interior photography, clean minimal hallway entrance with floating cabinet, warm wooden tones, oval mirror, small green plant, soft natural lighting, cozy home decor style, 1920x1920",
            "Aesthetic interior photography, warm cozy entrance hall, golden hour sunlight streaming in, keys on hook, rubber mat, indoor plant, peaceful home atmosphere, 1920x1920",
        ]
    }
}

# ─── 工具函数 ───
def call_qwen(prompt, system):
    headers = {"Authorization": f"Bearer {QWEN_KEY}", "Content-Type": "application/json"}
    data = {"model": "qwen-plus", "messages": [
        {"role": "system", "content": system},
        {"role": "user", "content": prompt}
    ], "temperature": 0.75, "max_tokens": 3000}
    resp = requests.post("https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
                         headers=headers, json=data, timeout=180)
    return resp.json()["choices"][0]["message"]["content"]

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
        return out_path
    except Exception as e:
        print(f"  ❌ 生图异常: {e}")
        return None

def brand_image(img_path):
    r = subprocess.run(["python3", "C:/Users/P15/AppData/Local/hermes/scripts/apply_brand_stamp.py", img_path],
                       capture_output=True, text=True, timeout=30)
    branded = img_path.replace(".png", "_branded.png")
    return branded if os.path.exists(branded) else img_path

def gen_docx(article_text, img_paths, output_path, title_size=18):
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
            # 清理标题前缀
            ls_clean = ls.replace("标题：", "").replace("标题：  ", "").strip()
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(12)
            r = p.add_run(ls_clean)
            r.font.size = Pt(title_size); r.font.bold = True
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
            r = p.add_run(ls); r.font.size = Pt(10)
            r.font.color.rgb = RGBColor(0x66, 0x66, 0x66)
            continue
        p = doc.add_paragraph(ls)
        p.paragraph_format.first_line_indent = Pt(22)
        p.paragraph_format.line_spacing = 1.5
    
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = p.add_run("—— 荣浩说易 · 福运堂")
    r.font.size = Pt(10)
    r.font.color.rgb = RGBColor(0x66, 0x66, 0x66)
    doc.save(output_path)
    return output_path

# ═══ 主流程 ═══
today = sys.argv[1] if len(sys.argv) > 1 else datetime.date.today().strftime("%Y%m%d")
platforms_to_run = sys.argv[2:] if len(sys.argv) > 2 else ["toutiao", "xiaohongshu"]

# 读公众号文章
json_path = os.path.join(OUTPUT_DIR, f"{today}.json")
if not os.path.exists(json_path):
    print(f"❌ 公众号文章JSON不存在: {json_path}")
    sys.exit(1)

with open(json_path) as f:
    gzh_data = json.load(f)

original = gzh_data["article"]
print(f"📰 公众号原文: {len(original)}字\n")

for platform in platforms_to_run:
    if platform not in PLATFORMS:
        print(f"❌ 未知平台: {platform}")
        continue
    
    cfg = PLATFORMS[platform]
    print(f"{'='*50}")
    print(f"📱 改写为 {platform}({cfg['suffix']})")
    print(f"{'='*50}")
    
    # 第1步：改写
    print(f"\n🔄 千问改写...")
    prompt = f"请把这篇公众号文章改写成{platform}格式。保持主题一致。\n\n原文：\n{original}"
    article = call_qwen(prompt, cfg["system_prompt"])
    print(f"✅ 完成: {len(article)}字")
    
    # 第2步：生配图
    print(f"\n🔄 生成配图...")
    img_paths = []
    for i, p in enumerate(cfg["img_prompts"], 1):
        fn = f"{cfg['img_prefix']}_{today}_{i}.png"
        print(f"  图{i}...")
        raw = gen_image(p, fn)
        if raw:
            branded = brand_image(raw)
            img_paths.append(branded)
            if raw != branded and os.path.exists(raw):
                os.remove(raw)
            time.sleep(3)
    print(f"✅ {len(img_paths)}张配图")
    
    # 第3步：生成docx
    print(f"\n🔄 生成docx...")
    docx_name = f"{today}_{cfg['suffix']}.docx"
    docx_path = os.path.join(OUTPUT_DIR, docx_name)
    gen_docx(article, img_paths, docx_path)
    print(f"✅ {docx_path}")
    
    # 复制到/tmp供MEDIA发送
    send_path = f"/tmp/{docx_name}"
    import shutil
    shutil.copy2(docx_path, send_path)
    print(f"📲 MEDIA:{send_path}")
    
print(f"\n{'='*50}")
print(f"🎯 全部完成！共改写 {len(platforms_to_run)} 个平台")
print(f"{'='*50}")
