#!/usr/bin/env python3
"""批量转换11篇文章为docx"""
import sys
from pathlib import Path
from docx import Document
from docx.shared import Inches

OUTPUT_DIR = Path(r"C:/Users/P15/Desktop/浩说心语")
IMG_BASE = Path(r"E:/输出文章/图片")

# 文章列表
ARTICLES = [
    ("中年失业", "0812"),
    ("负债逆袭", "0813"),
    ("婚姻危机", "0814"),
    ("子女焦虑", "0815"),
    ("父母养老", "0816"),
    ("职场内耗", "0817"),
    ("原生家庭", "0818"),
    ("健康危机", "0819"),
    ("漂泊孤独", "0820"),
    ("转型失败", "0821"),
    ("中年失业", "0822"),
]

def main():
    print("=" * 60)
    print("批量转换文章为docx（11篇）")
    print("=" * 60)
    
    results = []
    
    for article_name, date_str in ARTICLES:
        md_file = OUTPUT_DIR / f"头条_{article_name}_{date_str}_v3.md"
        docx_file = OUTPUT_DIR / f"头条_{article_name}_{date_str}_v3_最终版.docx"
        
        if not md_file.exists():
            print(f"\n❌ {article_name} ({date_str}): md文件不存在")
            results.append({"name": article_name, "date": date_str, "status": "failed"})
            continue
        
        # 读取md
        text = md_file.read_text(encoding="utf-8")
        lines = [l for l in text.split('\n') if l.strip()]
        total = len(lines)
        
        # 图片路径
        img_folder = IMG_BASE / f"{article_name}_插图"
        if not img_folder.exists():
            img_folder = IMG_BASE / f"{article_name}_插图_0822" if date_str == "0822" else IMG_BASE / f"{article_name}_插图"
        
        imgs = []
        for i in range(1, 4):
            fname = f"插图{i}_{'开头' if i==1 else '中间' if i==2 else '结尾'}.jpg"
            img_path = img_folder / fname
            if img_path.exists():
                imgs.append(str(img_path))
        
        if len(imgs) < 3:
            print(f"\n⚠️  {article_name} ({date_str}): 图片不足 ({len(imgs)}张)")
        
        # 计算插入位置
        pt_mid = int(total * 0.45)
        pt_end = int(total * 0.85)
        
        # 创建docx
        doc = Document()
        inserted = 0
        
        for i, line in enumerate(lines):
            if i == 1 and inserted == 0 and len(imgs) > 0:
                doc.add_picture(imgs[0], width=Inches(5.5))
                doc.add_paragraph('')
                inserted += 1
            if i == pt_mid and inserted == 1 and len(imgs) > 1:
                doc.add_picture(imgs[1], width=Inches(5.5))
                doc.add_paragraph('')
                inserted += 1
            if i == pt_end and inserted == 2 and len(imgs) > 2:
                doc.add_picture(imgs[2], width=Inches(5.5))
                doc.add_paragraph('')
                inserted += 1
            doc.add_paragraph(line)
        
        doc.save(str(docx_file))
        
        size = docx_file.stat().st_size
        print(f"\n✅ {article_name} ({date_str}): {size/1024:.1f}KB, 插入{inserted}张图")
        results.append({"name": article_name, "date": date_str, "status": "success", "size": size})
    
    print(f"\n{'=' * 60}")
    print(f"✅ 转换完成: {len([r for r in results if r['status']=='success'])}/{len(results)}")
    print(f"{'=' * 60}")
    
    return results

if __name__ == "__main__":
    main()
