#!/usr/bin/env python3
"""Publish article to Toutiao using Playwright + local Chromium."""
import asyncio, sys, os, re
from playwright.async_api import async_playwright

CHROME = "C:/Users/P15/AppData/Local/hermes/profiles/fengshui/home/.cache/ms-playwright/chromium-1223/chrome-linux64/chrome"

def build_html(md_path):
    """Convert markdown to simple HTML for Toutiao editor."""
    with open(md_path, 'r', encoding='utf-8') as f:
        text = f.read()
    
    lines = text.split('\n')
    title = ""
    html_parts = []
    images = []
    
    for line in lines:
        line = line.rstrip()
        if not title and line.startswith('# '):
            title = line[2:].strip()
            continue
        if not line:
            html_parts.append('<p><br></p>')
            continue
        
        h = re.match(r'^#{2,3}\s+(.+)$', line)
        if h:
            html_parts.append(f'<h2>{h.group(1)}</h2>')
            continue
        
        img = re.match(r'^!\[(.*?)\]\((.+?)\)$', line)
        if img:
            img_path = img.group(2)
            alt = img.group(1)
            if os.path.exists(img_path):
                images.append(img_path)
                html_parts.append(f'<p><i>[图片：{alt}]</i></p>')
            continue
        
        if re.match(r'^[-*_]{3,}$', line):
            continue
        
        line = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', line)
        html_parts.append(f'<p>{line}</p>')
    
    return title, '\n'.join(html_parts), images

async def main():
    md_path = sys.argv[1] if len(sys.argv) > 1 else '/tmp/toutiao_publish2.md'
    
    title, body_html, images = build_html(md_path)
    print(f'标题: {title}')
    print(f'段落: {len(body_html)} chars')
    print(f'图片: {len(images)}张')
    
    async with async_playwright() as p:
        print('\n[1] 启动Chromium...')
        browser = await p.chromium.launch(
            headless=False,
            executable_path=CHROME,
            args=['--no-sandbox', '--disable-gpu', '--disable-setuid-sandbox']
        )
        page = await browser.new_page()
        
        print('[2] 打开头条号发布页...')
        await page.goto('https://mp.toutiao.com/profile_v4/graphic/publish', 
                       wait_until='domcontentloaded', timeout=60000)
        await page.wait_for_timeout(5000)
        
        # Check login
        logged = await page.evaluate('() => !!document.querySelector(".user-info,.user-name,[class*=avatar],.header-user")')
        if not logged:
            print('[!] 未登录，请在浏览器中扫码...')
            await page.screenshot(path='/tmp/toutiao_state.png')
            for i in range(60):
                await page.wait_for_timeout(3000)
                logged = await page.evaluate('() => !!document.querySelector(".user-info,.user-name,[class*=avatar],.header-user")')
                if logged:
                    print(f'   ✅ 已登录 ({(i+1)*3}s)')
                    break
                if i % 10 == 0:
                    print(f'   等待扫码... ({180-(i+1)*3}s)')
        
        if not logged:
            print('❌ 登录超时')
            await browser.close()
            return
        
        print('[3] 填写标题...')
        # Use page.evaluate with proper string escaping
        await page.evaluate(f'''() => {{
            const inputs = document.querySelectorAll('input,textarea');
            for (const el of inputs) {{
                const ph = el.getAttribute('placeholder') || '';
                if (ph.includes('标题')) {{
                    el.value = arguments[0];
                    el.dispatchEvent(new Event('input', {{bubbles: true}}));
                    return;
                }}
            }}
        }}''', title)
        print('   ✅ 标题已填')
        
        print('[4] 填写正文...')
        await page.evaluate(f'''() => {{
            const editors = document.querySelectorAll('[contenteditable="true"],.ql-editor,.ProseMirror');
            for (const el of editors) {{
                if (el.offsetParent !== null || el.isContentEditable) {{
                    el.innerHTML = arguments[0];
                    el.dispatchEvent(new Event('input', {{bubbles: true}}));
                    return;
                }}
            }}
        }}''', body_html)
        print('   ✅ 正文已填')
        
        print(f'[5] 上传 {len(images)} 张图片...')
        for i, img_path in enumerate(images):
            name = os.path.basename(img_path)
            try:
                file_input = await page.query_selector('input[type="file"]')
                if file_input:
                    await file_input.set_input_files(img_path)
                    print(f'   ✅ [{i+1}/{len(images)}] {name}')
                    await page.wait_for_timeout(3000)
                else:
                    print(f'   ❌ [{i+1}/{len(images)}] 未找到文件上传控件')
            except Exception as e:
                print(f'   ❌ [{i+1}/{len(images)}] {e}')
        
        print('\n✅ 内容已填写完成！')
        print('请在浏览器中检查内容，然后点击"发布"按钮')
        print('浏览器窗口会保持打开2分钟...')
        
        await page.wait_for_timeout(120000)
        await browser.close()
        print('完成')

asyncio.run(main())
