#!/usr/bin/env python3
"""
MD → 截图工具：批量将 Markdown 文章转为高清长图（适合发朋友圈/闲鱼/小红书/公众号）
用法:
  python md2screenshot.py 文章.md                          # 单篇
  python md2screenshot.py 文章.md -o 输出.png --style xianyu  # 指定样式
  python md2screenshot.py 文章目录/ -o 输出目录/             # 批量
  python md2screenshot.py 文章.md --img-dir ./images        # 指定图片目录
"""

import os, sys, re, argparse, glob, tempfile
from pathlib import Path
from datetime import datetime
from PIL import Image
import markdown

# ─── 样式模板 ─────────────────────────
STYLES = {
    "xianyu": """
        body {
            font-family: sans-serif;
            max-width: 640px; margin: 0 auto; padding: 0;
            background: #f5f5f5; color: #222;
        }
        .card {
            background: #fff; margin: 12px; border-radius: 12px;
            padding: 20px; box-shadow: 0 2px 8px rgba(0,0,0,0.06);
        }
        .price { font-size: 28px; color: #ff5000; font-weight: bold; margin: 10px 0; }
        .price span { font-size: 16px; font-weight: normal; }
        .title { font-size: 18px; font-weight: bold; color: #111; line-height: 1.5; margin: 10px 0; }
        .tag-bar { display: flex; gap: 8px; flex-wrap: wrap; margin: 12px 0; }
        .tag-item { background: #fff4e8; color: #ff5000; padding: 4px 12px; border-radius: 4px; font-size: 12px; }
        .desc { font-size: 15px; line-height: 1.7; color: #333; margin: 10px 0; }
        .desc p { margin: 8px 0; }
        .desc h2 { font-size: 17px; margin: 15px 0 8px; color: #111; }
        img { max-width: 100%; height: auto; display: block; margin: 10px auto; border-radius: 8px; }
        hr { border: none; border-top: 1px solid #eee; margin: 15px 0; }
        .location { font-size: 13px; color: #999; margin: 8px 0; }
        .footer-info { font-size: 12px; color: #bbb; text-align: center; margin: 15px; white-space: pre-line; }
        blockquote { margin: 10px 0; padding: 10px 14px; background: #fafafa; border-left: 3px solid #ff5000; color: #666; font-size: 14px; }
        strong { color: #ff5000; }
        .tag { display: inline-block; background: #f5f5f5; color: #999; padding: 2px 8px; border-radius: 10px; font-size: 11px; margin: 2px; }
    """,
    "wechat": """
        body {
            font-family: sans-serif;
            max-width: 680px; margin: 0 auto; padding: 40px 30px;
            background: #fff; color: #333; line-height: 1.75; font-size: 17px;
        }
        h1 { font-size: 22px; text-align: center; margin: 20px 0; color: #111; }
        h2 { font-size: 19px; margin: 25px 0 12px; color: #222; border-left: 4px solid #07c160; padding-left: 12px; }
        h3 { font-size: 17px; margin: 20px 0 10px; color: #333; }
        p { margin: 10px 0; text-indent: 2em; }
        img { max-width: 100%; height: auto; display: block; margin: 15px auto; border-radius: 6px; }
        blockquote {
            margin: 15px 0; padding: 12px 18px; background: #f8f8f8;
            border-left: 4px solid #07c160; color: #555; font-style: italic;
        }
        strong { color: #07c160; }
        hr { border: none; border-top: 1px solid #eee; margin: 30px 0; }
        .tag {
            display: inline-block; background: #f0f0f0; color: #666;
            padding: 4px 12px; border-radius: 20px; font-size: 13px; margin: 3px;
        }
        .footer { text-align: center; color: #999; font-size: 13px; margin-top: 40px; }
    """,
    "xiaohongshu": """
        body {
            font-family: sans-serif;
            max-width: 600px; margin: 0 auto; padding: 30px 25px;
            background: #fff; color: #222; line-height: 1.8; font-size: 15px;
        }
        h1 { font-size: 20px; margin: 15px 0; color: #111; }
        h2 { font-size: 17px; margin: 18px 0 10px; color: #333; }
        p { margin: 8px 0; }
        img { max-width: 100%; height: auto; display: block; margin: 12px auto; border-radius: 8px; }
        blockquote { margin: 10px 0; padding: 10px 15px; background: #f5f5f5; border-left: 4px solid #ff2442; color: #555; }
        strong { color: #ff2442; }
        hr { border: none; border-top: 1px solid #eee; margin: 20px 0; }
        .tag { display: inline-block; background: #f0f0f0; color: #666; padding: 3px 10px; border-radius: 16px; font-size: 12px; margin: 2px; }
    """,
    "toutiao": """
        body {
            font-family: serif;
            max-width: 720px; margin: 0 auto; padding: 35px 28px;
            background: #fafafa; color: #222; line-height: 1.8; font-size: 18px;
        }
        h1 { font-size: 24px; margin: 20px 0; color: #111; }
        h2 { font-size: 20px; margin: 22px 0 10px; color: #222; }
        p { margin: 12px 0; text-indent: 2em; }
        img { max-width: 100%; height: auto; display: block; margin: 15px auto; border-radius: 4px; }
        blockquote { margin: 12px 0; padding: 12px 16px; background: #f0f0f0; border-left: 4px solid #d33; color: #555; }
        hr { border: none; border-top: 1px solid #ddd; margin: 25px 0; }
        .tag { display: inline-block; background: #e8e8e8; color: #666; padding: 3px 10px; border-radius: 4px; font-size: 13px; margin: 2px; }
    """
}

