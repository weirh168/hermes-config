# -*- coding: utf-8 -*-
"""
图片后期叠中文字 — 替代AI生图中的乱码
用法：python3 add_chinese_text.py <图片路径> "文字1|x,y|字号" "文字2|x,y|字号"
"""
import sys
from PIL import Image, ImageDraw, ImageFont
import os

def add_text(image_path, texts, output_path=None):
    """在图片上叠加中文文字
    
    texts: [(文字内容, x坐标, y坐标, 字号, 颜色RGB), ...]
    """
    img = Image.open(image_path).convert('RGB')
    draw = ImageDraw.Draw(img)
    W, H = img.size
    
    # 找一个可用的中文字体
    font_paths = [
        # WSL / Linux
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf",
        # Windows 字体（通过WSL路径访问）
        "/mnt/c/Windows/Fonts/msyh.ttc",        # 微软雅黑
        "/mnt/c/Windows/Fonts/simsun.ttc",       # 宋体
        "/mnt/c/Windows/Fonts/simhei.ttf",       # 黑体
        "/mnt/c/Windows/Fonts/STSONG.TTF",       # 华文宋体
        # fallback
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    
    font = None
    for fp in font_paths:
        if os.path.exists(fp):
            try:
                font = ImageFont.truetype(fp, 14)  # 临时加载，等下会按需调整
                print(f"  ✅ 字体: {fp}")
                break
            except:
                continue
    
    if not font:
        print("  ⚠️ 无中文字体，使用默认字体（中文不可用）")
        font = ImageFont.load_default()
    
    for text, x, y, size, color in texts:
        try:
            # 按指定字号重新加载字体
            font_variants = [fp for fp in font_paths if os.path.exists(fp)]
            for fp in font_variants:
                try:
                    f = ImageFont.truetype(fp, size)
                    break
                except:
                    f = ImageFont.load_default()
            
            # 计算文字占位，居中调整
            bbox = draw.textbbox((0, 0), text, font=f)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            
            # 如果是负数坐标，表示从右边/底部算起
            if x < 0:
                x = W + x - tw
            if y < 0:
                y = H + y - th
            
            # 描边效果（白色描边提高可读性）
            for dx, dy in [(-1,-1),(-1,1),(1,-1),(1,1),(0,0)]:
                draw.text((x+dx, y+dy), text, font=f, fill=(255,255,255) if (dx,dy)!=(0,0) else color)
            
            print(f"  📝 '{text}' @ ({x},{y}) 字号{size}")
        except Exception as e:
            print(f"  ❌ 文字 '{text}' 失败: {e}")
    
    # 保存
    if output_path is None:
        base, ext = os.path.splitext(image_path)
        output_path = f"{base}_labeled{ext}"
    
    img.save(output_path, quality=95)
    print(f"  💾 保存: {output_path} ({os.path.getsize(output_path)//1024}KB)")
    return output_path


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("用法: python3 add_chinese_text.py <图片路径> \"文字|x,y|字号\" [\"文字2|x,y|字号\" ...]")
        print("示例: python3 add_chinese_text.py test.png \"路冲|100,200|30\" \"大门|400,300|24\"")
        print("坐标说明: 正数=从左/上, 负数=从右/下, 如 -100,50 表示右边100px,顶部50px")
        sys.exit(1)
    
    img_path = sys.argv[1]
    texts = []
    for arg in sys.argv[2:]:
        parts = arg.split("|")
        text = parts[0]
        x, y = map(int, parts[1].split(","))
        size = int(parts[2]) if len(parts) > 2 else 24
        color = tuple(map(int, parts[3].split(","))) if len(parts) > 3 else (255, 0, 0)
        texts.append((text, x, y, size, color))
    
    add_text(img_path, texts)
