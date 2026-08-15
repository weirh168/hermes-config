#!/usr/bin/env python3
"""头条文章配图生成脚本（文章主题生图版）
- 读取文章内容 → 提取主题 → 生成3张配图 → OpenCV清除AI水印 → 插入docx
- 不添加任何品牌水印，原图直出
- 第三张图插在结尾段落上面（不是文档末尾）
"""
import sys, os, re, requests, cv2, numpy as np
from PIL import Image
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

API_KEY = "ark-0cb603fe-1016-49f6-99c0-42e184042243-dcf13"
API_URL = "https://ark.cn-beijing.volces.com/api/v3/images/generations"
HEADERS = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}

# ============================================================
# 1. 读取文章，提取主题生图
# ============================================================
def read_article_text(docx_path):
    doc = Document(docx_path)
    paragraphs = []
    for p in doc.paragraphs:
        text = p.text.strip()
        if text and not text.startswith('<!--') and not text.startswith('#'):
            paragraphs.append(text)
    return paragraphs, doc

def build_image_prompts(article_text):
    """根据文章内容生成3条配图描述"""
    # 提取关键主题词
    theme_keywords = []
    full_text = ' '.join(article_text[:10])
    
    if '周瑜' in full_text or '三国' in full_text:
        theme_keywords.append('三国文化')
    if '闷气' in full_text or '生气' in full_text or '情绪' in full_text:
        theme_keywords.append('中国风国画意境，留白')
    if '火' in full_text:
        theme_keywords.append('传统水墨写意')
    
    base_style = '中国风静物实景摄影风格，自然暖光，写实质感，高清，留白充足，画面干净没有文字'
    
    # 根据主题生成3个场景
    prompts = []
    
    if '周瑜' in full_text or '三国' in full_text:
        prompts = [
            f'书桌上放着一本泛黄的古籍《三国志》，旁边一支毛笔搁在砚台上，暖黄灯光下的中式书房角落，{base_style}',
            f'中式茶桌上一个青瓷茶杯冒着热气，旁边散落几页信纸，窗外透进来的午后阳光，安静克制的氛围，隐喻"有话说不出口"，{base_style}',
            f'案头一只香炉青烟袅袅，旁边放着一片枯荷叶，寓意"那口闷气吐出来是烟咽下去是毒"，{base_style}',
        ]
    elif '情绪' in full_text or '闷气' in full_text:
        prompts = [
            f'中式书桌上一个紫砂壶旁边放着半杯凉掉的茶，午后光影投射在木纹桌面上，安静的氛围，{base_style}',
            f'庭院石阶上一片枯黄的落叶，柔和侧逆光，中国传统美学的安静与克制，{base_style}',
            f'木案上一盏油灯微亮，旁边放着一卷展开的宣纸，纸上隐约可见墨迹，寓意"出口即是烟入肚即是毒"，{base_style}',
        ]
    else:
        prompts = [
            f'中式书房窗边一张木桌，晨光透过窗棂洒在桌面上，中国风静物实景，{base_style}',
            f'传统茶席上一个青花盖碗，侧逆光勾勒出温润的瓷器质感，留白充足，{base_style}',
            f'案头一尊太湖石摆件，午后柔和光线，东方美学极简构图，{base_style}',
        ]
    
    return prompts

# ============================================================
# 2. 生图 + 清除AI水印
# ============================================================
def gen_clean_image(prompt, output_path):
    """生成一张纯图：不含AI水印、不含品牌水印"""
    r = requests.post(API_URL, json={
        "model": "doubao-seedream-5-0-260128",
        "prompt": prompt, "n": 1, "size": "2k"
    }, headers=HEADERS, timeout=120)
    
    if r.status_code != 200:
        raise RuntimeError(f"API Error: {r.status_code} {r.text[:200]}")
    
    data = r.json().get('data', [])
    if not data:
        raise RuntimeError("No data in response")
    
    url = data[0].get('url', '')
    if not url:
        raise RuntimeError("No URL in response")
    
    img_data = requests.get(url, timeout=30).content
    with open(output_path, 'wb') as f:
        f.write(img_data)
    
    # OpenCV清除AI水印（右下角"由AI生成"标签）
    cv_img = cv2.cvtColor(cv2.imread(output_path), cv2.COLOR_BGR2RGB)
    h, w = cv_img.shape[:2]
    rw, rh = int(w * 0.35), int(h * 0.08)
    x1, y1 = w - rw, h - rh
    mask = np.zeros((h, w), dtype=np.uint8)
    expand = int(w * 0.02)
    mask[max(y1-expand,0):h, max(x1-expand,0):w] = 255
    bgr = cv2.cvtColor(np.array(cv_img), cv2.COLOR_RGB2BGR)
    result = cv2.inpaint(bgr, mask, inpaintRadius=5, flags=cv2.INPAINT_TELEA)
    Image.fromarray(cv2.cvtColor(result, cv2.COLOR_BGR2RGB)).save(output_path, quality=95)
    return output_path

