#!/usr/bin/env python3
"""
拍照风水评估报告生成器
拍照 → 视觉识别 → 风水分析 → DOCX评估报告

用法:
  python fs_assess.py 照片路径                    # 分析单张照片
  python fs_assess.py 照片1.jpg 照片2.jpg         # 多角度分析
  python fs_assess.py 照片.jpg --room 客厅       # 指定空间类型
  python fs_assess.py 照片.jpg --open            # 生成后打开DOCX
"""

import sys, os, re, json, base64, time, subprocess
from datetime import datetime

# ============ 配置 ============
REPORT_DIR = "E:/课程/待发布"
KB_DIR = "E:/课程/国学风水知识库"
IMG_DIR = "E:/课程/风水评估图片"
DEEPSEEK_KEY = "sk-7ce75c2a9b88466da92499905dad6848"
DEEPSEEK_URL = "https://api.deepseek.com/v1"

# 通义千问VL视觉key（替代Kimi，已验证可用）
VISION_KEY = "sk-ws-H.REHYMEE.lS6h.MEYCIQCyz-YkIxMAcmZKehxKziYOT2WSW2rMtMkkeA0br3_BIgIhAIYjGeGGmNAPAiPOcsR4FgsvpgJ2NNx93_Cj4z3o7CRh"
VISION_API = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
VISION_MODEL = "qwen-vl-plus"

ROOM_TYPES = {
    "客厅": "客厅/起居室",
    "卧室": "卧室/睡房",
    "厨房": "厨房/灶房",
    "办公室": "办公室/写字间",
    "店铺": "商铺/门店",
    "餐厅": "餐厅/饭店",
    "阳台": "阳台/露台",
    "大门": "大门/入口",
    "院子": "院子/庭院",
}


# ============ 步骤1: 视觉识别 ============
def vision_analyze(img_path, room_type="客厅"):
    """用通义千问VL视觉分析照片中的风水要素"""
    if not os.path.exists(img_path):
        return None, f"❌ 图片不存在: {img_path}"
    
    # 读取图片
    with open(img_path, "rb") as f:
        img_b64 = base64.b64encode(f.read()).decode()
    
    img_size_mb = len(img_b64) * 3 / 4 / 1024 / 1024
    if img_size_mb > 15:
        return None, f"❌ 图片太大 ({img_size_mb:.1f}MB > 15MB)"
    
    print(f"   🖼️  图片 {os.path.basename(img_path)} ({img_size_mb:.1f}MB)")
    
    # 构建风水分析提示词
    prompt = f"""你是一位专业的形家风水师，请从风水角度详细分析这张{room_type}照片。

请按以下结构分析，用JSON格式返回：

1. 空间格局评分（优/良/中/差）：
   - 方正度（是否方正，缺角情况）
   - 明堂（明堂是否开阔）
   - 采光（光线是否充足）

2. 关键风水要素分析：
   - 财位分析（明财位位置、状态）
   - 水火关系（厨房/卫生间/水的位置）
   - 煞气分析（横梁压顶、尖角冲射、门冲等）
   - 动线分析（进出路线是否顺畅）

3. 改善建议（3-5条具体可操作的建议）

请直接返回JSON，格式如下：
{{
  "整体评分": "优/良/中/差",
  "方正度": "优/良/中/差",
  "明堂": "优/良/中/差",
  "采光": "优/良/中/差",
  "财位分析": "描述文字",
  "水火关系": "描述文字",
  "煞气分析": "描述文字或'无'",
  "动线分析": "描述文字",
  "改善建议": ["建议1", "建议2", "建议3"],
  "整体评语": "一段总体评价"
}}"""

    # 调用通义千问VL视觉API
    import urllib.request as ur
    req = ur.Request(
        VISION_API,
        data=json.dumps({
            "model": VISION_MODEL,
            "messages": [{
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"}},
                    {"type": "text", "text": prompt}
                ]
            }],
            "max_tokens": 2000,
            "temperature": 0.3
        }).encode(),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {VISION_KEY}"
        },
        method="POST"
    )
    with ur.urlopen(req, timeout=60) as resp:
        result = json.loads(resp.read())
    
    content = result["choices"][0]["message"]["content"]
    
    # 尝试提取JSON
    json_match = re.search(r'\{.*\}', content, re.DOTALL)
    if json_match:
        return json.loads(json_match.group()), None
    return {"raw": content}, None


