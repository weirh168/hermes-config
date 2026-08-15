#!/usr/bin/env python3
"""每日公众号文章自动生成：文章+3张配图+去水印+存JSON"""
import json, os, requests, time, datetime, sys, subprocess

DEEPSEEK_KEY = open("C:/Users/P15/AppData/Local/hermes/deepseek.env").read().strip().strip('"').strip("'")
QWEN_KEY = None
with open("C:/Users/P15/AppData/Local/hermes/dashscope.env") as f:
    for line in f:
        if line.startswith("export DASHSCOPE_API_KEY="):
            QWEN_KEY = line.split("=", 1)[1].strip().strip('"').strip("'")
DOUBAO_MODEL = "doubao-seedream-5-0-lite-260128"
OUTPUT_DIR = "C:/Users/P15/AppData/Local/hermes/profiles/mingli/cache/daily_articles"
IMG_DIR = "C:/Users/P15/AppData/Local/hermes/profiles/mingli/cache/images"
GEN_IMAGE = "C:/Users/P15/AppData/Local/hermes/scripts/gen_clean_image.py"

os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(IMG_DIR, exist_ok=True)

# ─── 栏目表 ───
COLUMNS = {
    0: {"name": "一周能量提醒", "type": "科普", "style": "本周节气/五行趋势/能量提醒"},
    1: {"name": "命理案例分析", "type": "案例", "style": "真实客户脱敏案例+命理分析"},
    2: {"name": "风水布局",    "type": "改编", "style": "家居布局/空间优化实用建议"},
    3: {"name": "问答精选",    "type": "问答", "style": "粉丝提问+专业回答"},
    4: {"name": "知识科普",    "type": "科普", "style": "八字基础/十神/五行讲解"},
    5: {"name": "客户故事",    "type": "故事", "style": "客户咨询后的改变+感悟"},
    6: {"name": "本周合集+预告","type": "轻量", "style": "本周精华+下周预告"},
}

def get_column():
    """根据今天是周几确定栏目"""
    weekday = datetime.datetime.now().weekday()  # Mon=0
    return COLUMNS[weekday]