# ============================================================
# 3. 插入docx
# ============================================================
def insert_image_after_paragraph(doc, pos, img_path, width_inches=4.5):
    """在指定段落后面插入图片"""
    para = doc.paragraphs[pos]
    # 在段落后面插入新段落
    new_para = para.insert_paragraph_after('')
    run = new_para.add_run()
    run.add_picture(img_path, width=Inches(width_inches))
    new_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    # 在图片前后各加一个空行
    spacer1 = para.insert_paragraph_after('')
    spacer1.space_after = Pt(6)
    return new_para

def has_last_para_tag(doc):
    """检查文档是否有<!--IMG3-->标记"""
    for p in doc.paragraphs:
        if '<!--IMG3-->' in p.text:
            return True
    return False

def gen_toutiao_docx(source_docx, output_docx):
    """根据文章内容生成3张图，插入docx"""
    paragraphs, doc = read_article_text(source_docx)
    full_text = paragraphs[0] if paragraphs else ""
    
    # 根据文章主题生成prompts
    prompts = build_image_prompts(paragraphs)
    
    # 生成3张图
    img_paths = []
    for i in range(3):
        out = f"/tmp/toutiao_img_{i+1}.png"
        print(f"🖼️  图{i+1}: {prompts[i][:60]}...")
        gen_clean_image(prompts[i], out)
        img_paths.append(out)
        print(f"   ✅ 完成")
    
    # 找占位符和结尾段落位置
    img1_idx = -1
    img2_idx = -1
    img3_idx = -1
    last_content_idx = -1
    total = len(doc.paragraphs)
    
    for i, p in enumerate(doc.paragraphs):
        text = p.text.strip()
        if text == '<!--IMG1-->':
            img1_idx = i
        elif text == '<!--IMG2-->':
            img2_idx = i
        elif '<!--IMG3-->' in text:
            img3_idx = i
        # 找最后一个有实际内容的段落（排除占位符、标签、空行）
        if text and not text.startswith('<!--') and not text.startswith('#'):
            last_content_idx = i
    
    # 插入图1
    if img1_idx >= 0:
        para = doc.paragraphs[img1_idx]
        para.clear()
        run = para.add_run()
        run.add_picture(img_paths[0], width=Inches(4.5))
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        print(f"   → 图1 插入位置: <!--IMG1-->")
    
    # 插入图2
    if img2_idx >= 0:
        para = doc.paragraphs[img2_idx]
        para.clear()
        run = para.add_run()
        run.add_picture(img_paths[1], width=Inches(4.5))
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        print(f"   → 图2 插入位置: <!--IMG2-->")
    
    # 插入图3 — 在结尾段落上面
    if img3_idx >= 0:
        # 如果有<!--IMG3-->占位符，替换它
        para = doc.paragraphs[img3_idx]
        para.clear()
        run = para.add_run()
        run.add_picture(img_paths[2], width=Inches(4.5))
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        print(f"   → 图3 插入位置: <!--IMG3-->")
    else:
        # 无占位符：在最后一个内容段落前面插入
        if last_content_idx > 0:
            # 在最后一个内容段前插入一个新段落作为图片
            ref_para = doc.paragraphs[last_content_idx]
            # 在ref_para前面插入一个空段落放图片
            new_para = ref_para.insert_paragraph_before('')
            run = new_para.add_run()
            run.add_picture(img_paths[2], width=Inches(4.5))
            new_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            print(f"   → 图3 插入位置: 结尾段落（{doc.paragraphs[last_content_idx].text.strip()[:30]}...）前面")
        else:
            # 保底：追加
            para = doc.add_paragraph()
            run = para.add_run()
            run.add_picture(img_paths[2], width=Inches(4.5))
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            print(f"   → 图3 插入位置: 末尾（保底）")
    
    doc.save(output_docx)
    print(f"\n✅ 头条文档已生成: {output_docx}")
    return output_docx

if __name__ == "__main__":
    # 从缓存找最新的docx
    cache_dir = "C:/Users/P15/AppData/Local/hermes/profiles/mingli/cache/documents/"
    docx_files = [f for f in os.listdir(cache_dir) if f.endswith('.docx')] if os.path.isdir(cache_dir) else []
    
    if len(sys.argv) > 1 and os.path.isfile(sys.argv[1]):
        source = sys.argv[1]
    elif docx_files:
        # 选最新的
        docx_files.sort(reverse=True)
        source = os.path.join(cache_dir, docx_files[0])
        print(f"📄 自动选择: {os.path.basename(source)}")
    else:
        print("❌ 找不到文档，请提供路径: python gen_toutiao_article.py <docx路径>")
        sys.exit(1)
    
    basename = os.path.splitext(os.path.basename(source))[0]
    out = f"/tmp/头条_{basename}_clean.docx"
    gen_toutiao_docx(source, out)