# ============ 步骤2: 风水深度解读 ============
def fengshui_analysis(vision_data, room_type="客厅"):
    """用DeepSeek结合知识库做风水深度解读"""
    if not vision_data:
        return None, "无视觉数据"
    
    try:
        # 构建分析prompt
        prompt = f"""你是一位专业的形家风水师，结合以下视觉分析数据，为客户的{room_type}出具风水评估报告。

视觉分析数据:
{json.dumps(vision_data, ensure_ascii=False, indent=2)}

请撰写一份专业、通俗易懂的风水评估报告，包含：
1. 整体评分及说明
2. 各维度详细分析（格局、财位、水火、煞气、采光）
3. 存在的风水问题（每项附改善建议）
4. 总结

请用福运堂风格撰写：口语化、有案例感、可操练的改善方法。"""
        
        import urllib.request as ur
        req = ur.Request(
            DEEPSEEK_URL + "/chat/completions",
            data=json.dumps({
                "model": "deepseek-v4-flash",
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 3000,
                "temperature": 0.7
            }).encode(),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {DEEPSEEK_KEY}"
            },
            method="POST"
        )
        with ur.urlopen(req, timeout=60) as resp:
            result = json.loads(resp.read())
        
        report_text = result["choices"][0]["message"]["content"]
        
        # 提取评分
        score_map = {"优": 5, "良": 4, "中": 3, "差": 2}
        overall = vision_data.get("整体评分", "中")
        score = score_map.get(overall, 3)
        
        return {
            "report": report_text,
            "score": score,
            "score_text": overall,
            "items": vision_data
        }, None
        
    except Exception as e:
        return None, f"分析失败: {e}"


# ============ 步骤3: 生成DOCX报告 ============
def generate_report(data, img_path, room_type="客厅", open_docx=False):
    """生成DOCX风水评估报告"""
    os.makedirs(REPORT_DIR, exist_ok=True)
    
    now = datetime.now().strftime("%Y%m%d_%H%M")
    safe_name = f"{room_type}风水评估报告_{now}"
    docx_path = os.path.join(REPORT_DIR, f"{safe_name}.docx")
    
    try:
        from docx import Document
        from docx.shared import Inches, Pt, RGBColor
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        
        doc = Document()
        
        # 设置字体
        style = doc.styles['Normal']
        style.font.name = '微软雅黑'
        style.font.size = Pt(11)
        
        # ===== 封面 =====
        title = doc.add_heading(f"{room_type}风水评估报告", level=1)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        info = doc.add_paragraph()
        info.alignment = WD_ALIGN_PARAGRAPH.CENTER
        info.add_run(f"评估日期: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n").font.size = Pt(9)
        info.add_run(f"评估人: 福运堂风水AI").font.size = Pt(9)
        
        doc.add_page_break()
        
        # ===== 评分总览 =====
        doc.add_heading("一、整体评分", level=2)
        
        score_text = data.get("score_text", "中")
        items = data.get("items", {})
        
        # 评分表
        score_items = [
            ("整体评分", score_text, data.get("score", 3)),
            ("方正度", items.get("方正度", "—"), 0),
            ("明堂", items.get("明堂", "—"), 0),
            ("采光", items.get("采光", "—"), 0),
        ]
        
        table = doc.add_table(rows=len(score_items)+1, cols=3, style='Light Grid')
        table.cell(0, 0).text = "评估项目"
        table.cell(0, 1).text = "评级"
        table.cell(0, 2).text = "状态"
        
        for i, (name, rating, _) in enumerate(score_items, 1):
            table.cell(i, 0).text = name
            table.cell(i, 1).text = rating
            status = "✅" if rating == "优" else "⚠️" if rating == "良" else "❌" if rating in ("差","中") else "—"
            table.cell(i, 2).text = status
        
        # ===== 详细分析 =====
        doc.add_heading("二、各要素分析", level=2)
        
        analysis_items = [
            ("💰 财位分析", items.get("财位分析", "")),
            ("💧 水火关系", items.get("水火关系", "")),
            ("⚡ 煞气分析", items.get("煞气分析", "")),
            ("🚶 动线分析", items.get("动线分析", "")),
        ]
        
        for title_text, content in analysis_items:
            if content and content != "无":
                doc.add_heading(title_text, level=3)
                
                # 判断好坏
                is_bad = any(kw in content for kw in ["不佳", "问题", "不好", "差", "煞", "冲", "压"])
                icon = "⚠️" if is_bad else "✅"
                
                p = doc.add_paragraph(f"{icon} {content}")
        
        # ===== 改善建议 =====
        doc.add_heading("三、改善建议", level=2)
        
        suggestions = items.get("改善建议", [])
        if suggestions:
            for s in suggestions:
                doc.add_paragraph(f"• {s}", style='List Bullet')
        else:
            doc.add_paragraph("暂无明显需要改善之处。")
        
        # ===== 详细报告 =====
        doc.add_heading("四、详细评估报告", level=2)
        
        report_text = data.get("report", "")
        for para_text in report_text.split('\n'):
            para_text = para_text.strip()
            if not para_text:
                continue
            if para_text.startswith('# ') or para_text.startswith('## '):
                level = 2 if para_text.startswith('## ') else 1
                doc.add_heading(para_text.lstrip('#').strip(), level=level)
            else:
                doc.add_paragraph(para_text)
        
        # 保存
        doc.save(docx_path)
        
        size = os.path.getsize(docx_path)
        print(f"✅ 报告已生成: {docx_path} ({size//1024}KB)")
        
        # 打开
        if open_docx:
            try:
                subprocess.run(['python3', 'C:/Users/P15/AppData/Local/hermes/scripts/open_wps.py', docx_path], timeout=5)
            except:
                print("  ⚠️ WPS打开失败")
        
        return docx_path
        
    except Exception as e:
        print(f"❌ DOCX生成失败: {e}")
        return None


