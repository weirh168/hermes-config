#!/usr/bin/env python3
"""检查v3版本图片目录并重新生成缺失的docx"""
from pathlib import Path
from docx import Document
from docx.shared import Inches

OUTPUT_DIR = Path(r"C:/Users/P15/Desktop/浩说心语")
IMG_BASE = Path(r"E:/输出文章/图片")

def find_images(topic_name):
    """查找主题的图片"""
    patterns = [
        f"{topic_name}_插图",
        f"{topic_name}_v3_插图",
        f"{topic_name}_v4热点版_插图",
    ]
    imgs = []
    for pattern in patterns:
        folder = IMG_BASE / pattern
        if folder.exists():
            for i in range(1, 4):
                for suffix in ["开头", "中间", "结尾"]:
                    for ext in [".jpg", ".png"]:
                        f = folder / f"插图{i}_{suffix}{ext}"
                        if f.exists():
                            imgs.append(str(f))
                            break
    return imgs[:3]

def main():
    print("=" * 60)
    print("检查图片目录并补全docx")
    print("=" * 60)
    
    # v3版本列表
    v3_articles = [
        ("中年失业", "头条_中年失业_0812_v3"),
        ("中年失业", "头条_中年失业_0822_v3"),
        ("负债逆袭", "头条_负债逆袭_0813_v3"),
        ("负债逆袭", "头条_负债逆袭_v3"),
        ("婚姻危机", "头条_婚姻危机_0814_v3"),
        ("子女焦虑", "头条_子女焦虑_0815_v3"),
        ("父母养老", "头条_父母养老_0816_v3"),
        ("职场内耗", "头条_职场内耗_0817_v3"),
        ("原生家庭", "头条_原生家庭_0818_v3"),
        ("健康危机", "头条_健康危机_0819_v3"),
        ("漂泊孤独", "头条_漂泊孤独_0820_v3"),
        ("转型失败", "头条_转型失败_0821_v3"),
    ]
    
    for topic, prefix in v3_articles:
        md_file = OUTPUT_DIR / f"{prefix}.md"
        if not md_file.exists():
            print(f"\n⏭️ {prefix}: md不存在")
            continue
        
        docx_file = OUTPUT_DIR / f"{prefix}_最终版.docx"
        if docx_file.exists():
            print(f"\n✅ {prefix}: 已存在")
            continue
        
        # 找图片
        imgs = find_images(topic)
        print(f"\n📷 {prefix}: 找到{len(imgs)}张图")
        
        if len(imgs) < 3:
            print(f"    ⚠️ 图片不足，跳过")
            continue
        
        # 转换
        text = md_file.read_text(encoding="utf-8")
        lines = [l for l in text.split('\n') if l.strip()]
        total = len(lines)
        
        doc = Document()
        pt_mid = int(total * 0.45)
        pt_end = int(total * 0.85)
        inserted = 0
        
        for i, line in enumerate(lines):
            if i == 1 and inserted == 0:
                doc.add_picture(imgs[0], width=Inches(5.5))
                doc.add_paragraph('')
                inserted += 1
            if i == pt_mid and inserted == 1:
                doc.add_picture(imgs[1], width=Inches(5.5))
                doc.add_paragraph('')
                inserted += 1
            if i == pt_end and inserted == 2:
                doc.add_picture(imgs[2], width=Inches(5.5))
                doc.add_paragraph('')
                inserted += 1
            doc.add_paragraph(line)
        
        doc.save(str(docx_file))
        size = docx_file.stat().st_size
        print(f"    ✅ {size/1024:.1f}KB")

if __name__ == "__main__":
    main()