def call_qwen(prompt):
    """调用千问(qwen-plus)生成文章，比deepseek自然便宜"""
    headers = {"Authorization": f"Bearer {QWEN_KEY}", "Content-Type": "application/json"}
    data = {
        "model": "qwen-plus",
        "messages": [
            {"role": "system", "content": "你是荣浩说易的公众号写手。精通八字命理、风水布局、传统文化。\
公众号写作铁律（朋友圈风格适配版）：\
1. ❌ 不要列1234不要像教科书\
2. ✅ 每段必须有真实细节——谁、什么事、什么场景\
3. ✅ 专业知识点融入故事里讲，不单独讲解\
4. ✅ 可以用自嘲、吐槽、个人糗事\
5. ✅ 古文引用揉进段落，不单独成行\
6. ✅ 结尾留个钩子——让人想留言或转发\
7. ✅ 每句话都要有口语感，读出声来像本人说的\
\
风格参考：像跟熟人聊天，口语化，讲述真实的人和事。\
\
字数要求：1500-1800字。精炼不水。\
\
配图插入规则（非常重要）：\
文章写完后，在正文中标注3个【图N位置】标记，分别是：\
【图1位置】——放在开篇古文引子/钩子之后、主故事开始之前（约前20%）\
【图2位置】——放在核心建议/解决方案讲完之后、结果揭晓之前（约中段70%）\
【图3位置】——放在故事收尾之后、结尾感悟/互动之前（约末段90%）\
这三个标记必须嵌入正文自然断点处，不能堆在末尾。\
\
标题用【】格式。正文每段用空行分隔。"},\
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.75,
        "max_tokens": 3000
    }
    resp = requests.post(
        "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
        headers=headers, json=data, timeout=120
    )
    result = resp.json()
    if result.get("choices"):
        return result["choices"][0]["message"]["content"]
    raise Exception(f"千问API失败: {json.dumps(result, ensure_ascii=False)[:200]}")

def gen_image_caption(topic, style, position):
    """根据文章主题生成配图描述词"""
    prompts = {
        "场景": f"Chinese style illustration, {topic} theme, warm lighting, traditional aesthetic, soft colors, zen atmosphere, 900x600, NO watermark",
        "知识": f"Chinese style knowledge card, {topic} wisdom, elegant traditional border, warm beige background, clean layout, space for text, 900x600, NO watermark",
        "金句": f"Chinese calligraphy art background, {topic} theme, ink brush style, elegant minimalism, warm paper texture, 900x600, NO watermark",
    }
    return prompts.get(style, prompts["场景"])

def gen_image(prompt, filename):
    """调用豆包lite生图"""
    # 复用 gen_clean_image.py 的逻辑
    key = None
    with open("C:/Users/P15/AppData/Local/hermes/doubao.env") as f:
        for line in f:
            line = line.strip()
            if line.startswith("DOUBAO_API_KEY="):
                key = line.split("=", 1)[1].strip('"').strip("'")
                break
    
    if not key:
        print("❌ 豆包key不存在"); return None
    
    out_path = os.path.join(IMG_DIR, filename)
    try:
        resp = requests.post(
            "https://ark.cn-beijing.volces.com/api/v3/images/generations",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json={"model": DOUBAO_MODEL, "prompt": prompt, "n": 1, "size": "1920x1920", "response_format": "url"},
            timeout=120
        )
        data = resp.json()
        if data.get("data") and len(data["data"]) > 0:
            url = data["data"][0].get("url")
            if url:
                img_data = requests.get(url, timeout=30).content
                with open(out_path, "wb") as f:
                    f.write(img_data)
                print(f"  ✅ 生图: {filename} ({len(img_data)} bytes)")
                return out_path
        print(f"  ❌ 生图失败: {json.dumps(data, ensure_ascii=False)[:150]}")
    except Exception as e:
        print(f"  ❌ 生图异常: {e}")
    return None

def brand_image(img_path):
    """盖品牌印章"""
    result = subprocess.run(
        ["python3", "C:/Users/P15/AppData/Local/hermes/scripts/apply_brand_stamp.py", img_path],
        capture_output=True, text=True, timeout=30
    )
    branded_path = img_path.replace(".png", "_branded.png")
    if os.path.exists(branded_path):
        print(f"  ✅ 品牌印章: {os.path.basename(branded_path)}")
        return branded_path
    print(f"  ⚠️ 品牌印章异常，用原图")
    return img_path

# ═══ 主流程 ═══
today = datetime.date.today()
col = get_column()

print(f"\n{'='*50}")
print(f"📅 {today} ({['周一','周二','周三','周四','周五','周六','周日'][today.weekday()]})")
print(f"📝 栏目: {col['name']} ({col['type']})")
print(f"{'='*50}\n")

# 第1步：生成文章
print("🔄 第1步：生成文章...")
prompt = f"""
今天是{today}，{['周一','周二','周三','周四','周五','周六','周日'][today.weekday()]}。
公众号栏目：{col['name']}
内容类型：{col['type']}
风格要求：{col['style']}

请写一篇适合公众号发布的文章：
- 标题：【】格式，不含敏感词（八字/命理/风水/算命/财运/桃花运）
|- 正文1500-1800字，精炼不废话，像跟朋友聊天一样讲故事，每段都要有真实案例或亲身经历
|- 口语化，有个人经历融入
|- 如果是改编类型，用"古书有云"开头，不要出现具体人名
|- 在正文自然断点处嵌入【图1位置】【图2位置】【图3位置】标记（不是堆在末尾！）
|- 结尾自然收尾在个人感悟上，不做硬广
"""

article_text = call_qwen(prompt)
print(f"✅ 文章生成完成 ({len(article_text)}字)")
print(f"   标题: {article_text.split(chr(10))[0][:60]}")

# 第2步：生成3张配图
print("\n🔄 第2步：生成配图...")

image_styles = [("场景", "首段场景图"), ("知识", "中段知识卡"), ("金句", "末段金句卡")]
image_paths = []

for i, (style, desc) in enumerate(image_styles, 1):
    img_name = f"article_{today.strftime('%Y%m%d')}_{i}.png"
    print(f"  图{i}({desc})...")
    
    caption_prompt = gen_image_caption(col["name"], style, i)
    img_path = gen_image(caption_prompt, img_name)
    
    if img_path:
        branded_path = brand_image(img_path)
        image_paths.append(branded_path)
    else:
        print(f"  ⚠️ 图{i}生成失败，跳过")
    time.sleep(2)

# 第3步：存JSON
print("\n🔄 第3步：保存JSON...")

article_data = {
    "date": str(today),
    "weekday": ['周一','周二','周三','周四','周五','周六','周日'][today.weekday()],
    "column": col["name"],
    "type": col["type"],
    "article": article_text,
    "images": image_paths,
    "images_count": len(image_paths),
    "generated_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
}

json_path = os.path.join(OUTPUT_DIR, f"{today.strftime('%Y%m%d')}.json")
with open(json_path, "w", encoding="utf-8") as f:
    json.dump(article_data, f, ensure_ascii=False, indent=2)

print(f"✅ JSON已保存: {json_path}")
print(f"   文章字数: {len(article_text)}")
print(f"   配图数量: {len(image_paths)}")

# 第4步：生成带配图的docx
print("\n🔄 第4步：生成docx...")
import subprocess, shutil
docx_result = subprocess.run(
    ["python3", "C:/Users/P15/AppData/Local/hermes/scripts/gen_docx.py", today.strftime('%Y%m%d')],
    capture_output=True, text=True, timeout=60
)
print(docx_result.stdout)
if docx_result.returncode != 0:
    print(f"  ⚠️ docx生成异常: {docx_result.stderr[:200]}")

# 第5步：一鱼多吃 → 多平台自动改写（头条+小红书）
print("\n🔄 第5步：一鱼多吃→多平台改写...")
multi_result = subprocess.run(
    ["python3", "C:/Users/P15/AppData/Local/hermes/scripts/multi_platform_adapt.py", today.strftime('%Y%m%d')],
    capture_output=True, text=True, timeout=600
)
for line in multi_result.stdout.strip().split("\n"):
    print(f"  {line}")
if multi_result.returncode != 0:
    print(f"  ⚠️ 多平台改写异常: {multi_result.stderr[:200]}")

# 第6步：清理临时文件
for i, img_path in enumerate(image_paths, 1):
    orig = img_path.replace("_branded.png", ".png")
    if os.path.exists(orig) and img_path != orig:
        os.remove(orig)
        print(f"  🗑️ 清理: {os.path.basename(orig)}")

print(f"\n{'='*50}")
print(f"🎯 完成！推送审核时会发到微信")
print(f"{'='*50}")