def strip_emojis(text):
    """Remove Unicode symbol chars that render as garbage in WSL Chromium"""
    import unicodedata
    result = []
    for c in text:
        cat = unicodedata.category(c)
        # So=Symbol Other (emoji, checkboxes, pushpins, etc.)
        # Sk=Modifier Symbol (skin tones)
        if cat.startswith("So") or cat.startswith("Sk"):
            continue
        # Also strip ZWJ and variation selectors used in compound emoji
        if ord(c) in (0x200D, 0xFE0F, 0xFE0E, 0x200B, 0xFEFF):
            continue
        result.append(c)
    return "".join(result)


def md_to_html(md_text, style="wechat", img_dirs=None):
    """Markdown → 带样式的 HTML"""
    # 先清除 emoji，避免 WSL Chromium 渲染为乱码
    md_text = strip_emojis(md_text)
    html_body = markdown.markdown(md_text, extensions=['extra', 'codehilite', 'toc'])
    
    title_match = re.search(r'<h1[^>]*>(.*?)</h1>', html_body)
    page_title = title_match.group(1) if title_match else "文章截图"
    # 构建完整 HTML
    css = STYLES.get(style, STYLES["wechat"])
    
    # @font-face 用相对路径（与 HTML 同目录的 simhei.ttf 软链接）
    font_css = """
@font-face { font-family: 'LocalChinese'; src: url('./simhei.ttf') format('truetype'); }
body { font-family: 'LocalChinese', sans-serif; }
"""
    
    # 修复图片路径：尝试多个目录查找
    def fix_img_src(match):
        alt = match.group(1)
        src = match.group(2).strip('"').strip("'")
        if src.startswith(('http://', 'https://', 'data:')):
            return match.group(0)
        # 搜索可能的位置
        search_dirs = ['.'] + (img_dirs or [])
        for d in search_dirs:
            candidates = [
                os.path.join(d, src),
                os.path.join(d, 'images', src),
                os.path.join(d, 'img', src),
            ]
            for c in candidates:
                if os.path.exists(c):
                    abs_path = os.path.abspath(c)
                    return f'<img src="file:///{abs_path.lstrip("/")}" alt="{alt}"/>'
        # 没找到 → 占位
        return f'<p style="color:#999;text-align:center">[图片: {src}]</p>'
    
    html_body = re.sub(r'<img alt="(.*?)".*?src="(.*?)".*?/?>', fix_img_src, html_body)
    
    # 闲鱼风格用卡片包装（去掉¥免费/标题/标签/发布于闲鱼区域）
    if style == "xianyu":
        body_content = f"""
<div class="card">
    <div class="desc">
{html_body}
    </div>
</div>
<div class="footer-info">专业代写风水、八字、起名、择日等文章\n风水短视频也能做\n按次计价，工期1-5天\n服务内容都能聊，细节私聊，喜欢直接拍～</div>"""
    else:
        body_content = html_body + '\n<div class="footer">—— 截图生成于 ' + datetime.now().strftime('%Y-%m-%d %H:%M') + ' ——</div>'
    
    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{page_title}</title>
