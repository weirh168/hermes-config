#!/usr/bin/env python3
"""MD文章 → 公众号HTML（可直接粘贴到公众号编辑器）"""
import sys, re
from pathlib import Path

def md_to_wechat_html(md_path):
    text = Path(md_path).read_text(encoding='utf-8')
    lines = text.split('\n')
    html = []
    
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        
        if not line:
            html.append('<p><br></p>')
            i += 1
            continue
        
        # Headers
        h = re.match(r'^(#{1,3})\s+(.+)$', line)
        if h:
            level = len(h.group(1))
            content = h.group(2)
            sizes = {1: '22px', 2: '18px', 3: '16px'}
            weights = {1: 'bold', 2: 'bold', 3: 'bold'}
            colors = {1: '#1a1a1a', 2: '#333', 3: '#555'}
            html.append(f'<p style="font-size:{sizes[level]};font-weight:{weights[level]};color:{colors[level]};margin:20px 0 10px">{content}</p>')
            i += 1
            continue
        
        # Image
        img = re.match(r'^!\[(.*?)\]\((.*?)\)$', line)
        if img:
            alt = img.group(1)
            path = img.group(2)
            # 公众号需要上传后的URL，这里先标记
            html.append(f'<p style="text-align:center"><em>[图：{alt}]</em></p>')
            html.append(f'<p style="text-align:center;color:#999;font-size:12px">（需在公众号后台上传图片：{path}）</p>')
            i += 1
            continue
        
        # Bold text
        line = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', line)
        
        # Separator
        if re.match(r'^[-*_]{3,}$', line):
            html.append('<p style="text-align:center;color:#ccc">———</p>')
            i += 1
            continue
        
        html.append(f'<p style="font-size:15px;color:#3f3f3f;line-height:1.8;margin:8px 0">{line}</p>')
        i += 1
    
    return '\n'.join(html)

def main():
    if len(sys.argv) < 2:
        print("用法: python3 md2wechat.py 文章.md")
        sys.exit(1)
    
    md_path = sys.argv[1]
    html = md_to_wechat_html(md_path)
    
    out = Path(md_path).with_suffix('.html')
    out.write_text(html, encoding='utf-8')
    
    print(f"✅ 公众号HTML已生成: {out}")
    print(f"   复制内容 → 粘贴到公众号编辑器即可")

if __name__ == "__main__":
    main()
