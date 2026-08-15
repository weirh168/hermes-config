#!/usr/bin/env python3
"""
头条号全自动发布（Playwright版）
用法：python toutiao_playwright.py 文章.md
"""
import sys, os, re, asyncio, argparse
from pathlib import Path

try:
    from playwright.async_api import async_playwright
except ImportError:
    print("安装中: npm i playwright && npx playwright install chromium")
    sys.exit(1)

IMG_DIR = "F:/风水/风水图片及视频"

def find_image(rel_path):
    if os.path.exists(rel_path):
        return rel_path
    fname = Path(rel_path.strip('<>')).name
    for root, dirs, files in os.walk(IMG_DIR):
        if fname in files:
            return os.path.join(root, fname)
    return None

def parse_md(md_path):
    text = Path(md_path).read_text(encoding='utf-8')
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
            continue
        h = re.match(r'^#{2,3}\s+(.+)$', line)
        if h:
            html_parts.append(f'<h2>{h.group(1)}</h2>')
            continue
        img = re.match(r'^!\[(.*?)\]\(<?([^)>]+)>?\)$', line)
        if img:
            actual = find_image(img.group(2))
            if actual:
                images.append(actual)
                html_parts.append(f'<p><em>[图：{img.group(1)}]</em></p>')
            continue
        if re.match(r'^[-*_]{3,}$', line):
            continue
        line = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', line)
        html_parts.append(f'<p>{line}</p>')

    return title, '\n'.join(html_parts), images

async def publish_article(md_path):
    title, content_html, images = parse_md(md_path)

    print(f"📝 {title}")
    print(f"📄 {len(content_html)} 字符 | 🖼️  {len(images)} 张图")
    print()

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(
            viewport={"width": 1280, "height": 900},
            locale="zh-CN"
        )
        page = await context.new_page()

        # Step 1: 打开头条后台
        print("[1/5] 打开 mp.toutiao.com ...")
        await page.goto("https://mp.toutiao.com/", wait_until="networkidle")
        await page.wait_for_timeout(2000)

        # 等用户扫码登录
        print("[2/5] 请在浏览器中扫码登录...")
        print("      (等待登录，最多180秒)")
        try:
            await page.wait_for_selector('.user-info, .user-name, [class*="avatar"], .header-user', timeout=180000)
            print("      ✅ 已登录")
        except:
            print("      ⚠️ 超时，请确认已登录")
            await page.wait_for_timeout(3000)

        # Step 3: 进入发布页
        print("[3/5] 进入发布页面...")
        await page.goto("https://mp.toutiao.com/profile_v4/graphic/publish", wait_until="networkidle")
        await page.wait_for_timeout(3000)

        # 找标题输入框
        print("[4/5] 填写内容...")
        title_selectors = [
            'input[placeholder*="标题"]',
            'textarea[placeholder*="标题"]',
            '[class*="title"] input',
            '[class*="title"] textarea',
        ]
        title_filled = False
        for sel in title_selectors:
            try:
                el = await page.query_selector(sel)
                if el:
                    await el.click()
                    await el.fill(title)
                    print(f"      ✅ 标题已填")
                    title_filled = True
                    break
            except:
                pass

        if not title_filled:
            print("      ⚠️ 标题未自动填，请手动输入")

        # 找正文编辑器
        editor_selectors = [
            '[contenteditable="true"]',
            '.ql-editor',
            '.ProseMirror',
            '[role="textbox"]',
        ]
        editor_filled = False
        for sel in editor_selectors:
            try:
                el = await page.query_selector(sel)
                if el:
                    await el.click()
                    # 用JS注入HTML（更可靠）
                    esc_html = content_html.replace('\\', '\\\\').replace("'", "\\'").replace('\n', '\\n')
                    await page.evaluate(f"""
                        const editors = document.querySelectorAll('{sel}');
                        for (let ed of editors) {{
                            if (ed.offsetParent || ed.isContentEditable) {{
                                ed.innerHTML = '{esc_html}';
                                ed.dispatchEvent(new Event('input', {{bubbles: true}}));
                                break;
                            }}
                        }}
                    """)
                    print(f"      ✅ 正文已填入")
                    editor_filled = True
                    break
            except:
                pass

        if not editor_filled:
            print("      ⚠️ 正文未自动填，请手动粘贴")

        # Step 5: 上传图片
        print(f"[5/5] 上传 {len(images)} 张图片...")
        for i, img_path in enumerate(images):
            try:
                # 找上传按钮并触发
                file_input = await page.query_selector('input[type="file"]')
                if file_input:
                    await file_input.set_input_files(img_path)
                    print(f"      [{i+1}/{len(images)}] ✅ {Path(img_path).name}")
                    await page.wait_for_timeout(2000)
                else:
                    print(f"      [{i+1}/{len(images)}] ⚠️ 未找到上传按钮")
            except Exception as e:
                print(f"      [{i+1}/{len(images)}] ❌ {e}")

        print()
        print("=== 完成 ===")
        print("浏览器保持打开，请：")
        print("  1. 检查内容 + 调整图片位置")
        print("  2. 添加上传的图片替换占位符")
        print("  3. 点「预览」确认")
        print("  4. 点「发布」")
        print()
        print("按 Ctrl+C 关闭浏览器")

        # 保持浏览器打开
        await page.wait_for_timeout(999999)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", help="Markdown文章路径")
    args = parser.parse_args()

    if not os.path.exists(args.input):
        print(f"不存在: {args.input}")
        sys.exit(1)

    asyncio.run(publish_article(args.input))

if __name__ == "__main__":
    main()