<style>
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    {css}
    {font_css}
</style>
</head>
<body>
{body_content}
</body>
</html>"""
    return html


def screenshot_html(html, output_path, width=720):
    from playwright.sync_api import sync_playwright
    
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(
            viewport={"width": width, "height": 800},
            device_scale_factor=2,
            locale='zh-CN'
        )
        page = context.new_page()
        
        # 在临时目录创建 HTML 和字体软链接，@font-face 用相对路径就能加载
        tmp_dir = tempfile.mkdtemp(prefix='md2ss_')
        html_path = os.path.join(tmp_dir, 'content.html')
        font_link = os.path.join(tmp_dir, 'simhei.ttf')
        try:
            os.symlink('C:/Users/P15/.fonts/simhei.ttf', font_link)
        except FileExistsError:
            pass
        
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html)
        
        try:
            page.goto(f"file://{html_path}", wait_until="networkidle")
            # 等字体和图片加载
            page.wait_for_timeout(3000)
            # 检查字体是否加载成功
            font_info = page.evaluate("""() => {
                const el = document.querySelector('h1, h2, p');
                if (!el) return 'no element';
                return window.getComputedStyle(el).fontFamily;
            }""")
            print(f"    实际字体: {font_info[:60]}...")
            
            page.evaluate("document.body.style.overflow = 'visible'")
            page.evaluate("document.querySelector('html').style.overflow = 'visible'")
            page.screenshot(path=output_path, full_page=True)
            print(f"  ✅ 截图: {output_path} ({os.path.getsize(output_path)//1024}KB)")
        finally:
            import shutil
            shutil.rmtree(tmp_dir, ignore_errors=True)
            browser.close()


def process_file(md_path, output_path=None, style="wechat", width=720, img_dirs=None):
    md_path = Path(md_path)
    if not md_path.exists():
        print(f"  ❌ 文件不存在: {md_path}")
        return False
    
    if output_path is None:
        output_path = md_path.with_suffix('.png')
    else:
        output_path = Path(output_path)
    
    md_text = md_path.read_text(encoding='utf-8')
    md_text = re.sub(r'^---\n.*?\n---\n', '', md_text, flags=re.DOTALL)
    
    print(f"  📄 转换: {md_path.name}")
    html = md_to_html(md_text, style, img_dirs)
    screenshot_html(html, str(output_path), width)
    return True


def main():
    parser = argparse.ArgumentParser(description="MD 文章批量截图工具")
    parser.add_argument("input", help="Markdown 文件或目录")
    parser.add_argument("-o", "--output", help="输出文件或目录（默认与输入同名.png）")
    parser.add_argument("--style", default="wechat", choices=["wechat", "xiaohongshu", "toutiao", "xianyu"],
                        help="截图样式: wechat(默认), xiaohongshu, toutiao, xianyu")
    parser.add_argument("--width", type=int, default=720, help="截图宽度(px)")
    parser.add_argument("--img-dir", nargs="+", help="图片搜索目录（可指定多个）")
    parser.add_argument("--recursive", action="store_true", help="递归搜索子目录")
    args = parser.parse_args()
    
    input_path = Path(args.input)
    
    if input_path.is_file():
        process_file(input_path, args.output, args.style, args.width, args.img_dir)
        return
    
    if input_path.is_dir():
        pattern = "**/*.md" if args.recursive else "*.md"
        md_files = sorted(glob.glob(str(input_path / pattern), recursive=args.recursive))
        if not md_files:
            print(f"❌ 目录下没有找到 .md 文件: {input_path}")
            return
        out_dir = Path(args.output) if args.output else input_path / "screenshots"
        out_dir.mkdir(parents=True, exist_ok=True)
        print(f"📸 批量截图: {len(md_files)} 个文件 → {out_dir}/")
        success = 0
        for f in md_files:
            out_path = out_dir / f"{Path(f).stem}.png"
            if process_file(f, out_path, args.style, args.width, args.img_dir):
                success += 1
        print(f"\n✅ 完成: {success}/{len(md_files)} 张")
        return
    
    print(f"❌ 无效路径: {input_path}")


if __name__ == "__main__":
    main()