# ============ 主流程 ============
def main():
    if len(sys.argv) < 2 or sys.argv[1] in ('-h', '--help'):
        print(__doc__)
        return
    
    # 解析参数
    img_paths = []
    room_type = "客厅"
    open_docx = False
    
    i = 1
    while i < len(sys.argv):
        arg = sys.argv[i]
        if arg == '--room' and i+1 < len(sys.argv):
            room_type = sys.argv[i+1]
            i += 2
        elif arg == '--open':
            open_docx = True
            i += 1
        elif arg.startswith('-'):
            i += 1
        else:
            img_paths.append(arg)
            i += 1
    
    if not img_paths:
        print("❌ 请指定照片路径")
        return
    
    # 创建图片保存目录
    os.makedirs(IMG_DIR, exist_ok=True)
    
    print(f"\n{'='*60}")
    print(f"📸 风水评估: {room_type}")
    print(f"🖼️  照片: {len(img_paths)}张")
    print(f"{'='*60}\n")
    
    # 步骤1: 视觉识别
    print("🔍 步骤1: 视觉识别中...")
    all_vision = {}
    
    for img_path in img_paths:
        print(f"   分析: {os.path.basename(img_path)}")
        result, error = vision_analyze(img_path, room_type)
        
        if error:
            print(f"   ❌ {error}")
            if "Kimi" in error:
                print("   ⚠️ 需要配置Kimi视觉Key才能使用拍照分析功能")
            return
        if result:
            print(f"   ✅ 识别完成")
            all_vision.update(result)
    
    if not all_vision:
        print("❌ 视觉识别无结果")
        return
    
    print(f"\n📊 步骤2: 风水深度解读中...")
    analysis, error = fengshui_analysis(all_vision, room_type)
    
    if error:
        print(f"   ❌ {error}")
        return
    
    print(f"   ✅ 分析完成 (评分: {analysis.get('score_text', '?')})")
    
    print(f"\n📄 步骤3: 生成评估报告...")
    docx_path = generate_report(analysis, img_paths[0], room_type, open_docx)
    
    if docx_path:
        print(f"\n{'='*60}")
        print(f"✅ 风水评估报告已生成")
        print(f"📁 {docx_path}")
        print(f"{'='*60}")
    else:
        print(f"\n❌ 报告生成失败")


if __name__ == "__main__":
    main()
